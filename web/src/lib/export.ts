// F9: the result as a CSV file, built in the browser from the RunResult already on screen.
import type { RunResult } from "./api";
import { articleViews, sortClusters } from "./clusters";

const COLUMNS = [
  "article_id",
  "title",
  "url",
  "source",
  "published_at",
  "lang",
  "cluster_id",
  "cluster_label",
  "cluster_keywords",
  "cluster_summary",
  "summary",
  "summary_method",
  "fell_back",
] as const;

type Row = Record<(typeof COLUMNS)[number], string>;

/** One row per article, in the order the page shows them: largest cluster first. */
export function resultRows(result: RunResult): Row[] {
  const combined = new Map(result.cluster_summaries.map((c) => [c.cluster_id, c.sentences.join(" ")]));
  const groups = result.clusters.length
    ? sortClusters(result.clusters).map((cluster) => ({ cluster, ids: cluster.article_ids }))
    : [{ cluster: null, ids: undefined }];

  return groups.flatMap(({ cluster, ids }) =>
    articleViews(result, ids).map(({ article, summary }) => ({
      article_id: article.id,
      title: article.title,
      url: article.url ?? "",
      source: article.source ?? "",
      published_at: article.published_at ?? "",
      lang: article.lang,
      cluster_id: cluster ? String(cluster.id) : "",
      cluster_label: cluster?.label ?? "",
      cluster_keywords: cluster?.keywords.join(", ") ?? "",
      cluster_summary: cluster ? (combined.get(cluster.id) ?? "") : "",
      summary: summary?.sentences.join(" ") ?? "",
      summary_method: summary?.method ?? "",
      fell_back: summary ? String(summary.fell_back) : "",
    })),
  );
}

/** RFC 4180 quoting. A cell that a spreadsheet would run as a formula gets a leading '. */
function cell(value: string): string {
  const safe = /^[=+@\t\r]/.test(value) || /^-[^\d\s]/.test(value) ? `'${value}` : value;
  return /[",\r\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe;
}

export function resultCsv(result: RunResult): string {
  const lines = [COLUMNS.join(","), ...resultRows(result).map((row) => COLUMNS.map((c) => cell(row[c])).join(","))];
  return lines.join("\r\n") + "\r\n";
}

/** Saves the CSV with a byte order mark, so Excel reads the UTF-8 text correctly. */
export function downloadCsv(result: RunResult): void {
  const blob = new Blob(["﻿", resultCsv(result)], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `news-results-${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
