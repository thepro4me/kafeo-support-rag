"""Passe des mails d'essai dans Kafeo et signale les refus à tort.

Usage : python evaluate.py tests/mails-test.md
Les mails sont seulement lus : ils ne sont ni indexés ni ajoutés au prompt.
"""
import os
import re
import sys
import time
from pathlib import Path


def parse_cases(text):
    cases = []
    for block in re.split(r"(?m)^## ", text)[1:]:
        mail = re.search(r"«\s*(.*?)\s*»", block, re.S)
        expected = re.search(r"(?m)^Attendu\s*:\s*(.*)$", block)
        source = re.search(r"Source\s*:\s*([\w-]+\.md)", block)
        cases.append({"titre": block.splitlines()[0].strip(), "mail": mail.group(1),
                      "attendu": expected.group(1).strip(),
                      "source": source.group(1) if source else ""})
    return cases


def verdict(case, result):
    if result["statut"] == "erreur":
        return "PANNE TECHNIQUE"
    expected = case["source"]
    if expected and result["statut"] == "transmettre":
        found = any(s.startswith(expected) for s in result["trouves"])
        return "REFUS À TORT (" + ("modèle ou contrôle" if found else "recherche : bon document non trouvé") + ")"
    if expected and not any(s.startswith(expected) for s in result["sources"]):
        return "SOURCE différente de celle attendue"
    if expected and result["statut"] == "partiel":
        return "PARTIEL : le point transmis est-il vraiment absent des docs ?"
    return "à relire"


def main(path):
    from kafeo.config import build
    from kafeo.pipeline import draft_reply

    store, llm, min_score = build()
    pause = float(os.environ.get("KAFEO_PAUSE", "10"))  # Groq gratuit : 10 requêtes par minute
    summary = []
    for i, case in enumerate(parse_cases(Path(path).read_text(encoding="utf-8"))):
        if i:
            time.sleep(pause)
        r = draft_reply(case["mail"], store.search, store.document, llm, min_score)
        v = verdict(case, r)
        summary.append((case["titre"], r["statut"], v))
        print(f"\n=== {case['titre']}\nMail      : {case['mail']}\nAttendu   : {case['attendu']}")
        print(f"Obtenu    : {r['statut']} {r['motif']} -> {v}")
        print(f"Brouillon : {r['brouillon'] or '(aucun)'}")
        if r["brouillon_rejete"]:
            print(f"Rejeté    : {r['brouillon_rejete']}  [{r['details']}]")
        elif r["details"]:
            print(f"Détail    : {r['details']}")
        for d in r.get("demandes", []):
            print(f"Demande   : [{'traitée' if d['traitee'] else 'À TRANSMETTRE'}] {d['demande']}")
        print(f"Sources   : {r['sources']}\nÀ transmettre : {r['a_transmettre']}")
        print(f"Recherche : meilleur score {r['meilleur_score']} ; {r['trouves']}")

    print("\n===== BILAN =====")
    for title, statut, v in summary:
        print(f"{title:35} {statut:12} {v}")
    print(f"Refus à tort : {sum(v.startswith('REFUS') for _, _, v in summary)} / {len(summary)}")
    print(f"Réponses partielles à vérifier : {sum(v.startswith('PARTIEL') for _, _, v in summary)}")
    print("« à relire » = pas d'anomalie détectée automatiquement : compare avec l'attendu.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "tests/mails-test.md")
