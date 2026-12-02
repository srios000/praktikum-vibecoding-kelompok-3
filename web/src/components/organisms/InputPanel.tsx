import { useStore } from "@nanostores/react";
import { useEffect } from "react";

import {
  $health,
  $input,
  $run,
  $settings,
  type InputTab,
  loadHealth,
  pastedCount,
  runBatch,
  urlLines,
} from "../../lib/stores";
import { $shared, keepInput, receiveShare } from "../../lib/share";
import Button from "../atoms/Button";
import Card from "../atoms/Card";
import FileInput from "../atoms/FileInput";
import Notice from "../atoms/Notice";
import Spinner from "../atoms/Spinner";
import TextArea from "../atoms/TextArea";
import SegmentedControl from "../molecules/SegmentedControl";
import SettingField from "../molecules/SettingField";
import SummaryLengthSlider from "../molecules/SummaryLengthSlider";
import TabBar from "../molecules/TabBar";

const K_OPTIONS = ["auto", "3", "4", "5", "6", "7", "8"] as const;
type KOption = (typeof K_OPTIONS)[number];

/** F1 input tabs, the run settings (F2, F3, F8) and the run button (user flow steps 1, 2 and 4). */
export default function InputPanel() {
  const input = useStore($input);
  const settings = useStore($settings);
  const health = useStore($health);
  const run = useStore($run);
  const shared = useStore($shared);
  const loading = run.status === "loading";

  useEffect(() => {
    keepInput();
    receiveShare();
    void loadHealth();
  }, []);

  const tabs: { id: InputTab; label: string; count: number }[] = [
    { id: "urls", label: "URLs", count: urlLines(input.urls).length },
    { id: "text", label: "Text", count: pastedCount(input.text) },
    { id: "csv", label: "CSV", count: input.csv ? 1 : 0 },
  ];

  const methodHint = {
    loading: "Checking whether an LLM server is available.",
    error: "Couldn't reach the server to check for an LLM, so summaries are extractive.",
    ready: health.llm
      ? "If the LLM fails on an article, that article gets an extractive summary instead."
      : "No LLM server is configured, so summaries are extractive.",
  }[health.status];

  return (
    <Card as="aside" aria-label="Articles and settings" className="space-y-6">
      {shared && (
        <div className="flex items-start justify-between gap-3">
          <Notice variant="progress" className="flex-1">
            {shared} Share more articles from other apps, or run the batch below.
          </Notice>
          <Button variant="ghost" size="sm" onClick={() => $shared.set(null)} aria-label="Dismiss">
            ✕
          </Button>
        </div>
      )}
      <div className="space-y-3">
        <TabBar
          idPrefix="input"
          tabs={tabs}
          active={input.tab}
          onSelect={(tab) => $input.setKey("tab", tab)}
        />

        <div role="tabpanel" id="input-panel-urls" aria-labelledby="input-tab-urls" hidden={input.tab !== "urls"} className="space-y-2">
          <TextArea
            aria-label="Article URLs, one per line"
            aria-describedby="urls-hint"
            placeholder={"https://www.example.com/news/article-1\nhttps://www.example.com/news/article-2"}
            spellCheck={false}
            value={input.urls}
            onChange={(event) => $input.setKey("urls", event.target.value)}
          />
          <p id="urls-hint" className="text-xs leading-snug text-graphite">
            One URL per line. Sites that block scraping or need JavaScript show up under failures, so
            keep a CSV as a backup.
          </p>
        </div>

        <div role="tabpanel" id="input-panel-text" aria-labelledby="input-tab-text" hidden={input.tab !== "text"} className="space-y-2">
          <TextArea
            aria-label="Pasted articles"
            aria-describedby="text-hint"
            placeholder={"Title of the first article\nFull text of the first article...\n---\nTitle of the next article\nFull text..."}
            value={input.text}
            onChange={(event) => $input.setKey("text", event.target.value)}
          />
          <p id="text-hint" className="text-xs leading-snug text-graphite">
            The first line of each article is its title. Put a line with only --- between articles.
            Articles under 40 words are skipped.
          </p>
        </div>

        <div role="tabpanel" id="input-panel-csv" aria-labelledby="input-tab-csv" hidden={input.tab !== "csv"} className="space-y-2">
          <FileInput
            id="csv-file"
            accept=".csv,text/csv"
            fileName={input.csv?.name ?? null}
            placeholder="No file chosen"
            aria-describedby="csv-hint"
            onFile={(file) => $input.setKey("csv", file)}
          />
          <div className="flex items-start justify-between gap-3">
            <p id="csv-hint" className="text-xs leading-snug text-graphite">
              UTF-8, comma-separated. Needs title and text columns; url, source and published_at
              are optional.
            </p>
            {input.csv && (
              <Button variant="ghost" size="sm" onClick={() => $input.setKey("csv", null)}>
                Remove file
              </Button>
            )}
          </div>
        </div>

        <p className="text-xs text-graphite">
          URLs, pasted text and the CSV all go into one batch of up to 100 articles.
        </p>
      </div>

      <SettingField label="Summary length" hint="A summary is also never longer than 25% of its article.">
        <SummaryLengthSlider
          value={settings.summary_sentences}
          onChange={(value) => $settings.setKey("summary_sentences", value)}
        />
      </SettingField>

      <SettingField label="Summary method" hint={methodHint} hintId="method-hint">
        <SegmentedControl
          label="Summary method"
          describedBy="method-hint"
          value={settings.summary_method}
          onChange={(value) => $settings.setKey("summary_method", value)}
          options={[
            { value: "extractive", label: "Extractive" },
            { value: "llm", label: "LLM", disabled: !health.llm },
          ]}
        />
      </SettingField>

      <SettingField
        label="Number of clusters"
        hint="Auto tries 3 to 8 and keeps the one with the best silhouette score."
        hintId="k-hint"
      >
        <SegmentedControl<KOption>
          label="Number of clusters"
          describedBy="k-hint"
          value={settings.k === null ? "auto" : (String(settings.k) as KOption)}
          onChange={(value) => $settings.setKey("k", value === "auto" ? null : Number(value))}
          options={K_OPTIONS.map((value) => ({ value, label: value === "auto" ? "Auto" : value }))}
        />
      </SettingField>

      <div className="space-y-3">
        <Button className="w-full" disabled={loading} onClick={() => void runBatch()}>
          {loading && <Spinner />}
          Summarize and cluster
        </Button>
        {loading && (
          <Notice variant="progress">
            Summarizing and clustering. A batch of 30 or more articles can take a minute.
          </Notice>
        )}
        {run.status === "error" && run.error && <Notice variant="error">{run.error}</Notice>}
      </div>
    </Card>
  );
}
