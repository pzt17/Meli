# How to run

Needs Python 3.11+. Dataset file `MLA_100k.jsonlines` must be in this folder.

```bash
cd data-scientist
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python new_or_used.py
```

This trains the model and prints accuracy / ROC-AUC on the holdout set. Target: accuracy ≥ 0.86.
