# Host FastAPI with Supabase Auth and Postgres

**Step-by-step guide:** [gregale.dev/articles/host-python-fastapi-with-supabase](https://gregale.dev/articles/host-python-fastapi-with-supabase).

## Run locally

Use Python 3.13 and a disposable Supabase project. Create two test users, run `setup.sql` in the project’s SQL editor, and insert a synthetic note for user A as described in the guide. Keep the database and Auth at Supabase.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v test_app
export SUPABASE_URL=https://YOUR_PROJECT.supabase.co
export SUPABASE_PUBLISHABLE_KEY=sb_publishable_REPLACE_ME
uvicorn main:app --host 127.0.0.1 --port 8080
```

The unittest uses a mock Supabase service. The real check is `GET /my-notes` with two valid signed-in user access tokens: A sees its synthetic note, B sees an empty list, and asking without a token gets 401. The [guide](https://gregale.dev/articles/host-python-fastapi-with-supabase) has the live two-user checklist. Never use a service-role or secret key in this sample.
