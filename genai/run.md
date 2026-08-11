# How to run

Needs Python 3.11+.

```bash
cd genai
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Then open http://127.0.0.1:8000 in a browser.

- API docs: http://127.0.0.1:8000/docs
- Example item: http://127.0.0.1:8000/api/items/MLA123456789

Run tests:

```bash
cd genai
source .venv/bin/activate
pytest
```
