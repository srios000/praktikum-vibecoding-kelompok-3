import Badge from "../atoms/Badge";

type Props = {
  id: string;
  title: string;
  url: string | null;
  source: string | null;
  lang: "id" | "en" | "other";
  sentences: string[];
  fellBack: boolean;
};

const LANG_LABEL = { id: "ID", en: "EN", other: "Other" } as const;
const LANG_NAME = { id: "Indonesian", en: "English", other: "Other language" } as const;

export default function ArticleItem({ id, title, url, source, lang, sentences, fellBack }: Props) {
  return (
    <article id={id} className="scroll-mt-6 py-4">
      <h4 className="font-serif text-lg leading-snug font-semibold text-ink">
        {url ? (
          <a href={url} target="_blank" rel="noreferrer" className="underline decoration-rule underline-offset-4 hover:decoration-ink">
            {title}
          </a>
        ) : (
          title
        )}
      </h4>
      <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-xs text-graphite">
        {source && <span>{source}</span>}
        <Badge variant="lang" title={LANG_NAME[lang]}>
          {LANG_LABEL[lang]}
        </Badge>
        {fellBack && <Badge variant="warning">LLM unavailable, extractive summary shown</Badge>}
      </div>
      {sentences.length > 0 ? (
        <p className="mt-2.5 max-w-[70ch] font-serif text-[0.975rem] leading-[1.75] text-ink">
          {sentences.map((sentence, i) => (
            <span key={i}>
              <span className="marker">{sentence}</span>{" "}
            </span>
          ))}
        </p>
      ) : (
        <p className="mt-2 text-sm text-graphite">No summary for this article.</p>
      )}
    </article>
  );
}
