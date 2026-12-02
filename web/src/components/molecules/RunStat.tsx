type Props = { value: string; label: string };

export default function RunStat({ value, label }: Props) {
  return (
    <div className="flex flex-col-reverse">
      <dt className="text-sm text-graphite">{label}</dt>
      <dd className="font-serif text-3xl font-semibold text-ink tabular-nums">{value}</dd>
    </div>
  );
}
