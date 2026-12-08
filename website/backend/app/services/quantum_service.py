import numpy as np

from app.core import config
from src.quantum.quantum_model import apply_head, load_trained_model, make_qnode

_QUANTUM_CACHE = {}

def quantum_path(n_qubits):
    return config.QUANTUM_MODELS_DIR / f"{n_qubits}q" / "best.npz"

def get_quantum_model(n_qubits):
    if n_qubits not in _QUANTUM_CACHE:
        path = quantum_path(n_qubits)
        if not path.exists():
            _QUANTUM_CACHE[n_qubits] = None
        else:
            model = load_trained_model(path)
            qnode = make_qnode(n_qubits, n_layers=model["weights"].shape[0], reupload=model["reupload"])
            head = (model["head_weight"], model["head_bias"], model["log_scale"])
            _QUANTUM_CACHE[n_qubits] = (qnode, model["weights"], head)
    return _QUANTUM_CACHE[n_qubits]

def warm_up_circuit(n_qubits):
    qnode, weights = get_quantum_model(n_qubits)[:2]
    qnode(np.zeros(n_qubits), weights)

def quantum_probabilities(quantum_model, cnn_features):
    qnode, weights, head = quantum_model
    raw_output = np.array(qnode(np.asarray(cnn_features), weights))
    head_weight, head_bias, log_scale = head
    return apply_head(raw_output, head_weight, head_bias, log_scale)
