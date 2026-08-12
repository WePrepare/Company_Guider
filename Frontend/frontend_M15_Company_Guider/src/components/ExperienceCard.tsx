/**
 * A student's experience, rendered VERBATIM.
 *
 * This is the value that pure claim extraction destroys (M15 §3.2.3). A junior
 * reading "I over-prepared for the wrong thing" learns something no structured
 * field captures, so we never grind it into a claim record.
 *
 * Helpfulness orders these cards and nothing else — it must never feed the
 * promotion rule, because a report can be helpful precisely *because* it is an
 * outlier warning that the process changed (§16.7).
 */

import { relativeDays } from "@ai/core";
import { OUTCOME_LABEL, type RenderedExperience } from "../types";

export function ExperienceCard({
  experience,
  onHelpful,
  busy,
}: {
  experience: RenderedExperience;
  onHelpful?: () => void;
  busy?: boolean;
}) {
  const e = experience;
  return (
    <article className="rounded-lg border border-line bg-surface-raised p-3">
      <header className="flex flex-wrap items-baseline gap-x-2 text-xs text-ink-soft">
        <span className="font-medium text-ink">
          {e.candidate_id ? "Named student" : "Anonymous"}
        </span>
        <span aria-hidden>·</span>
        <span>{OUTCOME_LABEL[e.outcome]}</span>
        <span aria-hidden>·</span>
        <span>{relativeDays(e.submitted_at)}</span>
      </header>

      {e.round_summary.length > 0 && (
        <p className="mt-1 text-xs text-ink-faint">{e.round_summary.join(" → ")}</p>
      )}

      {e.narrative && <p className="mt-2 text-sm text-ink">“{e.narrative}”</p>}

      {e.tip && (
        <p className="mt-2 rounded border-l-2 border-brand bg-brand-soft/50 py-1 pl-2 text-sm text-ink">
          <span className="font-medium">Tip: </span>
          {e.tip}
        </p>
      )}

      <footer className="mt-2 flex items-center gap-2">
        <button
          type="button"
          onClick={onHelpful}
          disabled={busy || !onHelpful}
          aria-label={`Mark this experience helpful. Currently ${e.helpful_count} people found it helpful.`}
          className="rounded border border-line px-2 py-0.5 text-xs text-ink-soft hover:border-brand hover:text-brand disabled:opacity-50"
        >
          👍 Helpful
        </button>
        <span className="tabular text-xs text-ink-faint">
          {e.helpful_count} found this helpful
        </span>
      </footer>
    </article>
  );
}
