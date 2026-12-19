/**
 * The reviewer surface (§6.7, FR-15.14).
 *
 * ── Why this had to be built ────────────────────────────────────────────────
 * Two strings shipped in this module that were promises the product could not
 * keep.
 *
 * `ReportClaim`'s confirmation: *"Thanks — a person will look at this… it goes
 * to a reviewer rather than straight onto the page."*
 * `SubmissionFormPage`'s: *"A person will read this one first."*
 *
 * Both were true about the BACKEND — `POST /claims/{id}/report` and
 * `POST /submissions` really do queue — and both were false about the product,
 * because `GET /submissions/queue`, `POST /submissions/{id}/review`,
 * `GET /admin/claim-reports` and `POST /admin/claim-reports/{id}/resolve` had
 * no caller anywhere in the app. There was no screen for the person to look
 * with. The backend author saw it coming and wrote it into a docblock: *"A
 * correction path with no queue behind it is a suggestion box."*
 *
 * ── The one decision this screen must not blur ──────────────────────────────
 * **Upholding a report marks the claim contested. It never deletes it.**
 *
 * That is §6.4 applied to moderation: when accounts disagree the page shows
 * both with their counts, because hiding the disagreement is the lie. Removal
 * is the takedown path — a different endpoint, a different legal basis, and a
 * different decision — so the two must never render as two flavours of the
 * same button. Uphold and dismiss sit together; takedown is not on this screen.
 *
 * Rejecting a submission is the heavier action of the two, and the copy says
 * why: it withdraws the evidence and re-verifies every claim it supported, so a
 * fact resting on two reports can drop from confirmed back to reported.
 */

import { useState } from "react";
import { Link } from "react-router-dom";

import { getSession, relativeDays } from "@ai/core";
import {
  useClaimReports,
  useResolveClaimReport,
  useReviewQueue,
  useReviewSubmission,
} from "../api";
import { isStaff } from "../lib/staff";
import { staffSections } from "../nav";
import {
  OUTCOME_LABEL,
  REPORT_REASON_LABEL,
  type ClaimReport,
  type QueuedSubmission,
} from "../types";
import { AppShell } from "../ui/AppShell";
import { Field, TextArea } from "../ui/fields";
import { Icon } from "../ui/Icon";
import {
  Btn,
  BtnLink,
  Callout,
  Empty,
  Pill,
  Section,
  SkeletonRows,
  Stat,
  StatRail,
} from "../ui/primitives";

/** Who is deciding. Recorded on the report so a decision has a name on it. */
const REVIEWER_KEY = "m15.reviewer-name";

/** The signed-in person's name, so nobody has to set one by hand (2026-12-10). A name set earlier the old way still wins. */
function reviewerName(): string {
  try {
    return localStorage.getItem(REVIEWER_KEY) || getSession()?.name || "";
  } catch {
    return getSession()?.name ?? "";
  }
}

/* ------------------------------------------------------------------ */
/*  A queued submission                                                */
/* ------------------------------------------------------------------ */

function SubmissionRow({ submission }: { submission: QueuedSubmission }) {
  const review = useReviewSubmission();
  const [note, setNote] = useState("");
  const [confirmingReject, setConfirmingReject] = useState(false);

  return (
    <li className="panel p-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <Pill tone="strong">{OUTCOME_LABEL[submission.outcome]}</Pill>
        {submission.anonymous && <Pill tone="neutral">anonymous</Pill>}
        <span className="provenance">
          drive {submission.drive_date}
          {submission.campus && ` · ${submission.campus}`}
        </span>
        <span className="provenance ml-auto">
          submitted {relativeDays(submission.submitted_at)}
        </span>
      </div>

      {/*
        Why it is HERE, not just that it is. A reviewer given a queue with no
        reason per row has to re-derive the decision the verifier already made.
      */}
      {submission.verification_flags.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {submission.verification_flags.map((flag) => (
            <Pill key={flag} tone="reported" icon="alert">
              {flag.replace(/_/g, " ")}
            </Pill>
          ))}
        </div>
      )}

      <dl className="mt-3 grid gap-x-6 gap-y-1 text-xs sm:grid-cols-3">
        <div className="flex justify-between gap-2 border-b border-hairline py-1">
          <dt className="text-ink-soft">Plausible</dt>
          <dd className="provenance">{submission.verification_plausible ? "yes" : "no"}</dd>
        </div>
        <div className="flex justify-between gap-2 border-b border-hairline py-1">
          <dt className="text-ink-soft">Consistency</dt>
          <dd className="provenance" data-numeric>
            {submission.verification_consistency.toFixed(2)}
          </dd>
        </div>
        <div className="flex justify-between gap-2 border-b border-hairline py-1">
          <dt className="text-ink-soft">Duplicate of</dt>
          <dd className="provenance">
            {submission.verification_duplicate_of
              ? submission.verification_duplicate_of.slice(0, 8)
              : "—"}
          </dd>
        </div>
      </dl>

      {submission.narrative && (
        <blockquote className="measure mt-3 border-l-2 border-line pl-4 text-read text-pretty text-ink">
          {submission.narrative}
        </blockquote>
      )}
      {submission.tip && (
        <p className="mt-2 flex gap-2 rounded-md border border-line bg-surface-sunken px-3 py-2 text-sm text-ink">
          <Icon name="zap" size={15} className="mt-0.5 text-ink-faint" />
          <span>
            <strong className="font-medium">Their tip:</strong> {submission.tip}
          </span>
        </p>
      )}

      <div className="mt-4">
        <Field
          label="Note"
          optional
          hint="Recorded with the decision. Write what a second reviewer would need."
        >
          {({ id, describedBy }) => (
            <TextArea
              id={id}
              aria-describedby={describedBy}
              rows={2}
              value={note}
              onChange={(event) => setNote(event.target.value)}
              placeholder="Round count disagrees with the four reports already on file."
            />
          )}
        </Field>
      </div>

      {review.isError && (
        <p role="alert" className="mt-3 flex items-center gap-1.5 text-sm text-contested">
          <Icon name="alert" size={14} />
          That didn't save. Nothing was decided — try again.
        </p>
      )}

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Btn
          icon="check"
          disabled={review.isPending}
          onClick={() =>
            review.mutate({ submissionId: submission.id, accepted: true, note })
          }
        >
          Accept
        </Btn>

        {/*
          Two steps, because this one is not reversible from the UI and it
          changes what other students see. Rejecting withdraws the evidence and
          re-verifies every claim it supported.
        */}
        {confirmingReject ? (
          <span className="flex flex-wrap items-center gap-2">
            <Btn
              variant="danger"
              icon="trash"
              disabled={review.isPending}
              onClick={() => {
                setConfirmingReject(false);
                review.mutate({ submissionId: submission.id, accepted: false, note });
              }}
            >
              Yes, reject and re-verify
            </Btn>
            <Btn variant="ghost" onClick={() => setConfirmingReject(false)}>
              Cancel
            </Btn>
          </span>
        ) : (
          <Btn variant="secondary" disabled={review.isPending} onClick={() => setConfirmingReject(true)}>
            Reject
          </Btn>
        )}

        <BtnLink
          to={`/companies/${submission.company_id}`}
          variant="ghost"
          size="sm"
          iconAfter="arrowRight"
        >
          See the page this affects
        </BtnLink>
      </div>

      {confirmingReject && (
        <p className="provenance mt-2 text-contested">
          every claim this report supported is re-verified without it — a confirmed fact
          resting on two reports can drop back to reported
        </p>
      )}
    </li>
  );
}

/* ------------------------------------------------------------------ */
/*  A reported claim                                                   */
/* ------------------------------------------------------------------ */

function ReportRow({ report }: { report: ClaimReport }) {
  const resolve = useResolveClaimReport();
  const [resolution, setResolution] = useState("");
  const decided = report.reviewed_at !== null;

  return (
    <li className="panel p-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <Pill tone="contested" icon="alert">
          {REPORT_REASON_LABEL[report.reason]}
        </Pill>
        {decided && (
          <Pill tone={report.upheld ? "reported" : "neutral"}>
            {report.upheld ? "upheld — claim marked contested" : "dismissed"}
          </Pill>
        )}
        <span className="provenance ml-auto">filed {relativeDays(report.created_at)}</span>
      </div>

      {report.note && (
        <blockquote className="measure mt-3 border-l-2 border-line pl-4 text-read text-pretty text-ink">
          {report.note}
        </blockquote>
      )}

      <p className="provenance mt-2">
        claim {report.claim_id.slice(0, 8)} ·{" "}
        {report.candidate_id ? `reported by ${report.candidate_id.slice(0, 8)}` : "anonymous"}
      </p>

      {decided ? (
        report.resolution && (
          <p className="mt-3 text-sm text-ink-soft">
            <strong className="font-medium text-ink">Resolution:</strong> {report.resolution}
          </p>
        )
      ) : (
        <>
          <div className="mt-4">
            <Field label="Resolution" optional hint="Shown to no student; kept for the audit.">
              {({ id, describedBy }) => (
                <TextArea
                  id={id}
                  aria-describedby={describedBy}
                  rows={2}
                  value={resolution}
                  onChange={(event) => setResolution(event.target.value)}
                  placeholder="Checked against the two 2026 reports — the round count did change."
                />
              )}
            </Field>
          </div>

          {resolve.isError && (
            <p role="alert" className="mt-3 flex items-center gap-1.5 text-sm text-contested">
              <Icon name="alert" size={14} />
              That didn't save. Nothing was decided — try again.
            </p>
          )}

          <div className="mt-4 flex flex-wrap items-center gap-2">
            <Btn
              icon="scales"
              disabled={resolve.isPending}
              onClick={() =>
                resolve.mutate({
                  reportId: report.id,
                  upheld: true,
                  resolution,
                  reviewedBy: reviewerName(),
                })
              }
            >
              Uphold
            </Btn>
            <Btn
              variant="secondary"
              disabled={resolve.isPending}
              onClick={() =>
                resolve.mutate({
                  reportId: report.id,
                  upheld: false,
                  resolution,
                  reviewedBy: reviewerName(),
                })
              }
            >
              Dismiss
            </Btn>
            <span className="provenance">
              upholding marks the claim <strong className="text-ink">contested</strong>, never
              deleted — the page then shows both accounts with their counts
            </span>
          </div>
        </>
      )}
    </li>
  );
}

/* ------------------------------------------------------------------ */
/*  The page                                                           */
/* ------------------------------------------------------------------ */

export function ReviewPage() {
  const staff = isStaff();
  const [includeReviewed, setIncludeReviewed] = useState(false);
  const queue = useReviewQueue(staff);
  const reports = useClaimReports(includeReviewed, staff);

  if (!staff) {
    return (
      <AppShell>
        <header>
          <p className="rule-label">Review</p>
          <h1 className="mt-2 text-title font-semibold text-ink">This screen is for staff.</h1>
          <p className="measure mt-3 text-read text-pretty text-ink-soft">
            It holds the submissions and reported facts waiting for a human decision, and the
            decisions change what every student reads. If you are on the placement cell, sign in
            as placement staff.
          </p>
        </header>
        <div className="mt-6">
          <BtnLink to="/companies" icon="search">
            Find a company
          </BtnLink>
        </div>
      </AppShell>
    );
  }

  const waiting = queue.data ?? [];
  const open = (reports.data ?? []).filter((r) => r.reviewed_at === null);
  const closed = (reports.data ?? []).filter((r) => r.reviewed_at !== null);

  return (
    <AppShell sections={staffSections()}>
      <header>
        <p className="rule-label">Placement cell</p>
        <h1 className="mt-2 text-display font-semibold text-balance text-ink">
          Waiting for a person
        </h1>
        <p className="measure mt-3 text-read text-pretty text-ink-soft">
          Everything here was promised a human decision by a screen a student saw. A submission
          held back says “a person will read this one first”; a reported fact says “a person will
          look at this”. This is where that happens.
        </p>
      </header>

      <div className="mt-8">
        <StatRail>
          <Stat
            value={waiting.length}
            label={waiting.length === 1 ? "submission held" : "submissions held"}
            sub="flagged by the verifier"
          />
          <Stat
            value={open.length}
            label={open.length === 1 ? "reported fact" : "reported facts"}
            sub="students say something is wrong"
          />
          <Stat value={closed.length} label="already decided" sub="this queue's history" />
          <Stat
            value={waiting.length + open.length}
            label="total open"
            sub={waiting.length + open.length === 0 ? "nothing waiting" : "needs a decision"}
          />
        </StatRail>
      </div>

      <div className="mt-10 space-y-10">
        <Section
          label="Experiences"
          icon="send"
          title="Submissions held for a decision"
          meta={`${waiting.length} waiting`}
        >
          {queue.isLoading ? (
            <SkeletonRows rows={2} />
          ) : queue.isError ? (
            <Callout tone="warn" title="The queue didn't load.">
              <p className="mt-0.5">Nothing was decided. Reload to try again.</p>
            </Callout>
          ) : waiting.length === 0 ? (
            <Empty title="Nothing is waiting" icon="checkCircle">
              <p>
                Submissions only land here when the verifier flags them — a duplicate, an
                implausible date, a round count that disagrees with the reports already on file.
                An empty queue is the normal state.
              </p>
            </Empty>
          ) : (
            <ul className="space-y-3">
              {waiting.map((submission) => (
                <SubmissionRow key={submission.id} submission={submission} />
              ))}
            </ul>
          )}
        </Section>

        <Section
          label="Corrections"
          icon="scales"
          title="Facts a student says are wrong"
          meta={`${open.length} open`}
          action={
            <button
              type="button"
              onClick={() => setIncludeReviewed((v) => !v)}
              aria-pressed={includeReviewed}
              className="text-sm font-medium text-brand hover:underline"
            >
              {includeReviewed ? "Hide decided" : "Show decided"}
            </button>
          }
        >
          <Callout tone="note" icon="scales" title="Upholding does not remove the fact.">
            <p className="mt-0.5">
              It marks the claim contested, and the page then shows both accounts with their
              counts, the way every disagreement on a company page is shown. Removal is the
              takedown path: a different decision, and not made on this screen.
            </p>
          </Callout>

          <div className="mt-4">
            {reports.isLoading ? (
              <SkeletonRows rows={2} />
            ) : reports.isError ? (
              <Callout tone="warn" title="The reports didn't load.">
                <p className="mt-0.5">Nothing was decided. Reload to try again.</p>
              </Callout>
            ) : open.length === 0 && !includeReviewed ? (
              <Empty title="No open reports" icon="checkCircle">
                <p>
                  Every “something's wrong” a student filed has been decided. Turn on “Show
                  decided” to audit what was.
                </p>
              </Empty>
            ) : (
              <ul className="space-y-3">
                {(includeReviewed ? [...open, ...closed] : open).map((report) => (
                  <ReportRow key={report.id} report={report} />
                ))}
              </ul>
            )}
          </div>
        </Section>

        <p className="provenance">
          {reviewerName() ? (
            <>Decisions here are recorded against <strong className="text-ink">{reviewerName()}</strong>. </>
          ) : (
            <>Decisions here are recorded against your account. Add your name in Settings so a decision shows who made it. </>
          )}
          <Link to="/companies" className="text-brand hover:underline">Back to the companies</Link>
        </p>
      </div>
    </AppShell>
  );
}
