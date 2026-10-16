/**
 * The chrome every company screen shares.
 *
 * One data fetch, cached by react-query, so each screen calls `useCompanyPage`
 * independently and they all read the same response. That keeps the routes
 * flat and means a section can be linked to directly — which matters, because
 * "here is the Zoho process" is the message a senior actually sends.
 *
 * A section the data cannot support is DIMMED WITH A REASON rather than
 * hidden. A hidden link teaches nothing; a dimmed one that says "needs three
 * reports" teaches the student what the product is waiting for.
 */

import type { ReactNode } from "react";

import { ApiError } from "@ai/core";
import { isStaff } from "../lib/staff";
import type { CompanyPage } from "../types";
import { AppShell, type RailSection } from "../ui/AppShell";
import { Btn, BtnLink, Callout, SkeletonCompanyPage } from "../ui/primitives";

export function companySections(page: CompanyPage): RailSection[] {
  const base = `/companies/${page.company_id}`;
  const questions =
    (page.fact_blocks.questions_tech?.claims.length ?? 0) +
    (page.fact_blocks.questions_hr?.claims.length ?? 0);

  const sections: RailSection[] = [
    { to: base, label: "Overview", icon: "building" },
    {
      to: `${base}/questions`,
      label: "What they ask",
      icon: "listChecks",
      badge: questions || undefined,
      disabledReason: questions === 0 ? "No questions reported yet" : undefined,
    },
    {
      to: `${base}/prep`,
      label: "Your preparation",
      icon: "target",
      disabledReason:
        page.report_count < 3 ? "Needs at least three reports for this drive" : undefined,
    },
    {
      to: `${base}/experiences`,
      label: "Student experiences",
      icon: "quote",
      badge: page.experiences.length || undefined,
      disabledReason: page.experiences.length === 0 ? "No submissions yet" : undefined,
    },
    { to: `${base}/submit`, label: "I gave this drive", icon: "send" },
  ];

  /*
    Staff only — see `lib/staff.ts`. Students still reach the read-only
    compliance view: the "assembled …" provenance line on the overview links to
    it, which is the right place for "where did this page come from" and the
    wrong place for a crawl button.
  */
  if (isStaff()) {
    sections.push({ to: `${base}/sources`, label: "Official sources", icon: "document" });
  }

  return sections;
}

/**
 * The company name and one line about it, for the rail.
 *
 * Exported because the submission form needs the same rail without nesting
 * another `AppShell`. It renders `AppShell` DIRECTLY with these two values
 * rather than wrapping itself in `CompanyShell`, because swapping the wrapper
 * component when the cached page arrives would change the element type mid-edit
 * — React would unmount the form, and the student would lose focus and every
 * `useId` in it while typing.
 */
export function companyRailContext(page: CompanyPage): { title: string; sub: string } {
  const sub =
    page.report_count === 0
      ? "no reports yet"
      : `${page.report_count} ${page.report_count === 1 ? "report" : "reports"}`;
  return {
    title: page.company_name,
    sub: [sub, page.campus].filter(Boolean).join(" · "),
  };
}

export function CompanyShell({
  page,
  children,
}: {
  page: CompanyPage;
  children: ReactNode;
}) {
  return (
    <AppShell sections={companySections(page)} context={companyRailContext(page)}>
      {children}
    </AppShell>
  );
}

/**
 * Loading and error, in the shell, so the page does not jump on arrival.
 *
 * ── The two things this used to get wrong ───────────────────────────────────
 * **One: it collapsed every failure into one screen.** The condition was
 * `isLoading || error || !data`, so a company that does not exist and a backend
 * that is not running rendered the same card. Those are opposite problems: one
 * is a bad link the student can fix by going back, the other is nothing to do
 * with them and will fix itself. `ApiError` has carried `status` all along.
 *
 * **Two: the copy was a developer instruction shipped to students.** *"Is the
 * API running on port 8115?   start_company.bat"* — a port number and a Windows
 * batch file, on the error screen of a tool for people who did not clone the
 * repository. The literal string was the most unfinished thing in the app. The
 * technical detail still exists, because a demo where nobody can tell "server
 * down" from "bug" wastes everyone's time — it is just no longer the message.
 */
export function CompanyShellFallback({
  isLoading,
  error,
  onRetry,
}: {
  isLoading: boolean;
  /** The react-query error, so the status code can pick the message. */
  error?: unknown;
  onRetry: () => void;
}) {
  const status = error instanceof ApiError ? error.status : null;
  const notFound = status === 404;

  return (
    <AppShell>
      {isLoading ? (
        <SkeletonCompanyPage />
      ) : notFound ? (
        <div>
          <p className="rule-label">Not found</p>
          <h1 className="mt-2 text-title font-semibold text-ink">
            We don't have a company at this address.
          </h1>
          <p className="measure mt-3 text-read text-pretty text-ink-soft">
            The link may be old, or the name may be spelled differently in our list. We only hold
            companies that have visited your campus, or that the placement cell has added.
          </p>
          <div className="mt-6 flex flex-wrap gap-2">
            <BtnLink to="/companies" icon="search">
              Search the list
            </BtnLink>
          </div>
        </div>
      ) : (
        <div>
          <p className="rule-label">Nothing loaded</p>
          <h1 className="mt-2 text-title font-semibold text-ink">
            We couldn't reach the server.
          </h1>
          <p className="measure mt-3 text-read text-pretty text-ink-soft">
            This is on our side, not yours — nothing you typed caused it, and nothing you had
            open was lost. Try again in a moment.
          </p>
          <div className="mt-6 flex flex-wrap gap-2">
            <Btn onClick={onRetry} icon="refresh">
              Try again
            </Btn>
            <BtnLink to="/companies" variant="secondary">
              Back to the list
            </BtnLink>
          </div>
          {/* Kept, demoted, and marked as what it is. A person running the
              project locally needs it; a production build leaves it out
              (2026-10-16), since no student is running anything. */}
          {import.meta.env.DEV && (
            <div className="mt-8 max-w-md">
              <Callout tone="note" icon="code" title="If you are running this locally">
                <p className="provenance mt-1">
                  The M15 API answers on port 8115 — start it with{" "}
                  <span className="text-ink">start_company.bat</span>
                  {status ? ` · HTTP ${status}` : ""}
                </p>
              </Callout>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}
