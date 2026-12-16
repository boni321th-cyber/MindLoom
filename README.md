# MindLoom User

## Deployment architecture

MindLoom User uses a Next.js frontend and a FastAPI backend for the Vercel deployment.

- Frontend: Next.js (root `package.json`)
- API: FastAPI application in `api/index.py`
- Vercel routes `/api/*` to `api/index.py` through `vercel.json`.
- The legacy Streamlit interface is retained as `streamlit_app.py`; it must not be named `app.py` at the repository root because Vercel may detect that filename as a Python Function entrypoint.

## Vercel settings

- Repository: `boni321th-cyber/MindLoom-user`
- Production branch: merge the Vercel migration/fix branch into `main`, then deploy `main`.
- Framework preset: Next.js
- Root directory: repository root
- Install command: `npm install`
- Build command: `npm run build`

Keep API credentials in Vercel Project Environment Variables. Never commit secrets to Git.

## Optional Streamlit run

If the legacy Streamlit interface is hosted separately, use:

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true
```

The existing FastAPI service uses:

```bash
uvicorn api.index:app --host 0.0.0.0 --port $PORT
```

Do not use the Streamlit start command for the FastAPI service, or vice versa.
