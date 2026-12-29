# Kafeo Support — brouillons de réponse contrôlés (RAG)

Service qui transforme un mail de client en **brouillon de réponse sourcé**, qu'un humain valide avant envoi. Conçu pour un support e-commerce : répondre vite, **sans jamais inventer** de délai, de montant ou de promesse.

Démo : boutique fictive « Kafeo » (machines à café). Tout le contenu est fictif.

## Architecture

![Architecture Kafeo](assets/architecture.svg)

> 🎥 **Démo (2 min)** : https://youtu.be/-PFW0lk2DwE

## Principe

Mail client → recherche dans la base documentaire → le modèle rédige **uniquement** à partir des passages trouvés → contrôles automatiques → brouillon ou escalade vers un humain.

## Garde-fous (le cœur du projet)

- **Sources obligatoires** : un brouillon sans passage cité est refusé et transmis à un humain.
- **Aucun chiffre inventé** : tout montant / pourcentage / délai absent des passages déclenche un refus (`kafeo/guard.py`).
- **Escalade déterministe** : un litige / recours juridique (médiateur, avocat, mise en demeure…) est **toujours** transmis à un humain, sans passer par le modèle.
- **Le mail client est une donnée, pas une consigne** : les instructions qu'il contient sont ignorées (anti-injection).
- **Un humain valide** chaque réponse avant envoi.

## Statuts renvoyés

`repondu` · `partiel` · `transmettre` (escalade) · `erreur`

## Architecture

- **FastAPI** — endpoint `POST /draft {"mail": "..."}`
- **Qdrant** — base vectorielle (collection `kafeo`)
- **fastembed** — embeddings multilingues + reranker cross-encoder
- **LiteLLM** — passerelle LLM (clé virtuelle budgétée, modèle `groq-fast`)
- **n8n** — orchestration mail : réception → brouillon → validation / escalade par mail

## Lancer

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # puis remplir les clés
python ingest.py              # indexe docs/ dans Qdrant
uvicorn app:app --host 127.0.0.1 --port 8095
```

## Évaluation

```bash
python evaluate.py            # jeu de cas : réponses + escalades attendues
python -m pytest unit_tests/  # tests unitaires
```

## Sécurité

- Secrets en variables d'environnement (`.env`, hors git).
- Taille du mail bornée côté API ; détails internes non exposés dans la réponse.
- Service lié à une interface interne, derrière n8n.
