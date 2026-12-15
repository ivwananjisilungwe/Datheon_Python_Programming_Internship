# Live Web Demo (Vercel)

Interactive web versions of three of the four internship tasks, powered
by the **actual Python task logic** running as Vercel serverless
functions (Python standard library only, no extra dependencies):

| Demo | Endpoint | Source task |
|---|---|---|
| Hangman | `POST /api/hangman` | `task_01_hangman/hangman.py` |
| Portfolio calculator | `POST /api/portfolio` | `task_02_stock_portfolio/portfolio.py` |
| Rule-based chatbot | `POST /api/chatbot` | `task_04_chatbot/chatbot.py` |

The curriculum files in `api/` are copies of the tested task modules
with a small HTTP handler appended; the front-end is a single static
`index.html`. The file organizer (Task 3) is **intentionally not** in
the web demo: a utility that moves files must never run on a public
server — it remains CLI-only by design.

## Deploying (Vercel, root directory = `demo/`)

1. Vercel dashboard → **Add New → Project → Import** this repository.
2. Set **Root Directory** to `demo`, framework preset **Other**.
3. Deploy. `vercel.json` pins `api/*.py` to the Python 3.12 runtime.

Endpoints accept/return JSON. Example:

```bash
curl -X POST "$DEMO_URL/api/chatbot" -H 'Content-Type: application/json' \
  -d '{"message":"What are your hours and pricing?","stage":"greeting","turns":0}'
```

Local handler behaviour was verified before deployment by serving each
`handler` class locally and exercising the same JSON payloads.
