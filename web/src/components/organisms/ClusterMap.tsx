import { useStore } from "@nanostores/react";

import { clusterColor, sortClusters } from "../../lib/clusters";
import { $run } from "../../lib/stores";
import Card from "../atoms/Card";
import ColorDot from "../atoms/ColorDot";

/** F6 placeholder until the chart library is chosen. The legend already uses the cluster colors. */
export default function ClusterMap() {
  const { status, result } = useStore($run);
  if (!result || result.clusters.length === 0) return null;

  return (
    <Card aria-label="Map of articles" state={status === "loading" ? "busy" : "idle"}>
      <h2 className="text-lg font-semibold text-ink">Map of articles</h2>
      <div className="mt-3 flex h-56 items-center justify-center rounded-md border border-dashed border-rule text-sm text-graphite">
        {result.points.length} articles will be plotted here in 2D, one dot per article.
      </div>
      <ul className="mt-4 flex flex-wrap gap-x-5 gap-y-2">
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
