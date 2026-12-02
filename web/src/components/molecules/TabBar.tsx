import type { KeyboardEvent } from "react";

import Badge from "../atoms/Badge";

export type Tab<T extends string> = { id: T; label: string; count: number };

type Props<T extends string> = {
  tabs: Tab<T>[];
  active: T;
  onSelect: (id: T) => void;
  idPrefix: string;
};

/** Tabs with arrow-key navigation. The count shows how many inputs each tab already holds. */
export default function TabBar<T extends string>({ tabs, active, onSelect, idPrefix }: Props<T>) {
  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
    const step = event.key === "ArrowRight" ? 1 : -1;
    const index = tabs.findIndex((t) => t.id === active);
    const next = tabs[(index + step + tabs.length) % tabs.length];
    onSelect(next.id);
    document.getElementById(`${idPrefix}-tab-${next.id}`)?.focus();
  }

  return (
    <div role="tablist" className="flex gap-1 border-b border-rule" onKeyDown={onKeyDown}>
      {tabs.map((tab) => {
        const selected = tab.id === active;
        return (
          <button
            key={tab.id}
            id={`${idPrefix}-tab-${tab.id}`}
            type="button"
            role="tab"
            aria-selected={selected}
            aria-controls={`${idPrefix}-panel-${tab.id}`}
            tabIndex={selected ? 0 : -1}
            onClick={() => onSelect(tab.id)}
            className={`-mb-px flex items-center gap-2 border-b-2 px-3 py-2 text-sm font-medium ${
              selected ? "border-ink text-ink" : "border-transparent text-graphite hover:text-ink"
            }`}
          >
            {tab.label}
            {tab.count > 0 && <Badge variant="warning">{tab.count}</Badge>}
          </button>
        );
      })}
    </div>
  );
}
