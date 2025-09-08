from typing import Dict, List, Tuple
import numpy as np
# import evaluate
from seqeval.metrics import precision_score, recall_score, f1_score, accuracy_score

# metric = evaluate.load("seqeval")


def _to_named_sequences(preds: np.ndarray, labels: np.ndarray, id2label: Dict[int, str]) -> Tuple[List[List[str]], List[List[str]]]:
    """Map id matrices to tag-name sequences while skipping MASK_LABEL."""
    y_true: List[List[str]] = []
    y_pred: List[List[str]] = []
    for pred_row, label_row in zip(preds, labels):
        t_row: List[str] = []
        p_row: List[str] = []
        for p_i, l_i in zip(pred_row, label_row):
            if int(l_i) == MASK_LABEL:
                continue
            t_row.append(id2label[int(l_i)])
            p_row.append(id2label[int(p_i)])
        y_true.append(t_row)
        y_pred.append(p_row)
    return y_true, y_pred

def compute_metrics_tuple(eval_pred, id2label: Dict[int, str]) -> Dict[str, float]:
    """Compute seqeval metrics without downloading anything from the HF Hub.
    `eval_pred` is the (predictions, labels) tuple passed by HF Trainer.
    """
    predictions, label_ids = eval_pred
    pred_ids = predictions.argmax(axis=-1)
    y_true, y_pred = _to_named_sequences(pred_ids, label_ids, id2label)
    
    
    return {
    "precision": precision_score(y_true, y_pred),
    "recall": recall_score(y_true, y_pred),
    "f1": f1_score(y_true, y_pred),
    "accuracy": accuracy_score(y_true, y_pred),
    }