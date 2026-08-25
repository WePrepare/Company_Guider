/**
 * What you gave, and taking it back (§7, EC-15.13).
 *
 * ── The debt this pays ──────────────────────────────────────────────────────
 * The backend endpoint's own docblock states the obligation:
 *
 *   *"The corpus asks students to give before it gives back, so it owes them a
 *   view of what they gave — and a deletion they can find without support."*
 *
 * `GET /submissions/mine` and `DELETE /submissions/{id}` have existed since the
 * module was written. Neither had a caller. So the product asked every student
 * for a three-minute account of a bad interview, promised anonymity, and then
 * offered no way to see it again or take it down — which makes the anonymity
 * promise the only one it was actually keeping.
 *
 * ── Withdrawing is not "undo", and the screen says so ───────────────────────
 * The delete is SOFT: the row is retained, and every claim the report supported
 * is re-verified without it. A fact that rested on two independent accounts can
 * drop from confirmed back to reported, which changes what other students read.
 * That is a real consequence of a private action, and hiding it behind the word
 * "delete" would be the kind of quiet inaccuracy this module exists to avoid.
 *
 * ── One honest limitation, stated on the page ───────────────────────────────
 * Identity here is `localStorage`, not a login (`candidate.ts` is explicit that
 * its id "is deliberately not an identity"). So this lists what THIS BROWSER
 * contributed. Clear the site data, or submit from a phone and open this on a
 * laptop, and the list is empty while the reports remain. Saying that out loud
 * is better than a student concluding their submission vanished.
 */

import { useState } from "react";

import { relativeDays } from "@ai/core";
import { useCompanySearch, useDeleteSubmission, useMySubmissions } from "../api";
import { globalSections } from "../nav";
import { OUTCOME_LABEL, type StoredSubmission } from "../types";
import { AppShell } from "../ui/AppShell";
import { Icon } from "../ui/Icon";
import {
  Btn,
  BtnLink,
  Callout,
  Empty,
  Panel,
  Pill,
  Section,
  SkeletonRows,
  Stat,
  StatRail,
} from "../ui/primitives";
import { localCandidateId } from "./candidate";

function SubmissionCard({
  submission,
  companyName,
  onWithdraw,
  busy,
}: {
  submission: StoredSubmission;
  companyName: string | undefined;
  onWithdraw: () => void;
  busy: boolean;
}) {
  const [confirming, setConfirming] = useState(false);
  const withdrawn = submission.deleted_at !== null;

  return (
    <li className={`panel p-4 ${withdrawn ? "opacity-70" : ""}`}>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <span className="font-medium text-ink">
          {companyName ?? `company ${submission.company_id.slice(0, 8)}`}
        </span>
        <Pill tone="strong">{OUTCOME_LABEL[submission.outcome]}</Pill>
        {submission.anonymous ? (
          <Pill tone="neutral" icon="shield">
            anonymous
          </Pill>
        ) : (
          <Pill tone="brand">named</Pill>
        )}
        {withdrawn && <Pill tone="contested">withdrawn</Pill>}
        <span className="provenance ml-auto">
          {relativeDays(submission.submitted_at)} · drive {submission.drive_date}
        </span>
      </div>

      {submission.narrative && (
        <blockquote className="measure mt-3 border-l-2 border-line pl-4 text-read text-pretty text-ink">
          {submission.narrative}
        </blockquote>
      )}
      {submission.tip && (
        <p className="mt-2 flex gap-2 rounded-md border border-line bg-surface-sunken px-3 py-2 text-sm text-ink">
          <Icon name="zap" size={15} className="mt-0.5 text-ink-faint" />
          <span>
            <strong className="font-medium">Your tip:</strong> {submission.tip}
          </span>
        </p>
      )}

      <div className="mt-3.5 flex flex-wrap items-center gap-x-3 gap-y-2">
        {!withdrawn && (
          <>
            <BtnLink
              to={`/companies/${submission.company_id}`}
              variant="secondary"
              size="sm"
              icon="building"
            >
              See the page it feeds
            </BtnLink>
            {confirming ? (
              <span className="flex flex-wrap items-center gap-2">
                <Btn
                  variant="danger"
                  size="sm"
                  icon="trash"
                  disabled={busy}
                  onClick={() => {
                    setConfirming(false);
                    onWithdraw();
                  }}
                >
                  Yes, withdraw it
                </Btn>
                <Btn variant="ghost" size="sm" onClick={() => setConfirming(false)}>
                  Keep it
                </Btn>
              </span>
            ) : (
              <Btn variant="ghost" size="sm" icon="trash" onClick={() => setConfirming(true)}>
                Withdraw
              </Btn>
            )}
          </>
        )}
        <span className="provenance" data-numeric>
          {submission.helpful_count}{" "}
          {submission.helpful_count === 1 ? "person" : "people"} found this helpful
        </span>
      </div>

      {confirming && (
        <p className="provenance mt-2 text-contested">
          this is not undo — every fact your report supported is re-verified without it, and one
          resting on two accounts can drop from confirmed back to reported
        </p>
      )}
    </li>
  );
}

export function MySubmissionsPage() {
  const candidateId = localCandidateId();
  const mine = useMySubmissions(candidateId);
  const remove = useDeleteSubmission(candidateId);
  // The full list, so a submission can be shown against its company's NAME
  // rather than a uuid. Cached under the same key the search page uses.
  const { data: companies } = useCompanySearch("");

  const nameOf = new Map((companies ?? []).map((c) => [c.id, c.canonical_name]));
  const rows = mine.data ?? [];
  const live = rows.filter((r) => r.deleted_at === null);
  const helpful = live.reduce((n, r) => n + r.helpful_count, 0);

  return (
    <AppShell sections={globalSections()}>
      <header>
        <p className="rule-label">Yours</p>
        <h1 className="mt-2 text-display font-semibold text-balance text-ink">
          What you have contributed
        </h1>
        <p className="measure mt-3 text-read text-pretty text-ink-soft">
          Every company page in this product is built out of reports like these. This is the
          record of yours, and the place to take one down.
        </p>
      </header>

      {mine.isLoading ? (
        <div className="mt-10">
          <SkeletonRows rows={2} />
        </div>
      ) : mine.isError ? (
        <div className="mt-10 max-w-2xl">
          <Callout tone="warn" title="We couldn't load your submissions.">
            <p className="mt-0.5">
              This is on our side. Nothing was lost — reload in a moment.
            </p>
          </Callout>
        </div>
      ) : (
        <>
          <div className="mt-8">
            <StatRail>
              <Stat
                value={live.length}
                label={live.length === 1 ? "report live" : "reports live"}
                sub="feeding company pages"
              />
              <Stat value={helpful} label="found helpful" sub="by other students" />
              <Stat
                value={rows.length - live.length}
                label="withdrawn"
                sub={rows.length === live.length ? "none" : "no longer counted"}
              />
              <Stat
                value={new Set(live.map((r) => r.company_id)).size}
                label="companies"
                sub="you have reported on"
              />
            </StatRail>
          </div>

          <div className="mt-10 space-y-10">
            <Section title="Your reports" icon="send" meta={`${rows.length} in total`}>
              {rows.length === 0 ? (
                <Empty
                  title="You haven't added a report yet"
                  icon="send"
                  action={
                    <BtnLink to="/companies" icon="search">
                      Find the company you sat
                    </BtnLink>
                  }
                >
                  <p>
                    If you have sat a drive, three minutes is the whole reason the next batch has
                    anything to read.
                  </p>
                </Empty>
              ) : (
                <ul className="space-y-3">
                  {rows.map((submission) => (
                    <SubmissionCard
                      key={submission.id}
                      submission={submission}
                      companyName={nameOf.get(submission.company_id)}
                      busy={remove.isPending}
                      onWithdraw={() => remove.mutate(submission.id)}
                    />
                  ))}
                </ul>
              )}
            </Section>

            {/*
              Stated plainly rather than discovered. A student who submits on a
              phone and opens this on a laptop sees an empty list, and without
              this paragraph the only available conclusion is that the product
              lost their work.
            */}
            <Section label="Worth knowing" icon="shield" title="How this list is worked out">
              <Panel tone="sunken" className="p-4">
                <p className="measure text-sm text-ink-soft">
                  There is no login here, on purpose — you were never asked for one. Your reports
                  are tied to an id stored in{" "}
                  <strong className="font-medium text-ink">this browser</strong>, which is enough
                  to count a “helpful” once per person and to show you this page, and is
                  deliberately not an identity.
                </p>
                <p className="measure mt-2 text-sm text-ink-soft">
                  So: submit on your phone and open this on a laptop and the list will be empty,
                  while the reports themselves are perfectly safe and still on the company pages.
                  Clearing this site's data has the same effect. If you need a report taken down
                  and cannot see it here, the placement cell can find it.
                </p>
                <p className="provenance mt-3">
                  this browser · {candidateId.slice(0, 8)}
                </p>
              </Panel>
            </Section>
          </div>
        </>
      )}
    </AppShell>
  );
}
