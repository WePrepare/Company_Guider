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

import { ErrorNote } from "@ai/core";
import type { CompanyPage } from "../types";
import { AppShell, type RailSection } from "../ui/AppShell";
import { SkeletonRows } from "../ui/primitives";

export function companySections(page: CompanyPage): RailSection[] {
  const base = `/companies/${page.company_id}`;
  const questions =
    (page.fact_blocks.questions_tech?.claims.length ?? 0) +
    (page.fact_blocks.questions_hr?.claims.length ?? 0);

  return [
    { to: base, label: "Overview" },
    {
      to: `${base}/questions`,
      label: "What they ask",
      badge: questions || undefined,
      disabledReason: questions === 0 ? "No questions reported yet" : undefined,
    },
    {
      to: `${base}/prep`,
      label: "Your preparation",
      disabledReason:
        page.report_count < 3 ? "Needs at least three reports for this drive" : undefined,
    },
    {
      to: `${base}/experiences`,
      label: "Student experiences",
      badge: page.experiences.length || undefined,
      disabledReason: page.experiences.length === 0 ? "No submissions yet" : undefined,
    },
    { to: `${base}/submit`, label: "I gave this drive" },
    { to: `${base}/sources`, label: "Official sources" },
  ];
}

export function CompanyShell({
  page,
  children,
}: {
  page: CompanyPage;
  children: ReactNode;
}) {
  const sub =
    page.report_count === 0
      ? "no reports yet"
      : `${page.report_count} ${page.report_count === 1 ? "report" : "reports"}`;

  return (
    <AppShell
      sections={companySections(page)}
      context={{
        title: page.company_name,
        sub: [sub, page.campus].filter(Boolean).join(" · "),
      }}
    >
      {children}
    </AppShell>
  );
}

/** Loading and error, in the shell, so the page does not jump on arrival. */
export function CompanyShellFallback({
  isLoading,
  onRetry,
}: {
  isLoading: boolean;
  onRetry: () => void;
}) {
  return (
    <AppShell>
      {isLoading ? (
        <div className="space-y-8">
          <div className="space-y-3">
            <SkeletonRows rows={1} />
          </div>
          <SkeletonRows rows={3} />
        </div>
      ) : (
        <ErrorNote
          message="We couldn't load this company."
          detail="Is the API running on port 8115?   start_company.bat"
          onRetry={onRetry}
        />
      )}
    </AppShell>
  );
}
