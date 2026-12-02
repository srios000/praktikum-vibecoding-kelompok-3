// State shared between the React islands. Components read these with useStore().
import { map } from "nanostores";

import { getHealth, processBatch, type RunResult, type RunSettings } from "./api";

export type InputTab = "urls" | "text" | "csv";

/** What the user typed or picked. Never cleared, so a run can be repeated with new settings. */
export const $input = map<{ tab: InputTab; urls: string; text: string; csv: File | null }>({
  tab: "urls",
  urls: "",
  text: "",
  csv: null,
});

export const $settings = map<RunSettings>({
  summary_sentences: 3,
  summary_method: "extractive",
  k: null,
});

export const $health = map<{ status: "loading" | "ready" | "error"; llm: boolean }>({
  status: "loading",
  llm: false,
});

/** The last result stays visible while a new run is loading or after a failed run. */
export const $run = map<{
  status: "idle" | "loading" | "done" | "error";
  result: RunResult | null;
  error: string | null;
}>({ status: "idle", result: null, error: null });

/** Unique URLs, one per line. Duplicates are processed once (SPEC F1). */
export function urlLines(text: string): string[] {
  const lines = text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
  return [...new Set(lines)];
}

/** Pasted articles, split the same way as core/ingest: a line containing only ---. */
export function pastedCount(text: string): number {
  return text.split(/^\s*---\s*$/m).filter((chunk) => chunk.trim()).length;
}

export async function loadHealth(): Promise<void> {
  const response = await getHealth();
  if (response.ok) {
    $health.set({ status: "ready", llm: response.data.llm });
  } else {
    $health.set({ status: "error", llm: false });
  }
  if (!$health.get().llm && $settings.get().summary_method === "llm") {
    $settings.setKey("summary_method", "extractive");
  }
}

export async function runBatch(): Promise<void> {
  if ($run.get().status === "loading") return;
  const { urls, text, csv } = $input.get();
  const input = {
    urls: urlLines(urls),
    texts: text.trim() ? [text] : [],
    csv,
    settings: { ...$settings.get() },
  };
  if (!input.urls.length && !input.texts.length && !input.csv) {
    $run.set({ ...$run.get(), status: "error", error: "Add at least one URL, pasted article or CSV file." });
    return;
  }

  $run.set({ ...$run.get(), status: "loading", error: null });
  const response = await processBatch(input);
  if (response.ok) {
    $run.set({ status: "done", result: response.data, error: null });
  } else {
    $run.set({ ...$run.get(), status: "error", error: response.message });
  }
}
