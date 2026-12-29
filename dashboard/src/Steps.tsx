import type { Step } from "./api";
import { time } from "./format";

function tone(step: Step) {
  return step.text.startsWith("Refused:") ? "refused" : step.kind;
}

export function Steps({ steps }: Readonly<{ steps: Step[] }>) {
  return (
    <section className="panel">
      <h2>Agent&apos;s steps</h2>
      {steps.length === 0 ? (
        <p className="soft">No steps yet.</p>
      ) : (
        <ol className="steps" aria-live="polite">
          {steps.map((step) => (
            <li key={step.step_id} className={tone(step)}>
              <time className="mono" dateTime={step.created_at}>
                {time(step.created_at)}
              </time>
              <span>{step.text}</span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
