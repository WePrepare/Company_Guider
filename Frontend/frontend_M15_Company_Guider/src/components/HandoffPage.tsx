/**
 * Where a practice CTA lands when M15 is running on its own (§17.11, FR-15.12).
 *
 * `/mock`, `/practice` and `/plan` belong to M06, M05 and M16. They are
 * `feeds`, not `depends_on` — M15 never calls them, it hands the student over.
 * Inside the platform shell those routes resolve and this file is never
 * reached; running this repo alone they cannot, and the honest answer is the
 * one a missing upstream module gets: name the module, say what it would have
 * done, and leave the rest of the page trustworthy.
 *
 * What changed when the handoff endpoints landed: this page no longer only
 * apologises. It shows the **config M15 actually assembled** — the reported
 * round format, the gap-ranked topics, the report count behind them. That
 * turns a dead end into a handover a student can act on, and it is the
 * difference between "M06 isn't running" and "here is exactly what M06 would
 * have been given, and it came from eight reports".
 *
 * The alternative was the button we replaced — one that looked live and did
 * nothing. A student cannot tell a broken product from an unmounted route, so
 * we tell them (Rule 1).
 */

import { Link, useLocation, useSearchParams } from "react-router-dom";

import { useHandoff } from "../api";
import type { HandoffConfig } from "../types";
import { Panel, SkeletonRows } from "../ui/primitives";

type Kind = "mock" | "prep_plan" | "drill";

const HANDOFFS: Record<string, { kind: Kind; module: string; name: string; does: string }> = {
  "/mock": {
    kind: "mock",
    module: "M06",
    name: "Mock Interview Engine",
    does: "run a full mock configured to this company's reported round format",
  },
  "/practice": {
    kind: "drill",
    module: "M05",
    name: "Question Intelligence",
    does: "drill topic-matched practice items from the open-licensed banks",
  },
  "/plan": {
    kind: "prep_plan",
    module: "M16",
    name: "Study Planner",
    does: "turn your gaps and the drive date into a day-by-day plan",
  },
};

export function HandoffPage() {
  const { pathname } = useLocation();
  const [params] = useSearchParams();
  const target = HANDOFFS[pathname];
  const companyId = params.get("company");
  const topic = params.get("topic");

  const handoff = useHandoff(companyId ?? undefined, target?.kind ?? "mock");

  return (
    <main className="mx-auto max-w-2xl px-6 py-16">
      <Panel className="p-6">
        <p className="rule-label">Handoff</p>
        <h1 className="mt-1.5 text-title font-semibold text-ink">
          {target ? `This continues in ${target.module}` : "This continues in another module"}
        </h1>
        <p className="mt-3 text-sm text-ink-soft">
          {target ? (
            <>
              <strong className="font-medium text-ink">
                {target.module} {target.name}
              </strong>{" "}
              would {target.does}
              {topic && (
                <>
                  , starting with <strong className="font-medium text-ink">{topic}</strong>
                </>
              )}
              . It is a separate repo and is not running here, so the handoff stops at this page.
            </>
          ) : (
            <>
              That route belongs to another module of the platform, which is not running alongside
              this one.
            </>
          )}
        </p>

        {companyId && target && (
          <div className="mt-5 border-t border-line pt-4">
            <p className="rule-label">What it would have been given</p>
            {handoff.isPending && (
              <div className="mt-2">
                <SkeletonRows rows={3} />
              </div>
            )}
            {handoff.isError && (
              <p className="mt-2 text-sm text-ink-faint">
                We could not assemble the config just now. The company page itself is unaffected.
              </p>
            )}
            {handoff.data && <HandoffSummary config={handoff.data.handoff} />}
          </div>
        )}

        <p className="mt-4 text-sm text-ink-soft">
          Nothing on the company page depended on it — every fact you read there came from the
          corpus and the company's own material, and none of it came from a model.
        </p>
        <div className="mt-5 flex flex-wrap gap-2">
          <Link
            to={companyId ? `/companies/${companyId}` : "/companies"}
            className="inline-flex items-center rounded-md bg-brand px-3.5 py-1.5 text-sm font-medium text-white hover:bg-brand-hover"
          >
            ← Back to the company
          </Link>
          <Link
            to="/companies"
            className="inline-flex items-center rounded-md border border-line-strong px-3.5 py-1.5 text-sm font-medium text-ink transition-colors hover:bg-surface-sunken"
          >
            All companies
          </Link>
        </div>
      </Panel>
    </main>
  );
}

/**
 * The config, rendered with the counts that make it trustworthy.
 *
 * Every line here is a reported claim with corroboration behind it, so the
 * count travels with it. A round format shown without "6 reports" is
 * indistinguishable from one a model invented, which is the failure this
 * module exists to avoid.
 */
function HandoffSummary({ config }: { config: HandoffConfig }) {
  const topics = config.topics.filter((t) => t.topic);

  return (
    <div className="mt-2 space-y-3 text-sm">
      <p className="text-ink-soft">
        Assembled from <strong className="font-medium text-ink">{config.based_on_reports}</strong>{" "}
        student {config.based_on_reports === 1 ? "report" : "reports"} for{" "}
        <strong className="font-medium text-ink">{config.company}</strong>.
      </p>

      {config.rounds.length > 0 ? (
        <div>
          <p className="provenance">Round format</p>
          <ul className="mt-1 space-y-1">
            {config.rounds.map((round) => (
              <li key={round.text} className="flex flex-wrap items-baseline gap-x-2 text-ink">
                <span>{round.text}</span>
                <span className="provenance">
                  {round.corroboration_count} {round.corroboration_count === 1 ? "report" : "reports"}
                </span>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <p className="text-ink-faint">
          No round format is reported for this company yet, so the mock would have been generic
          rather than format-matched.
        </p>
      )}

      {topics.length > 0 && (
        <div>
          <p className="provenance">Topics, in the order it would drill them</p>
          <ul className="mt-1 flex flex-wrap gap-1.5">
            {topics.map((entry) => (
              <li
                key={entry.topic}
                className={`rounded-md border px-2 py-0.5 text-xs ${
                  entry.matches_gap
                    ? "border-brand/40 bg-brand/10 text-ink"
                    : "border-line text-ink-soft"
                }`}
              >
                {entry.topic}
                {entry.matches_gap && " · your gap"}
              </li>
            ))}
          </ul>
        </div>
      )}

      {config.weakest_topics && config.weakest_topics.length > 0 && (
        <p className="text-ink-soft">
          It would start on{" "}
          <strong className="font-medium text-ink">{config.weakest_topics.join(", ")}</strong>.
        </p>
      )}
    </div>
  );
}
