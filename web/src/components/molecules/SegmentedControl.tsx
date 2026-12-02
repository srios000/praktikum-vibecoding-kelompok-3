import Button from "../atoms/Button";

export type Option<T extends string> = { value: T; label: string; disabled?: boolean };

type Props<T extends string> = {
  label: string;
  options: Option<T>[];
  value: T;
  onChange: (value: T) => void;
  disabled?: boolean;
  describedBy?: string;
};

/** A row of buttons that behaves like a radio group. */
export default function SegmentedControl<T extends string>({
  label,
  options,
  value,
  onChange,
  disabled,
  describedBy,
}: Props<T>) {
  return (
    <div role="radiogroup" aria-label={label} aria-describedby={describedBy} className="flex flex-wrap gap-1.5">
      {options.map((option) => {
        const checked = option.value === value;
        return (
          <Button
            key={option.value}
            role="radio"
            aria-checked={checked}
            size="sm"
            variant={checked ? "selected" : "secondary"}
            disabled={disabled || option.disabled}
            onClick={() => onChange(option.value)}
          >
            {option.label}
          </Button>
        );
      })}
    </div>
  );
}
