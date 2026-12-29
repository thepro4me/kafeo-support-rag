"""Appel à LiteLLM, sans aucune bascule vers un autre modèle."""
import re
import time

from openai import RateLimitError

RETRIES = 4
MAX_WAIT = 65  # au-delà (quota journalier), inutile d'attendre


def _asked_wait(error):
    """Nombre de secondes demandé par Groq ou LiteLLM, 19 si rien n'est précisé."""
    header = error.response.headers.get("retry-after", "")
    if header.replace(".", "", 1).isdigit():
        return float(header)
    found = re.search(r"try again in (?:(\d+)m(?!s))?\s*([\d.]+)\s*(ms|s)", str(error), re.I)
    if not found:
        return 19
    minutes, value, unit = found.groups()
    return int(minutes or 0) * 60 + float(value) / (1000 if unit.lower() == "ms" else 1)


def make_llm(client, model, sleep=time.sleep):
    def create(messages):
        for attempt in range(RETRIES + 1):
            try:
                return client.chat.completions.with_raw_response.create(
                    model=model, messages=messages, temperature=0,
                    extra_body={"disable_fallbacks": True},
                )
            except RateLimitError as e:
                wait = _asked_wait(e)
                if attempt == RETRIES or wait > MAX_WAIT:
                    raise
                sleep(wait + 1)  # une seconde de marge

    def llm(messages):
        raw = create(messages)
        if raw.headers.get("x-litellm-attempted-fallbacks", "0") != "0":
            raise RuntimeError("réponse venue d'un modèle de secours : refusée")
        return raw.parse().choices[0].message.content
    return llm
