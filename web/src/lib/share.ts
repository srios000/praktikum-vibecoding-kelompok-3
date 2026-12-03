// Sharing on phones: articles shared into the installed app, and cluster results shared out.
import { atom } from "nanostores";

import type { ArticleView } from "./clusters";
import { $input, urlLines } from "./stores";

const STORAGE_KEY = "news-input";

/** Shown above the input after something was shared into the app. */
export const $shared = atom<string | null>(null);

/**
 * Keeps typed and shared URLs and text on the device, so articles shared one by one from other
 * apps add up into one batch. The CSV file is not kept.
 */
export function keepInput(): void {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "null");
    if (saved && typeof saved.urls === "string" && typeof saved.text === "string") {
      $input.setKey("urls", saved.urls);
      $input.setKey("text", saved.text);
      if (saved.text.trim() && !saved.urls.trim()) $input.setKey("tab", "text");
    }
  } catch {
    // Storage blocked or the saved value is broken: start empty.
  }
  $input.subscribe(({ urls, text }) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ urls, text }));
    } catch {
      // Storage full or blocked: the input still works for this visit.
    }
  });
}

const URL_PATTERN = /https?:\/\/[^\s<>"']+/;

/**
 * Reads what another app shared through the manifest's share_target (?title=&text=&url=).
 * A link goes into the URL list; text without a link becomes a pasted article.
 */
export function receiveShare(): void {
  const params = new URLSearchParams(window.location.search);
  const title = params.get("title")?.trim() ?? "";
  const text = params.get("text")?.trim() ?? "";
  const url = params.get("url")?.trim() ?? "";
  if (!title && !text && !url) return;
  window.history.replaceState(null, "", window.location.pathname);

  // Many Android apps put the link inside text instead of url.
  const link = url || text.match(URL_PATTERN)?.[0] || title.match(URL_PATTERN)?.[0];
  const { urls, text: pasted } = $input.get();

  if (link) {
    const before = urlLines(urls);
    if (before.includes(link)) {
      $shared.set("That link is already in the list.");
    } else {
      $input.setKey("urls", [...before, link].join("\n"));
      $shared.set(`Link added. ${before.length + 1} in the list.`);
    }
    $input.setKey("tab", "urls");
    return;
  }

  const article = title && !text.startsWith(title) ? `${title}\n${text}` : text || title;
  $input.setKey("text", pasted.trim() ? `${pasted.trim()}\n---\n${article}` : article);
  $input.setKey("tab", "text");
  $shared.set("Shared text added as an article.");
}

/** Plain text that reads well in a chat app: the cluster label and summary, then each article. */
export function clusterText(label: string, views: ArticleView[], combined: string[] = []): string {
  const articles = views.map(({ article, summary }) => {
    const lines = [article.title];
    if (summary?.sentences.length) lines.push(summary.sentences.join(" "));
    if (article.url) lines.push(article.url);
    return lines.join("\n");
  });
  return [label, ...articles].join("\n\n");
}

/** The phone's share sheet where there is one, otherwise the clipboard. */
export async function shareText(title: string, text: string): Promise<"shared" | "copied" | "failed"> {
  if (typeof navigator.share === "function") {
    try {
      await navigator.share({ title, text });
      return "shared";
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") return "failed";
      // Share sheet not allowed here: fall back to the clipboard.
    }
  }
  try {
    await navigator.clipboard.writeText(text);
    return "copied";
  } catch {
    return "failed";
  }
}
