import type { ReactNode } from "react";

import Badge from "../atoms/Badge";
import ColorDot from "../atoms/ColorDot";

type Props = {
  id: string;
  color: string;
  label: string;
  count: number;
  keywords: string[];
  action?: ReactNode;
};

export default function ClusterHeader({ id, color, label, count, keywords, action }: Props) {
  const showKeywords = keywords.length > 0 && label !== keywords.join(", ");
  return (
    <header className="flex flex-wrap items-baseline gap-x-3 gap-y-2">
      <ColorDot color={color} />
      <h3 id={id} className="text-xl font-semibold text-ink">
        {label}
      </h3>
      <span className="text-sm text-graphite tabular-nums">
        {count} {count === 1 ? "article" : "articles"}
      </span>
      {showKeywords && (
        <span className="flex flex-wrap gap-1.5">
          {keywords.map((keyword) => (
            <Badge key={keyword} variant="keyword">
              {keyword}
            </Badge>
          ))}
        </span>
      )}
      {action && <span className="ml-auto self-center">{action}</span>}
    </header>
  );
}
