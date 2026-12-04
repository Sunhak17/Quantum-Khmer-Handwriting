import json
import sys

import numpy as np
from pennylane import numpy as pnp
from sklearn.metrics import classification_report

# Run as `python -m src.evaluation 6 8 12` from the repo root.
try:
    from .config import FEATURES_DIR, LABEL_MAP_PATH, QUANTUM_MODELS_DIR
    from .metrics import report_table
    from .quantum_model import apply_head, make_qnode
except ImportError:
    from config import FEATURES_DIR, LABEL_MAP_PATH, QUANTUM_MODELS_DIR
    from metrics import report_table
    from quantum_model import apply_head, make_qnode

def load_label_map():
    label_map = json.loads(LABEL_MAP_PATH.read_text(encoding="utf-8"))
    return {v: k for k, v in label_map.items()}

def evaluate(n_qubits):
    id_to_label = load_label_map()
    n_classes = len(id_to_label)

    data = np.load(FEATURES_DIR / f"input_alphabet_{n_qubits}_qubits.npz")
    X_test, y_test = pnp.array(data["test_features"]), data["test_labels"]

    model_path = QUANTUM_MODELS_DIR / f"{n_qubits}q" / "best.npz"
    d = np.load(model_path)
    weights = pnp.array(d["weights"])
    reupload = bool(d["reupload"]) if "reupload" in d.files else False
    qnode = make_qnode(n_qubits, n_layers=weights.shape[0], reupload=reupload)
    head_weight, head_bias, log_scale = d["head_weight"], d["head_bias"], float(d["log_scale"])

    eval_batch = 64
    probs_chunks = []
    for start in range(0, len(X_test), eval_batch):
        batch = X_test[start:start + eval_batch]
        raw = pnp.stack(qnode(batch, weights), axis=-1)
        probs_chunks.append(np.array(apply_head(raw, head_weight, head_bias, log_scale)))
    probs = np.concatenate(probs_chunks, axis=0)

    y_pred = probs.argmax(axis=1)
    accuracy = float((y_pred == y_test).mean())

    target_names = [id_to_label[i] for i in range(n_classes)]
    report = classification_report(
        y_test, y_pred, labels=list(range(n_classes)), target_names=target_names,
        output_dict=True, zero_division=0,
    )

    print("=" * 60)
    print(f"HYBRID QUANTUM-CLASSICAL ACCURACY ({n_qubits} QUBITS) ACCURACY: {accuracy * 100:.2f}%")
    print("=" * 60)
    print(report_table(report).to_string(index=False))
    print("=" * 60)
    return accuracy

if __name__ == "__main__":
    qubit_sizes = [int(a) for a in sys.argv[1:]] or [6, 8, 12]
    for n_qubits in qubit_sizes:
        evaluate(n_qubits)
        print()
