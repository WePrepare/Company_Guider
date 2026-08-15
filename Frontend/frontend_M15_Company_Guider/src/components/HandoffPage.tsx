/**
 * Where a practice CTA lands when M15 is running on its own (§17.11).
 *
 * `/mock`, `/practice` and `/plan` belong to M06, M10 and M16. They are
 * `feeds`, not `depends_on` — M15 never calls them, it only hands the student
 * over. Inside the platform shell those routes resolve and this file is never
 * reached; running this repo alone they cannot, and the honest answer is the
 * same one a missing upstream module gets: name the module, say what it would
 * have done, and leave the rest of the page trustworthy.
 *
 * The alternative was the button we replaced — one that looked live and did
 * nothing. A student cannot tell a broken product from an unmounted route, so
 * we tell them (Rule 1).
 */

import { Link, useLocation, useSearchParams } from "react-router-dom";

import { Panel } from "../ui/primitives";

const HANDOFFS: Record<string, { module: string; name: string; does: string }> = {
  "/mock": {
    module: "M06",
    name: "Mock Interview Engine",
    does: "run a full mock configured to this company's reported round format",
  },
  "/practice": {
    module: "M05",
    name: "Question Intelligence",
    does: "drill topic-matched practice items from the open-licensed banks",
  },
  "/plan": {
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
        <p className="mt-3 text-sm text-ink-soft">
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
