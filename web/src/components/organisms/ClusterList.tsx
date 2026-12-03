import { useStore } from "@nanostores/react";

import { type ArticleView, articleViews, clusterColor, sortClusters } from "../../lib/clusters";
import { clusterText } from "../../lib/share";
import { $run } from "../../lib/stores";
import ArticleItem from "../molecules/ArticleItem";
import ClusterDigest from "../molecules/ClusterDigest";
import ClusterHeader from "../molecules/ClusterHeader";
import ShareButton from "../molecules/ShareButton";

/** F4 and F5: each cluster with its label, size, and the summary of every article in it. */
export default function ClusterList() {
  const { status, result } = useStore($run);
  if (!result || result.articles.length === 0) return null;
  const busy = status === "loading";
  const dim = busy ? "opacity-60" : "";

  if (result.clusters.length === 0) {
    return (
      <section aria-labelledby="summaries-heading" aria-busy={busy || undefined} className={dim}>
        <h2 id="summaries-heading" className="font-serif text-2xl font-semibold text-ink">
          Summaries
        </h2>
        <Articles views={articleViews(result)} />
      </section>
    );
  }

  const digests = new Map(result.cluster_summaries.map((c) => [c.cluster_id, c]));
  return (
    <section aria-label="Topic clusters" aria-busy={busy || undefined} className={`space-y-10 ${dim}`}>
      <h2 className="sr-only">Topic clusters</h2>
      {sortClusters(result.clusters).map((cluster) => {
        const digest = digests.get(cluster.id);
        return (
          <section
            key={cluster.id}
            aria-labelledby={`cluster-${cluster.id}`}
            className="scroll-mt-6 border-l-4 pl-5"
            style={{ borderColor: clusterColor(cluster.id) }}
          >
            <ClusterHeader
              id={`cluster-${cluster.id}`}
              color={clusterColor(cluster.id)}
              label={cluster.label}
              count={cluster.article_ids.length}
              keywords={cluster.keywords}
              action={
                <ShareButton
                  title={cluster.label}
                  getText={() =>
                    clusterText(cluster.label, articleViews(result, cluster.article_ids), digest?.sentences)
                  }
                />
              }
            />
            {digest && <ClusterDigest summary={digest} />}
            <Articles views={articleViews(result, cluster.article_ids)} />
          </section>
        );
      })}
    </section>
  );
}

function Articles({ views }: { views: ArticleView[] }) {
  return (
    <div className="divide-y divide-rule">
      {views.map(({ article, summary }) => (
        <ArticleItem
          key={article.id}
          id={`article-${article.id}`}
          title={article.title}
          url={article.url}
          source={article.source}
          lang={article.lang}
          sentences={summary?.sentences ?? []}
          fellBack={summary?.fell_back ?? false}
        />
      ))}
    </div>
  );
}
