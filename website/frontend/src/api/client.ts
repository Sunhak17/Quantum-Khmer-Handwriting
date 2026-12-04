import type { PredictResult, QubitOption } from "../types";

const API_BASE = import.meta.env.VITE_API_URL ?? "";

// Used until /api/limits answers, and if it can't be reached. Matches the backend default.
export const DEFAULT_MAX_IMAGE_BYTES = 5 * 1024 * 1024;

export async function fetchMaxImageBytes(): Promise<number> {
  try {
    const r = await fetch(`${API_BASE}/api/limits`);
    if (!r.ok) return DEFAULT_MAX_IMAGE_BYTES;
    const body = (await r.json()) as { max_image_bytes?: unknown };
    return typeof body.max_image_bytes === "number" && body.max_image_bytes > 0
      ? body.max_image_bytes
      : DEFAULT_MAX_IMAGE_BYTES;
  } catch {
    return DEFAULT_MAX_IMAGE_BYTES;
  }
}

export function formatBytes(n: number): string {
  const mb = n / (1024 * 1024);
  if (mb >= 1) return `${Number(mb.toFixed(1))} MB`;
  return `${Number((n / 1024).toFixed(1))} KB`;
}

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
