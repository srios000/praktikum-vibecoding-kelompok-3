// Helpers for reading a RunResult. Cluster colors live here so the list and the map always match.
import type { Article, Cluster, RunResult, Summary } from "./api";

const PALETTE_SIZE = 8; // --color-cluster-0 to -7 in src/styles/global.css

export function clusterColor(clusterId: number): string {
  const index = ((clusterId % PALETTE_SIZE) + PALETTE_SIZE) % PALETTE_SIZE;
  return `var(--color-cluster-${index})`;
}

/** Largest cluster first (SPEC F5), ties by id so the order is stable. */
export function sortClusters(clusters: Cluster[]): Cluster[] {
  return [...clusters].sort((a, b) => b.article_ids.length - a.article_ids.length || a.id - b.id);
}

export type ArticleView = { article: Article; summary: Summary | undefined };

export function articleViews(result: RunResult, ids?: string[]): ArticleView[] {
  const articles = new Map(result.articles.map((a) => [a.id, a]));
  const summaries = new Map(result.summaries.map((s) => [s.article_id, s]));
  const order = ids ?? result.articles.map((a) => a.id);
  return order.flatMap((id) => {
    const article = articles.get(id);
    return article ? [{ article, summary: summaries.get(id) }] : [];
  });
}
