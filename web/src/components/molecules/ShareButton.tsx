import { useState } from "react";

import { shareText } from "../../lib/share";
import Button from "../atoms/Button";

type Props = { title: string; getText: () => string };

const LABEL = { idle: "Share", copied: "Copied", failed: "Couldn't share" } as const;

/** Opens the phone's share sheet, or copies the text where there is none (most desktops). */
export default function ShareButton({ title, getText }: Props) {
  const [state, setState] = useState<keyof typeof LABEL>("idle");

  async function share() {
    const outcome = await shareText(title, getText());
    if (outcome === "shared") return;
    setState(outcome === "copied" ? "copied" : "failed");
    setTimeout(() => setState("idle"), 2000);
  }

  return (
    <Button
      variant="secondary"
      size="sm"
      onClick={() => void share()}
      aria-label={`Share the ${title} cluster`}
      aria-live="polite"
    >
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M4 12v7a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-7" />
        <path d="M12 3v12" />
        <path d="m7 8 5-5 5 5" />
      </svg>
      {LABEL[state]}
    </Button>
  );
}
