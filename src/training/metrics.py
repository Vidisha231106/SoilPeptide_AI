from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score


def evaluate_logits(logits: np.ndarray, labels: np.ndarray) -> dict[str, float]:
    predictions = np.argmax(logits, axis=1)
    metrics: dict[str, float] = {
        "accuracy": float(accuracy_score(labels, predictions)),
        "precision": float(precision_score(labels, predictions, zero_division=0)),
        "recall": float(recall_score(labels, predictions, zero_division=0)),
        "f1": float(f1_score(labels, predictions, zero_division=0)),
    }

    unique_labels = np.unique(labels)
    if logits.shape[1] == 2 and len(unique_labels) > 1:
        metrics["roc_auc"] = float(roc_auc_score(labels, logits[:, 1]))

    cm = confusion_matrix(labels, predictions, labels=[0, 1])
    metrics["tn"] = float(cm[0, 0])
    metrics["fp"] = float(cm[0, 1])
    metrics["fn"] = float(cm[1, 0])
    metrics["tp"] = float(cm[1, 1])
    return metrics


def compute_metrics(eval_prediction: Any) -> dict[str, float]:
    logits, labels = eval_prediction
    logits_np = np.array(logits)
    labels_np = np.array(labels)
    return evaluate_logits(logits_np, labels_np)
