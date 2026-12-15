import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
from pennylane import numpy as pnp
from sklearn.metrics import classification_report

from src.config import FEATURES_DIR, LABEL_MAP_PATH, QUANTUM_MODELS_DIR, QUBIT_SIZES
from src.utils.metrics import report_table
from src.quantum.quantum_model import eval_probs, load_trained_model, make_class_probs, make_qnode

def load_label_map():
    label_map = json.loads(LABEL_MAP_PATH.read_text(encoding="utf-8"))
    return {v: k for k, v in label_map.items()}

def evaluate(n_qubits):
    id_to_label = load_label_map()
    n_classes = len(id_to_label)

    data = np.load(FEATURES_DIR / f"input_alphabet_{n_qubits}_qubits.npz")
    X_test, y_test = pnp.array(data["test_features"]), data["test_labels"]

    model = load_trained_model(QUANTUM_MODELS_DIR / f"{n_qubits}q" / "best.npz")
    qnode = make_qnode(n_qubits, n_layers=model["weights"].shape[0], reupload=model["reupload"])
    params = (model["weights"], model["head_weight"], model["head_bias"], model["log_scale"])
    probs = eval_probs(make_class_probs(qnode), X_test, params)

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
    qubit_sizes = [int(a) for a in sys.argv[1:]] or QUBIT_SIZES
    for n_qubits in qubit_sizes:
        evaluate(n_qubits)
        print()
