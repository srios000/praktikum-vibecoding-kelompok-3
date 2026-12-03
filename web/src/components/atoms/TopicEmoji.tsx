import type { Cluster } from "../../lib/api";
import { clusterTopic } from "../../lib/topics";

/** The topic emoji of a cluster, decorative: the label next to it already names the cluster. */
export default function TopicEmoji({ cluster }: { cluster: Pick<Cluster, "label" | "keywords"> }) {
  const topic = clusterTopic(cluster);
  if (!topic) return null;
  return (
    <span aria-hidden="true" title={topic.name} className="leading-none">
      {topic.emoji}
    </span>
  );
}
