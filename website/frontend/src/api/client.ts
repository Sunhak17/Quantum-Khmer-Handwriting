import type { PredictResult, QubitOption } from "../types";

const API_BASE = import.meta.env.VITE_API_URL ?? "";

export async function fetchQubitOptions(): Promise<QubitOption[]> {
  try {
    const r = await fetch(`${API_BASE}/api/qubit-options`);
    if (!r.ok) throw new Error();
    return (await r.json()) as QubitOption[];
  } catch {
    throw new Error(`Could not reach the backend at ${API_BASE}/api. Is uvicorn running?`);
  }
}

// FastAPI sends `detail` as a string for our own errors (400/413) and as a list of
// validation errors for malformed requests (422).
function errorMessage(detail: unknown, status: number): string {
  if (typeof detail === "string" && detail) return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { msg?: unknown };
    if (typeof first?.msg === "string") return `Invalid request: ${first.msg}`;
  }
  if (status === 413) return "Image is too large.";
  return `Prediction failed (HTTP ${status}).`;
}

export async function predict(
  image: string,
  nQubits: number,
): Promise<PredictResult> {
  const r = await fetch(`${API_BASE}/api/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ image, n_qubits: nQubits }),
  });
  if (!r.ok) {
    const body = await r.json().catch(() => ({}));
    throw new Error(errorMessage(body.detail, r.status));
  }
  return r.json() as Promise<PredictResult>;
}
