import type { ReactNode } from "react";

type Props = { label: string; hint?: ReactNode; hintId?: string; children: ReactNode };

/** A labelled group of controls. Uses fieldset/legend so button groups are announced together. */
export default function SettingField({ label, hint, hintId, children }: Props) {
  return (
    <fieldset className="space-y-2">
      <legend className="text-sm font-semibold text-ink">{label}</legend>
      {children}
      {hint && (
        <p id={hintId} className="text-xs leading-snug text-graphite">
          {hint}
        </p>
      )}
    </fieldset>
  );
}
