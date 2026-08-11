# Predicting New vs Used Listings on MercadoLibre Argentina

**Technical test report — Data Scientist evaluation**

---

## Abstract

This report describes a supervised learning pipeline that predicts whether a MercadoLibre Argentina (MLA) marketplace listing is *new* or *used*. The model is trained and evaluated on `MLA_100k.jsonlines` using the official train/test split provided by `build_dataset` (90,000 / 10,000). The primary evaluation metric required by the assignment is accuracy, with a minimum of 0.86 on held-out data. The proposed solution uses gradient-boosted trees on engineered tabular and text features and achieves an accuracy of **0.9295**. ROC-AUC is adopted as a secondary metric (0.9810) to assess ranking quality independent of the decision threshold.

## 1. Introduction

Condition mislabeling on a marketplace affects search ranking, buyer trust, and dispute risk. The task is therefore to estimate \(P(\text{condition}=\text{new} \mid x)\) from listing metadata available at publication time, then produce a hard label for evaluation.

The dataset is nearly class-balanced (approximately 54% new / 46% used in both splits). Under this regime, accuracy is a meaningful primary objective, but it remains sensitive to the classification threshold. A complementary discrimination metric is therefore reported.

## 2. Data

| Split | Size | New | Used |
|-------|------|-----|------|
| Training | 90,000 | 48,352 (53.7%) | 41,648 (46.3%) |
| Test | 10,000 | 5,406 (54.1%) | 4,594 (45.9%) |

Labels are taken from the `condition` field. Following `build_dataset`, the test partition occupies the last 10,000 rows and has condition removed from the feature payload before evaluation.

## 3. Feature design

Features were selected according to three criteria: (i) availability at listing time (avoiding post-hoc leakage beyond fields present on the item payload); (ii) empirical association with condition observed during exploratory analysis; and (iii) interpretability for marketplace operations.

### 3.1 Structural and commercial signals

Inventory and listing-product fields provide strong separation. Multi-unit stock and prior sales correlate with commercial/new inventory (e.g., available quantity greater than one is associated with roughly 92–97% new). Listing type is highly informative (`free` listings are predominantly used; `gold_special` predominantly new). Indicators of professional selling behavior—automatic relisting, free shipping, and official store identifiers—likewise skew toward new. Buying mode, Mercado Pago acceptance, log-transformed price, and shipping/pick-up flags contribute additional, generally weaker signal.

### 3.2 Textual signals

Hand-crafted title keyword flags capture explicit condition language (`nuevo`, `usado`, `antiguo`, `impecable`, `como nuevo`, `stock`, and related patterns). Residual lexical structure is represented by TF-IDF (unigrams and bigrams) reduced with Truncated SVD to 50 components, which is compatible with tree-based models without an intractable sparse feature space. Warranty-related phrases (factory or duration cues versus reputation-style wording) further discriminate condition.

### 3.3 Aggregated historical rates

Seller- and category-level empirical new rates (with listing counts) are computed on the training set only, using leave-one-out style smoothing so that a row does not contribute its own label to its aggregate. Sellers and categories tend to specialize; these rates encode that structure without requiring a separate entity embedding model.

### 3.4 Excluded fields

Raw identifiers, picture URLs, and permalinks were discarded due to high cardinality and limited semantic value. Sparse nested structures with weak signal (e.g., coverage areas, empty location blobs) and geographic coordinates were also de-emphasized; administrative state already captures most geographic variation relevant to condition.

## 4. Model

The classifier is scikit-learn’s `HistGradientBoostingClassifier`, chosen as a strong tabular baseline that handles mixed numeric inputs without introducing an external gradient-boosting dependency. The feature matrix concatenates numeric engineered fields, label-encoded categoricals, and the 50 SVD components from title TF-IDF. Hard predictions use a probability threshold of 0.5 on the positive class *new*.

## 5. Evaluation protocol and metrics

### 5.1 Primary metric: accuracy

Accuracy is mandated by the evaluation brief. On the held-out test set the model attains **0.9295**, exceeding the required minimum of 0.86.

### 5.2 Secondary metric: ROC-AUC

ROC-AUC on the positive class *new* is reported as **0.9810**. This choice is motivated by three considerations. First, accuracy and F1 depend on a fixed threshold; operational costs of false “new” versus false “used” predictions need not be symmetric, so threshold-free ranking quality is informative. Second, although classes are nearly balanced, business costs remain asymmetric; AUC summarizes discrimination without committing to a single cost matrix. Third, high accuracy can coexist with poorly ordered scores; a high AUC confirms consistent separation useful for prioritization or human review queues.

Additional reference scores on the same split include F1 (new) 0.9338, F1 (macro) 0.9292, precision/recall (new) 0.9480 / 0.9201, and precision/recall (used) 0.9091 / 0.9406.

## 6. Reproducibility

```bash
cd data-scientist
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python new_or_used.py
```

Optional exploratory analysis is provided in `eda_new_or_used.ipynb`. Implementation details reside in `new_or_used.py`.

## 7. Conclusion

A gradient-boosted model on carefully selected inventory, listing, seller, category, and title features meets and exceeds the accuracy requirement on the official holdout, while ROC-AUC indicates strong ranking performance. The feature set emphasizes signals that are both predictive and operationally interpretable for marketplace condition prediction.
