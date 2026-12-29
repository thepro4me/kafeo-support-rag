"""Vérifie que la clé Kafeo ne bascule pas vers un modèle de secours.

On provoque une vraie erreur chez le fournisseur (réponse demandée beaucoup trop longue).
Sans disable_fallbacks dans la requête : on teste ainsi le réglage de la CLÉ.
"""
import os

from openai import OpenAI

from kafeo.config import load_env

load_env()
client = OpenAI(base_url=os.environ["LITELLM_URL"], api_key=os.environ["KAFEO_LITELLM_KEY"],
                max_retries=0, timeout=120)
try:
    r = client.chat.completions.create(model="groq-fast", max_tokens=10_000_000,
                                       messages=[{"role": "user", "content": "Dis bonjour."}])
except Exception as e:
    print("Erreur reçue, aucune réponse de secours. Vérifie qu'elle vient bien de Groq :")
    print(str(e)[:600])
else:
    print(f"NON CONCLUANT ou ÉCHEC : une réponse est arrivée (modèle : {r.model}).")
    print("Regarde dans Langfuse quel modèle a répondu.")
