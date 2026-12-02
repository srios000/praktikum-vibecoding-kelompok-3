import { cva, type VariantProps } from "class-variance-authority";
import type { ReactNode } from "react";

const card = cva("rounded-lg", {
  variants: {
    variant: {
      panel: "border border-rule bg-surface p-5",
      plain: "",
      empty: "border border-dashed border-rule px-6 py-10",
    },
    state: {
      idle: "",
      busy: "opacity-60",
    },
  },
  defaultVariants: { variant: "panel", state: "idle" },
});

type Props = VariantProps<typeof card> & {
  children: ReactNode;
  className?: string;
  as?: "section" | "div" | "aside";
  "aria-label"?: string;
  "aria-labelledby"?: string;
};

export default function Card({ variant, state, className, children, as: Tag = "section", ...rest }: Props) {
  return (
    <Tag className={card({ variant, state, className })} aria-busy={state === "busy" || undefined} {...rest}>
      {children}
    </Tag>
  );
}
