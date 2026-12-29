# Kafeo : brouillons de réponse sans invention (conception, 2026-12-27)

## Approches envisagées
- A (retenue) : petit service séparé dans ce dépôt. L'existant reste intact.
- B (écartée) : copier rag-service. Traîne pgvector et un code à moitié migré.

## Règles décidées
- Indexer docs/ uniquement, collection Qdrant `kafeo`, un morceau par titre `##`.
- Clé LiteLLM dédiée dans `.env` (hors git). Aucune bascule vers le modèle local pour Kafeo,
  sans toucher à la config globale de LiteLLM.
- tests/ sert à évaluer seulement : ni le code ni le prompt ne visent un mail précis.
- L'évaluation montre aussi les refus à tort.
- rag-service et agent-service ne sont pas modifiés. n8n : plus tard.
