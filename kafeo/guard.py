"""Contrôle des chiffres : un brouillon ne doit pas contenir de chiffre inventé."""
import re

NUMBER = r"\d+(?:[.,]\d+)?"
AMOUNT = rf"({NUMBER})\s*(?:€|%|euros?\b)"


def _norm(numbers):
    return {n.replace(",", ".") for n in numbers}


def unsupported_numbers(draft, passages, mail):
    """Chiffres du brouillon absents des passages (et du mail).
    Un montant ou un pourcentage doit venir des passages : le mail du client ne suffit pas."""
    draft = re.sub(r"(?m)^\s*\d+[.)]\s+|\[\d+\]", "", draft)  # numéros de liste et de passage
    context = _norm(re.findall(NUMBER, "\n".join(passages)))
    bad = _norm(re.findall(NUMBER, draft)) - context - _norm(re.findall(NUMBER, mail))
    bad |= _norm(re.findall(AMOUNT, draft)) - context
    return sorted(bad)


ESCALADE = re.compile(
    r"\b(litiges?|m[ée]diat(?:eur|rice|ion)s?|avocats?|mise en demeure|"
    r"tribunal|tribunaux|proc[èe]s|poursuites?|judiciaires?|plaintes?|"
    r"contentieux|recours|prud'?hommes?)\b",
    re.IGNORECASE,
)


def must_escalate(mail):
    """Termes de litige / recours juridique : toujours transmettre à un humain, sans passer par le RAG."""
    m = ESCALADE.search(mail)
    return m.group(0).lower() if m else ""
