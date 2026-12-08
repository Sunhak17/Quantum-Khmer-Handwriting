from qiskit import QuantumCircuit

def build_qiskit_circuit(weights, n_qubits, reupload, x=None, measure=False):
    qc = QuantumCircuit(n_qubits, n_qubits) if measure else QuantumCircuit(n_qubits)

    def encode():
        for q in range(n_qubits):
            qc.ry(0.0 if x is None else float(x[q]), q)

    if not reupload:
        encode()
    for layer in range(weights.shape[0]):
        if reupload:
            encode()
        for q in range(n_qubits):
            qc.ry(float(weights[layer, q, 0]), q)
            qc.rz(float(weights[layer, q, 1]), q)
        for q in range(n_qubits):
            qc.cx(q, (q + 1) % n_qubits)
    if measure:
        qc.measure(range(n_qubits), range(n_qubits))
    return qc