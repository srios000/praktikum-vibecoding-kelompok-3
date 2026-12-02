type Props = { inputRef: string; reason: string };

export default function FailureRow({ inputRef, reason }: Props) {
  return (
    <li className="grid gap-1 py-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] sm:gap-6">
      <span className="truncate text-sm text-ink" title={inputRef}>
        {inputRef}
      </span>
      <span className="text-sm text-signal">{reason}</span>
    </li>
  );
}
