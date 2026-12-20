# ARG 13 — MORPHYNNE

A dark, fictional digital archive built as a multi-site puzzle experience.

## Layout
- `sites/site-01` … `sites/site-10`: ten independent static sites for Render.
- `api/`: FastAPI final-answer verifier.
- Public files contain no final answer or private keys.

## Deployment
Create ten Render Static Sites from this repository. Set each Root Directory to its matching `sites/site-NN`, Build Command to `echo static`, Publish Directory to `.`.

Create one Render Web Service:
- Root Directory: `api`
- Build: `pip install -r requirements.txt`
- Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Health check: `/health`

Set `ARG_FINAL_PASSWORD_HASH` as a secret on the API service. Never commit the plaintext answer.
Set `ARG_ALLOWED_ORIGINS` to comma-separated deployed site origins.

The current sites are an atmospheric scaffold, not the completed puzzle. Puzzle clues and transitions must be authored and tested before public launch.
