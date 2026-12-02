import { useStore } from "@nanostores/react";
import { useState } from "react";

import { clusterColor, sortClusters } from "../../lib/clusters";
import { $run } from "../../lib/stores";
import Card from "../atoms/Card";
import ColorDot from "../atoms/ColorDot";

// Drawing area in SVG units. The SVG scales to the card width and keeps this ratio.
const WIDTH = 640;
const HEIGHT = 360;
const PAD = 24;

/** F6: every article as one dot at its 2D PCA position, colored like its cluster in the list. */
export default function ClusterMap() {
  const { status, result } = useStore($run);
  const [hovered, setHovered] = useState<string | null>(null);
  if (!result || result.clusters.length === 0 || result.points.length === 0) return null;

  const titles = new Map(result.articles.map((a) => [a.id, a.title]));
  const labels = new Map(result.clusters.map((c) => [c.id, c.label]));

  // Scale the PCA coordinates into the drawing area. y is flipped so larger values sit higher.
  const xs = result.points.map((p) => p.x);
  const ys = result.points.map((p) => p.y);
  const [minX, maxX, minY, maxY] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const sx = (x: number) => PAD + ((x - minX) / (maxX - minX || 1)) * (WIDTH - 2 * PAD);
  const sy = (y: number) => HEIGHT - PAD - ((y - minY) / (maxY - minY || 1)) * (HEIGHT - 2 * PAD);

  const active = result.points.find((p) => p.article_id === hovered);

  function showArticle(articleId: string) {
    const target = document.getElementById(`article-${articleId}`);
    if (!target) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    target.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" });
  }

  return (
    <Card aria-labelledby="map-heading" state={status === "loading" ? "busy" : "idle"}>
      <h2 id="map-heading" className="text-lg font-semibold text-ink">
        Map of articles
      </h2>
      <p className="mt-1 text-sm text-graphite">
        Articles with similar content sit close together. Click a dot to jump to its summary.
      </p>

      <div className="relative mt-3">
        <svg
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          className="block h-auto w-full rounded-md bg-paper"
          role="img"
          aria-label={`${result.points.length} articles in ${result.clusters.length} clusters, plotted in two dimensions`}
          onMouseLeave={() => setHovered(null)}
        >
          {result.points.map((point) => {
            const isActive = point.article_id === hovered;
            return (
              <circle
                key={point.article_id}
                cx={sx(point.x)}
                cy={sy(point.y)}
                r={isActive ? 9 : 6.5}
                fill={clusterColor(point.cluster_id)}
                stroke="var(--color-surface)"
                strokeWidth={isActive ? 2.5 : 1.5}
                className="cursor-pointer"
                onMouseEnter={() => setHovered(point.article_id)}
                onClick={() => showArticle(point.article_id)}
              />
            );
          })}
        </svg>

        {active && (
          <div
            role="tooltip"
            className="pointer-events-none absolute z-10 w-max max-w-64 -translate-x-1/2 -translate-y-full rounded-md bg-ink px-3 py-2 text-xs leading-snug text-paper"
            style={{
              left: `${(sx(active.x) / WIDTH) * 100}%`,
              top: `calc(${(sy(active.y) / HEIGHT) * 100}% - 12px)`,
            }}
          >
            <span className="block font-semibold">{titles.get(active.article_id)}</span>
            <span className="mt-0.5 flex items-center gap-1.5 text-paper/80">
              <ColorDot size="sm" color={clusterColor(active.cluster_id)} />
              {labels.get(active.cluster_id)}
            </span>
          </div>
        )}
      </div>

      <ul className="mt-4 flex flex-wrap gap-x-5 gap-y-2" aria-label="Clusters">
        {sortClusters(result.clusters).map((cluster) => (
          <li key={cluster.id}>
            <a
              href={`#cluster-${cluster.id}`}
              className="flex items-center gap-2 text-sm text-ink hover:underline"
            >
              <ColorDot size="sm" color={clusterColor(cluster.id)} />
              {cluster.label}
            </a>
          </li>
        ))}
      </ul>
    </Card>
  );
}
