import { cva, type VariantProps } from "class-variance-authority";
import type { ReactNode } from "react";

const badge = cva("inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium", {
  variants: {
    variant: {
      neutral: "bg-paper text-graphite",
      keyword: "border border-rule bg-surface text-ink",
      lang: "bg-ink/8 text-graphite tabular-nums",
      warning: "bg-marker-soft text-ink",
    },
  },
  defaultVariants: { variant: "neutral" },
});

type Props = VariantProps<typeof badge> & { children: ReactNode; className?: string; title?: string };

export default function Badge({ variant, className, children, title }: Props) {
  return (
    <span className={badge({ variant, className })} title={title}>
      {children}
    </span>
  );
}
