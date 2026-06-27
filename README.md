# url_shortener

A FastAPI URL shortener API with in-memory storage.

## Prerequisites

- Python 3.12 or newer
- `pip`

## Setup (local machine)

Clone or copy the project, then from the project root:

```bash
python3 -m pip install -r requirements.txt
python3 -m pip install .
```

For development and tests:

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pip install -e .
```

Using a virtual environment is optional. If you want one, create it anywhere on your machine (it does not need to live in this project folder):

```bash
python3 -m venv ~/venvs/url-shortener
source ~/venvs/url-shortener/bin/activate   # Windows: ~/venvs/url-shortener\Scripts\activate
pip install -r requirements-dev.txt
pip install -e .
```

## Run

```bash
url-shortener
```

Or directly with uvicorn:

```bash
uvicorn url_shortener.app:app --host 127.0.0.1 --port 8000
```

The API starts at http://127.0.0.1:8000.

- Interactive docs: http://127.0.0.1:8000/docs
- Health check: `GET /health`
- Shorten a URL: `POST /shorten` returns `short_url` and `creation_time`
- Metadata: `GET /url_shortener/<hashcode>/metadata` returns `creation_time` and `access_count`
- Redirect: open `http://127.0.0.1:8000/url_shortener/<hashcode>` in a browser to go to the original long URL (increments access count)

URL mappings are stored on disk under `database/` (source of truth) and `cache/` (redirect lookups). Creation runs on a thread pool and writes to both folders in parallel; redirects read from `cache/` only. A lock prevents two URLs from receiving the same hashcode. Short URLs expire after 5 minutes and are deleted on access after expiration.

## Tests

```bash
pytest                 # all tests
pytest tests/unit      # unit tests only
pytest tests/integration  # integration tests only
```
