import { cva, type VariantProps } from "class-variance-authority";
import type { ReactNode } from "react";

const notice = cva("flex items-start gap-2 rounded-md px-3 py-2 text-sm leading-snug", {
  variants: {
    variant: {
      info: "bg-surface text-graphite border border-rule",
      progress: "bg-marker-soft text-ink",
      error: "bg-signal-soft text-signal",
    },
  },
  defaultVariants: { variant: "info" },
});

type Props = VariantProps<typeof notice> & { children: ReactNode; className?: string };

export default function Notice({ variant, className, children }: Props) {
  return (
    <div role={variant === "error" ? "alert" : "status"} className={notice({ variant, className })}>
      {children}
    </div>
  );
}
