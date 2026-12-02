type Props = {
  id: string;
  accept: string;
  fileName: string | null;
  placeholder: string;
  onFile: (file: File | null) => void;
  "aria-describedby"?: string;
};

/** The native input is visually hidden; the label shows the chosen file even after re-rendering. */
export default function FileInput({ id, accept, fileName, placeholder, onFile, ...rest }: Props) {
  return (
    <label
      htmlFor={id}
      className="flex cursor-pointer items-center gap-3 rounded-md border border-dashed border-rule bg-surface px-4 py-8 hover:border-ink focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-ink"
    >
      <input
        id={id}
        type="file"
        accept={accept}
        className="sr-only"
        onChange={(event) => {
          onFile(event.target.files?.[0] ?? null);
          event.target.value = "";
        }}
        {...rest}
      />
      <span className="shrink-0 rounded bg-ink px-3 py-1.5 text-sm font-medium text-paper">
        Choose file
      </span>
      <span className="truncate text-sm text-graphite">{fileName ?? placeholder}</span>
    </label>
  );
}
