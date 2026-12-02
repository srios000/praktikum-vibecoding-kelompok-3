import RangeInput from "../atoms/RangeInput";

type Props = { value: number; onChange: (value: number) => void; disabled?: boolean };

export default function SummaryLengthSlider({ value, onChange, disabled }: Props) {
  const text = `${value} ${value === 1 ? "sentence" : "sentences"}`;
  return (
    <div className="flex items-center gap-4">
      <RangeInput
        min={1}
        max={3}
        step={1}
        value={value}
        disabled={disabled}
        aria-label="Summary length"
        aria-valuetext={text}
        onChange={(event) => onChange(Number(event.target.value))}
      />
      <output className="w-24 shrink-0 text-sm tabular-nums text-ink">{text}</output>
    </div>
  );
}
