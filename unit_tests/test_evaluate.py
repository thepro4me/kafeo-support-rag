from evaluate import parse_cases, verdict

TEXT = """# Titre

## 1. Retard
« Ma commande est en retard. »
Attendu : enquête. Source : livraison.md

## 2. Hors sujet
« Vendez-vous des vélos ? »
Attendu : transmettre à un humain.
"""


def test_cases_are_read_with_mail_expectation_and_source():
    a, b = parse_cases(TEXT)
    assert a == {"titre": "1. Retard", "mail": "Ma commande est en retard.",
                 "attendu": "enquête. Source : livraison.md", "source": "livraison.md"}
    assert b["source"] == ""


def result(statut, sources=(), trouves=()):
    return {"statut": statut, "sources": list(sources), "trouves": list(trouves)}


def test_refusing_an_answerable_mail_is_a_wrong_refusal():
    case = {"source": "livraison.md"}
    assert verdict(case, result("transmettre")).startswith("REFUS À TORT")
    assert "recherche" in verdict(case, result("transmettre"))
    assert "modèle ou contrôle" in verdict(case, result("transmettre", trouves=["livraison.md > Tarifs"]))


def test_answering_from_the_wrong_document_is_flagged():
    case = {"source": "livraison.md"}
    assert verdict(case, result("repondu", sources=["faq.md > X"])).startswith("SOURCE")
    assert verdict(case, result("repondu", sources=["livraison.md > X"])) == "à relire"


def test_technical_errors_are_not_counted_as_refusals():
    assert verdict({"source": "livraison.md"}, result("erreur")) == "PANNE TECHNIQUE"


def test_partial_answer_to_an_answerable_mail_is_flagged():
    case = {"source": "livraison.md"}
    assert verdict(case, result("partiel", sources=["livraison.md > X"])).startswith("PARTIEL")
    assert verdict({"source": ""}, result("partiel")) == "à relire"
