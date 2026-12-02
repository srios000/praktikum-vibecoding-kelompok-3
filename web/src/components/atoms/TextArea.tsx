import type { TextareaHTMLAttributes } from "react";

type Props = TextareaHTMLAttributes<HTMLTextAreaElement>;

export default function TextArea({ className, ...rest }: Props) {
  return (
    <textarea
      className={`block min-h-56 w-full resize-y rounded-md border border-rule bg-surface p-3 text-sm leading-relaxed text-ink placeholder:text-graphite/70 focus:border-ink focus:outline-none ${className ?? ""}`}
      {...rest}
    />
  );
}
