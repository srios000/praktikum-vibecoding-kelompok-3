import { useStore } from "@nanostores/react";
import { useEffect, useRef } from "react";

import { downloadCsv } from "../../lib/export";
import { $run } from "../../lib/stores";
import Button from "../atoms/Button";
import Card from "../atoms/Card";
import Notice from "../atoms/Notice";
import RunStat from "../molecules/RunStat";

/** User flow step 3: articles processed, failed, clusters found and time taken. */
export default function RunSummary() {
  const { status, result } = useStore($run);
  const ref = useRef<HTMLDivElement>(null);

  // On a phone the results sit below the input panel; bring them into view when a run finishes.
  useEffect(() => {
    const top = ref.current?.getBoundingClientRect().top;
    if (status !== "done" || top === undefined || top < window.innerHeight) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    ref.current?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
  }, [status, result]);

  if (!result) {
    return (
      <Card variant="empty">
        <h2 className="font-serif text-2xl font-semibold text-ink">No results yet</h2>
        <p className="mt-2 max-w-[60ch] text-graphite">
          {status === "loading"
            ? "Working on your articles. Topic groups and summaries appear here when the run finishes."
            : "Add news articles on the left and choose Summarize and cluster. Each article gets a short summary, and articles on the same topic are grouped together, in Indonesian or English."}
        </p>
      </Card>
    );
  }

  const { articles, failures, clusters, k, silhouette, seconds } = result;
  return (
    <div ref={ref} className="scroll-mt-4">
      <Card variant="plain" aria-label="Run summary" state={status === "loading" ? "busy" : "idle"}>
        <h2 className="sr-only">Run summary</h2>
        {status === "error" && (
          <Notice className="mb-4">The last run failed, so these are the results of the run before it.</Notice>
        )}
        <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-4">
          <RunStat value={String(articles.length)} label="articles summarized" />
          <RunStat value={String(failures.length)} label="couldn't be processed" />
          <RunStat value={String(clusters.length)} label="topic clusters" />
          <RunStat value={`${seconds.toFixed(1)} s`} label="time taken" />
        </dl>
        {(clusters.length > 0 || articles.length > 0) && (
          <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-graphite">
              {clusters.length > 0 && `k = ${k}`}
              {clusters.length > 0 && silhouette !== null && `, silhouette score ${silhouette.toFixed(2)}`}
            </p>
            {articles.length > 0 && (
              <Button variant="secondary" size="sm" onClick={() => downloadCsv(result)}>
                <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4" />
                  <path d="M12 4v11" />
                  <path d="m7 10 5 5 5-5" />
                </svg>
                Download CSV
              </Button>
            )}
          </div>
        )}
        {clusters.length === 0 && articles.length > 0 && (
          <Notice className="mt-4">
            Clustering needs at least 3 articles that were processed successfully, so only the
            summaries are shown.
          </Notice>
        )}
        {articles.length === 0 && (
          <Notice variant="error" className="mt-4">
            None of the articles could be processed. The reasons are listed under the failures.
          </Notice>
        )}
      </Card>
    </div>
  );
}
