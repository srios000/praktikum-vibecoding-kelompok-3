import type { ClusterSummary } from "../../lib/api";
import Badge from "../atoms/Badge";

/** F10: the combined summary of a cluster, above the summaries of its articles. */
export default function ClusterDigest({ summary }: { summary: ClusterSummary }) {
  if (summary.sentences.length === 0) return null;
  return (
    <div className="mt-3 rounded-md border border-rule bg-surface px-4 py-3">
      <p className="flex flex-wrap items-center gap-1.5 text-xs text-graphite">
        <span className="font-medium tracking-wide uppercase">Cluster summary</span>
        {summary.fell_back && <Badge variant="warning">LLM unavailable, extractive summary shown</Badge>}
      </p>
      <p className="mt-1.5 max-w-[70ch] font-serif text-[0.975rem] leading-[1.75] text-ink">
        {summary.sentences.join(" ")}
      </p>
    </div>
  );
}
