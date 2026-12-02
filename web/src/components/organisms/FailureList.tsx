import { useStore } from "@nanostores/react";

import { $run } from "../../lib/stores";
import Card from "../atoms/Card";
import FailureRow from "../molecules/FailureRow";

/** F7: every input that failed, with the reason. The rest of the batch is unaffected. */
export default function FailureList() {
  const { status, result } = useStore($run);
  if (!result || result.failures.length === 0) return null;

  return (
    <Card aria-labelledby="failures-heading" state={status === "loading" ? "busy" : "idle"}>
      <h2 id="failures-heading" className="text-lg font-semibold text-ink">
        Couldn't process {result.failures.length}{" "}
        {result.failures.length === 1 ? "input" : "inputs"}
      </h2>
      <p className="mt-1 text-sm text-graphite">
        {result.articles.length > 0
          ? "These were skipped. Everything else in the batch was still summarized."
          : "Fix these inputs and run again."}
      </p>
      <ul className="mt-2 divide-y divide-rule">
        {result.failures.map((failure, i) => (
          <FailureRow key={`${failure.input_ref}-${i}`} inputRef={failure.input_ref} reason={failure.reason} />
        ))}
      </ul>
    </Card>
  );
}
