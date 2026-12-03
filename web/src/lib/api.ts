// The only module that calls the backend. Types come from api-types.ts (npm run gen:api).
import type { components } from "./api-types";

type Schemas = components["schemas"];
export type Article = Schemas["Article"];
export type Cluster = Schemas["Cluster"];
export type ClusterSummary = Schemas["ClusterSummary"];
export type Failure = Schemas["Failure"];
export type Health = Schemas["Health"];
export type RunResult = Schemas["RunResult"];
export type RunSettings = Schemas["RunSettings"];
export type Summary = Schemas["Summary"];

export type ApiResult<T> = { ok: true; data: T } | { ok: false; message: string };

export type BatchInput = {
  urls: string[];
  texts: string[];
  csv: File | null;
  settings: RunSettings;
};

const UNREACHABLE = "Can't reach the server. Check that it is running, then try again.";

export async function getHealth(): Promise<ApiResult<Health>> {
  return request<Health>("/api/health", { method: "GET" });
}

/** Sends JSON, or multipart with the same JSON in `payload` when a CSV file is attached. */
export async function processBatch(input: BatchInput): Promise<ApiResult<RunResult>> {
  const payload = { urls: input.urls, texts: input.texts, settings: input.settings };
  if (input.csv) {
    const form = new FormData();
    form.append("payload", JSON.stringify(payload));
    form.append("csv", input.csv);
    return request<RunResult>("/api/process", { method: "POST", body: form });
  }
  return request<RunResult>("/api/process", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

async function request<T>(url: string, init: RequestInit): Promise<ApiResult<T>> {
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch {
    return { ok: false, message: UNREACHABLE };
  }
  const body: unknown = await response.json().catch(() => null);
  if (response.ok) return { ok: true, data: body as T };
  return { ok: false, message: errorMessage(response.status, body) };
}

function errorMessage(status: number, body: unknown): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (status === 422 && Array.isArray(detail)) {
    const fields = detail
      .map((d: { loc?: unknown[]; msg?: string }) => `${(d.loc ?? []).slice(1).join(".")}: ${d.msg}`)
      .join("; ");
    return `Some settings are not valid (${fields}).`;
  }
  if (typeof detail === "string") {
    if (status === 503) return `${detail}. Try again once the server is fully set up.`;
    return detail;
  }
  if (status >= 500) {
    return "The server hit an error while processing this batch. Try again, and check the server log if it happens again.";
  }
  if (status === 404 || status === 0) return UNREACHABLE;
  return `The request failed with status ${status}.`;
}
