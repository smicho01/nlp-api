# Embeddings & Vector Search with Postges Vector

## Dependencies

### Create Python virtual env

From project root, run:

`python3.11 -m venv .venv`

Activate it:

Mac / Linux:

`source .venv/bin/activate`

Windows:

`.venv\Scripts\activate`

You should now see (.venv) in your shell.

Confirm:

`which python`

### Install dependencies

Inside the activated environment:

```
pip install --upgrade pip
pip install flask flask-cors python-dotenv
pip install sentence-transformers transformers torch
pip install psycopg[binary]
```

### Create requirements.txt

After installing dependencies:

`pip freeze > requirements.txt`

---

# Docker

## Build the image

From project root:

```bash
docker build -t msc-embedding-api .
```

---

## Run container (Postgres on host - macOS example)

```bash
docker run --rm -p 9050:9050   -e DATABASE_URL="postgresql://student:password@host.docker.internal:5432/mscstudents"   -e API_TOKEN="my_secure_api_token"   -e SEARCH_LIMITS_COUNT=5   msc-embedding-api
```
