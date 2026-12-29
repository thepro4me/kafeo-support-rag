import json

from kafeo.pipeline import draft_reply

PASSAGE = {"source": "livraison.md", "section": "Tarifs", "score": 2.0,
           "content": "Livraison > Tarifs\nStandard : 4,90 €, offerte à partir de 49 € d'achat."}


def llm_returning(statut="repondu", brouillon="Le port coûte 4,90 €.", passages=(1,), a_transmettre="",
                  demandes=({"demande": "prix du port", "traitee": True},)):
    def llm(messages):
        return json.dumps({"statut": statut, "brouillon": brouillon, "demandes": list(demandes),
                           "passages": list(passages), "a_transmettre": a_transmettre})
    return llm


def run(llm, mail="Combien coûte le port ?", passages=(PASSAGE,), docs=None):
    def document(source):
        return (docs or {}).get(source, [p for p in passages if p["source"] == source])
    return draft_reply(mail, lambda q: list(passages), document, llm, min_score=0.0)


def test_supported_answer_has_sources_built_by_the_program():
    r = run(llm_returning())
    assert r["statut"] == "repondu"
    assert r["sources"] == ["livraison.md > Tarifs"]
    assert r["brouillon"] == "Le port coûte 4,90 €."


def test_no_relevant_passage_means_the_model_is_not_called():
    def llm(messages):
        raise AssertionError("appelé")
    r = run(llm, passages=[{**PASSAGE, "score": -3.0}])
    assert (r["statut"], r["motif"]) == ("transmettre", "aucun_passage")
    assert r["meilleur_score"] == -3.0


def test_invented_number_is_blocked_and_the_rejected_draft_is_kept():
    r = run(llm_returning(brouillon="Vous serez livré sous 12 jours."))
    assert (r["statut"], r["motif"]) == ("transmettre", "chiffre_absent")
    assert r["brouillon"] == ""
    assert r["brouillon_rejete"] == "Vous serez livré sous 12 jours."
    assert r["details"] == "12"


def test_number_written_by_the_customer_is_allowed():
    r = run(llm_returning(brouillon="Pour la commande KF-77, le port coûte 4,90 €."),
            mail="Ma commande KF-77 : quel port ?")
    assert r["statut"] == "repondu"


def test_amount_requested_by_the_customer_cannot_be_promised():
    r = run(llm_returning(brouillon="Vous aurez 30 % de remise."), mail="Je veux 30 % de remise.")
    assert (r["statut"], r["motif"]) == ("transmettre", "chiffre_absent")


def test_list_numbering_and_decimal_point_are_not_inventions():
    r = run(llm_returning(brouillon="1. Port : 4.90 €.\n2. Offert dès 49 €."))
    assert r["statut"] == "repondu"


def test_answer_citing_no_passage_is_blocked():
    r = run(llm_returning(passages=[]))
    assert (r["statut"], r["motif"]) == ("transmettre", "sans_source")
    r = run(llm_returning(passages=[9]))
    assert r["motif"] == "sans_source"


def test_partial_answer_keeps_draft_and_says_what_to_forward():
    r = run(llm_returning(statut="partiel", a_transmettre="la date"))
    assert (r["statut"], r["a_transmettre"]) == ("partiel", "la date")


def test_model_refusal_is_reported_as_such():
    r = run(llm_returning(statut="transmettre", brouillon="", passages=[]))
    assert (r["statut"], r["motif"]) == ("transmettre", "refus_modele")


def test_unreadable_model_output_is_a_technical_error():
    r = run(lambda m: "Bonjour !")
    assert (r["statut"], r["motif"]) == ("erreur", "reponse_illisible")


def test_model_failure_is_a_technical_error_not_a_crash():
    def llm(messages):
        raise RuntimeError("groq indisponible")
    r = run(llm)
    assert (r["statut"], r["motif"]) == ("erreur", "modele_indisponible")
    assert "groq indisponible" in r["details"]


def section(source, name, text):
    return {"source": source, "section": name, "content": f"{source} > {name}\n{text}"}


def test_model_receives_every_section_of_a_relevant_document():
    docs = {"a.md": [section("a.md", "Un", "x"), section("a.md", "Deux", "y"), section("a.md", "Trois", "z")],
            "b.md": [section("b.md", "Autre", "w")]}
    seen = []

    def llm(messages):
        seen.append(messages[1]["content"])
        return llm_returning(brouillon="Oui.", passages=[3])(messages)

    hits = [{**docs["a.md"][1], "score": 1.0}, {**docs["b.md"][0], "score": -5.0}]
    r = run(llm, passages=hits, docs=docs)
    assert all(f"a.md > {n}" in seen[0] for n in ("Un", "Deux", "Trois"))
    assert "b.md" not in seen[0]  # sous le seuil : ne fait pas entrer son document
    assert r["sources"] == ["a.md > Trois"]


def test_an_untreated_request_is_forwarded_even_if_the_model_says_answered():
    r = run(llm_returning(demandes=[{"demande": "prix du port", "traitee": True},
                                    {"demande": "date d'ouverture", "traitee": False}]))
    assert r["statut"] == "partiel"
    assert r["a_transmettre"] == "date d'ouverture"
    assert r["brouillon"]


def test_forwarded_requests_are_added_to_the_models_note_without_repeating():
    r = run(llm_returning(statut="partiel", a_transmettre="la date",
                          demandes=[{"demande": "la date", "traitee": False},
                                    {"demande": "le lieu", "traitee": False}]))
    assert r["a_transmettre"] == "la date ; le lieu"


def test_missing_list_of_requests_asks_the_human_to_check():
    r = run(llm_returning(demandes=[]))
    assert r["statut"] == "partiel"
    assert "vérifier" in r["a_transmettre"]
