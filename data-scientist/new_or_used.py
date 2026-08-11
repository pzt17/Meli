

from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from typing import Any

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score,
    roc_auc_score,
)
from sklearn.preprocessing import LabelEncoder



def build_dataset():
    data = [json.loads(x) for x in open("MLA_100k.jsonlines")]
    target = lambda x: x.get("condition")
    N = -10000
    X_train = data[:N]
    X_test = data[N:]
    y_train = [target(x) for x in X_train]
    y_test = [target(x) for x in X_test]
    for x in X_test:
        del x["condition"]
    return X_train, y_train, X_test, y_test


TITLE_PATTERNS = {
    "kw_nuevo": r"\bnuev[oa]s?\b",
    "kw_usado": r"\busad[oa]s?\b",
    "kw_antiguo": r"\bantigu[oa]s?\b",
    "kw_original": r"\boriginal(es)?\b",
    "kw_oferta": r"\boferta\b",
    "kw_excelente": r"\bexcelente\b",
    "kw_impecable": r"\bimpecable\b",
    "kw_como_nuevo": r"como\s+nuev",
    "kw_stock": r"\bstock\b",
    "kw_seminuevo": r"\bseminuev",
    "kw_outlet": r"\boutlet\b",
    "kw_reacond": r"reacondicion",
}

CATEGORICAL_KEYS = (
    "listing_type",
    "buying_mode",
    "ship_mode",
    "currency",
    "state",
    "status",
)


class NewOrUsedModel:
    """End-to-end feature extraction + classifier for item condition."""

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.prior_new = 0.5
        self.seller_counts: dict[Any, Counter] = defaultdict(Counter)
        self.cat_counts: dict[Any, Counter] = defaultdict(Counter)
        self.num_feature_names: list[str] = []
        self.encoders: dict[str, LabelEncoder] = {}
        self.tfidf = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=5,
            max_features=30_000,
            sublinear_tf=True,
        )
        self.svd = TruncatedSVD(n_components=50, random_state=random_state)
        self.clf = HistGradientBoostingClassifier(
            max_depth=8,
            learning_rate=0.08,
            max_iter=300,
            l2_regularization=0.1,
            random_state=random_state,
        )

    @staticmethod
    def _smoothed_rate(counter: Counter, prior: float) -> float:
        total = counter[0] + counter[1]
        if total == 0:
            return prior
        return (counter[1] + 1.0) / (total + 2.0)

    def _fit_target_stats(self, X: list[dict], y: np.ndarray) -> None:
        self.seller_counts = defaultdict(Counter)
        self.cat_counts = defaultdict(Counter)
        for item, label in zip(X, y):
            self.seller_counts[item.get("seller_id")][int(label)] += 1
            self.cat_counts[item.get("category_id")][int(label)] += 1
        self.prior_new = float(np.mean(y))

    def _seller_rate(self, seller_id: Any, leave_out_label: int | None = None) -> tuple[float, float]:
        counter = self.seller_counts[seller_id]
        if leave_out_label is None:
            return self._smoothed_rate(counter, self.prior_new), float(
                min(counter[0] + counter[1], 100)
            )
        adjusted = Counter(counter)
        if adjusted[leave_out_label] > 0:
            adjusted[leave_out_label] -= 1
        return self._smoothed_rate(adjusted, self.prior_new), float(
            min(adjusted[0] + adjusted[1], 100)
        )

    def _cat_rate(self, category_id: Any, leave_out_label: int | None = None) -> tuple[float, float]:
        counter = self.cat_counts[category_id]
        if leave_out_label is None:
            return self._smoothed_rate(counter, self.prior_new), float(
                min(counter[0] + counter[1], 500)
            )
        adjusted = Counter(counter)
        if adjusted[leave_out_label] > 0:
            adjusted[leave_out_label] -= 1
        return self._smoothed_rate(adjusted, self.prior_new), float(
            min(adjusted[0] + adjusted[1], 500)
        )

    def _numeric_features(
        self, item: dict, leave_out_label: int | None = None
    ) -> dict[str, float]:
        ship = item.get("shipping") or {}
        title = (item.get("title") or "").lower()
        warranty = str(item.get("warranty") or "").lower()
        price = float(item.get("price") or 0)
        avail = float(item.get("available_quantity") or 0)
        sold = float(item.get("sold_quantity") or 0)
        pics = item.get("pictures") or []
        tags = item.get("tags") or []
        attrs = item.get("attributes") or []
        payments = item.get("non_mercado_pago_payment_methods") or []
        variations = item.get("variations") or []

        seller_rate, seller_n = self._seller_rate(item.get("seller_id"), leave_out_label)
        cat_rate, cat_n = self._cat_rate(item.get("category_id"), leave_out_label)

        feats: dict[str, float] = {
            "log_price": math.log1p(max(price, 0.0)),
            "available_quantity": min(avail, 100.0),
            "sold_quantity": min(sold, 100.0),
            "avail_gt1": float(avail > 1),
            "sold_gt0": float(sold > 0),
            "n_pictures": float(len(pics)),
            "n_tags": float(len(tags)),
            "n_attrs": float(len(attrs)),
            "n_payments": float(len(payments)),
            "n_variations": float(len(variations)),
            "has_warranty": float(bool(warranty.strip())),
            "has_official_store": float(item.get("official_store_id") is not None),
            "has_parent": float(item.get("parent_item_id") is not None),
            "has_video": float(item.get("video_id") is not None),
            "has_original_price": float(item.get("original_price") is not None),
            "accepts_mp": float(bool(item.get("accepts_mercadopago"))),
            "automatic_relist": float(bool(item.get("automatic_relist"))),
            "free_shipping": float(bool(ship.get("free_shipping"))),
            "local_pick_up": float(bool(ship.get("local_pick_up"))),
            "initial_quantity": min(float(item.get("initial_quantity") or 0), 100.0),
            "seller_new_rate": seller_rate,
            "seller_n": seller_n,
            "cat_new_rate": cat_rate,
            "cat_n": cat_n,
            "title_len": float(len(title)),
            "title_n_words": float(len(title.split())),
            "warranty_len": float(len(warranty)),
            "w_garant": float("garant" in warranty),
            "w_mes": float("mes" in warranty),
            "w_ano": float("año" in warranty or "ano" in warranty),
            "w_fabrica": float("fabrica" in warranty or "fábrica" in warranty),
            "w_reputacion": float("reputacion" in warranty or "reputación" in warranty),
            "w_sin": float(bool(re.search(r"\bsin\b", warranty))),
        }
        for name, pattern in TITLE_PATTERNS.items():
            feats[name] = float(bool(re.search(pattern, title)))
        return feats

    @staticmethod
    def _categorical_values(item: dict) -> dict[str, str]:
        ship = item.get("shipping") or {}
        addr = item.get("seller_address") or {}
        state = ((addr.get("state") or {}).get("id")) or "unk"
        return {
            "listing_type": item.get("listing_type_id") or "unk",
            "buying_mode": item.get("buying_mode") or "unk",
            "ship_mode": ship.get("mode") or "unk",
            "currency": item.get("currency_id") or "unk",
            "state": state,
            "status": item.get("status") or "unk",
        }

    def _encode_categoricals(self, values_list: list[dict[str, str]], fit: bool) -> np.ndarray:
        encoded_cols = []
        for key in CATEGORICAL_KEYS:
            raw = [row[key] for row in values_list]
            if fit:
                encoder = LabelEncoder()
                encoder.fit(raw + ["__UNK__"])
                self.encoders[key] = encoder
            encoder = self.encoders[key]
            known = set(encoder.classes_)
            mapped = [v if v in known else "__UNK__" for v in raw]
            encoded_cols.append(encoder.transform(mapped))
        return np.column_stack(encoded_cols).astype(np.float64)

    def _titles(self, X: list[dict]) -> list[str]:
        return [(item.get("title") or "").lower() for item in X]

    def _build_matrix(
        self,
        X: list[dict],
        y: np.ndarray | None = None,
        fit: bool = False,
    ) -> np.ndarray:
        leave_out = y is not None and fit
        numeric_rows = []
        categorical_rows = []
        for idx, item in enumerate(X):
            label = int(y[idx]) if leave_out else None
            numeric_rows.append(self._numeric_features(item, leave_out_label=label))
            categorical_rows.append(self._categorical_values(item))

        if fit:
            self.num_feature_names = sorted(numeric_rows[0].keys())

        X_num = np.array(
            [[row[name] for name in self.num_feature_names] for row in numeric_rows],
            dtype=np.float64,
        )
        X_cat = self._encode_categoricals(categorical_rows, fit=fit)

        titles = self._titles(X)
        if fit:
            title_tfidf = self.tfidf.fit_transform(titles)
            title_svd = self.svd.fit_transform(title_tfidf)
        else:
            title_svd = self.svd.transform(self.tfidf.transform(titles))

        return np.hstack([X_num, X_cat, title_svd])

    def fit(self, X: list[dict], y_labels: list[str]) -> "NewOrUsedModel":
        y = np.array([1 if label == "new" else 0 for label in y_labels], dtype=np.int32)
        self._fit_target_stats(X, y)
        features = self._build_matrix(X, y=y, fit=True)
        self.clf.fit(features, y)
        return self

    def predict_proba_new(self, X: list[dict]) -> np.ndarray:
        features = self._build_matrix(X, fit=False)
        return self.clf.predict_proba(features)[:, 1]

    def predict(self, X: list[dict]) -> list[str]:
        proba = self.predict_proba_new(X)
        return ["new" if p >= 0.5 else "used" for p in proba]


def evaluate(y_true: list[str], y_pred: list[str], y_proba_new: np.ndarray) -> dict[str, float]:
    y_true_bin = np.array([1 if label == "new" else 0 for label in y_true])
    y_pred_bin = np.array([1 if label == "new" else 0 for label in y_pred])
    metrics = {
        "accuracy": float(accuracy_score(y_true_bin, y_pred_bin)),
        "roc_auc": float(roc_auc_score(y_true_bin, y_proba_new)),
        "f1_new": float(f1_score(y_true_bin, y_pred_bin, pos_label=1)),
        "f1_macro": float(f1_score(y_true_bin, y_pred_bin, average="macro")),
    }
    return metrics


if __name__ == "__main__":
    print("Loading dataset...")
    # Train and test data following sklearn naming conventions
    # X_train (X_test too) is a list of dicts with information about each item.
    # y_train (y_test too) contains the labels to be predicted (new or used).
    # The label of X_train[i] is y_train[i].
    # The label of X_test[i] is y_test[i].
    X_train, y_train, X_test, y_test = build_dataset()

    # Insert your code below this line:
    print(f"Train size: {len(X_train)} | Test size: {len(X_test)}")
    print(
        "Label distribution (train): "
        f"new={sum(1 for y in y_train if y == 'new')} "
        f"used={sum(1 for y in y_train if y == 'used')}"
    )

    model = NewOrUsedModel(random_state=42)
    print("Training model...")
    model.fit(X_train, y_train)

    print("Evaluating on held-out test set...")
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba_new(X_test)
    metrics = evaluate(y_test, y_pred, y_proba)

    print("\n=== Test metrics ===")
    print(f"Accuracy (primary) : {metrics['accuracy']:.4f}")
    print(f"ROC-AUC (secondary): {metrics['roc_auc']:.4f}")
    print(f"F1 (new)           : {metrics['f1_new']:.4f}")
    print(f"F1 (macro)         : {metrics['f1_macro']:.4f}")
    print("\nClassification report:")
    print(classification_report(y_test, y_pred, digits=4))

    if metrics["accuracy"] < 0.86:
        raise SystemExit("Accuracy below the required 0.86 threshold.")
    print("Requirement met: accuracy >= 0.86")
