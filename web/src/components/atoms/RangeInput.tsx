import type { InputHTMLAttributes } from "react";

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, "type">;

export default function RangeInput({ className, ...rest }: Props) {
  return <input type="range" className={`w-full accent-ink ${className ?? ""}`} {...rest} />;
}
