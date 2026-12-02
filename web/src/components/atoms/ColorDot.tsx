import { cva, type VariantProps } from "class-variance-authority";

const dot = cva("inline-block shrink-0 rounded-full", {
  variants: { size: { sm: "size-2.5", md: "size-3.5" } },
  defaultVariants: { size: "md" },
});

/** `color` is a CSS value from lib/clusters.ts, e.g. var(--color-cluster-2). */
export default function ColorDot({ color, size }: VariantProps<typeof dot> & { color: string }) {
  return <span aria-hidden="true" className={dot({ size })} style={{ backgroundColor: color }} />;
}
