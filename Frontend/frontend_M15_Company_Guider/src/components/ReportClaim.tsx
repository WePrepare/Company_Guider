/**
 * "Something wrong?" — FR-15.14, the correction path.
 *
 * Two decisions worth stating, because both look like they could have gone
 * the other way.
 *
 * **It sits on the section, not on every claim row.** `ClaimRow` comes from
 * `@ai/core` and is a platform contract: what a sourced fact looks like is a
 * promise five modules make identically. A report control is M15's workflow,
 * not a provenance contract, so bolting an action slot onto the shared
 * component would export one module's feature into eighteen others. Section
 * level also matches how the thought actually arrives — a student reads a
 * block, thinks "that's not right", and then works out which line.
 *
 * **The confirmation says what will NOT happen.** Filing a report does not
 * change the page, and a dialog that closes silently would leave the student
 * assuming it did. One account against the eight a claim rests on is evidence
 * about that student's round, not about the company — so we say a person will
 * look, and we say the fastest fix is their own submission (§17.9: the
 * correction for a wrong fact is more evidence, not fewer facts).
 */

import { useState } from "react";

import type { RenderedClaim } from "@ai/core";
import { useReportClaim } from "../api";
import { REPORT_REASON_LABEL, type ReportReason } from "../types";
import { Btn } from "../ui/primitives";
import { localCandidateId } from "./candidate";

const REASONS = Object.keys(REPORT_REASON_LABEL) as ReportReason[];

export function ReportClaimButton({
  claims,
  sectionTitle,
}: {
  claims: RenderedClaim[];
  sectionTitle: string;
}) {
  const [open, setOpen] = useState(false);
  if (claims.length === 0) return null;

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="provenance underline decoration-dotted underline-offset-2 hover:text-ink"
      >
        Something wrong?
      </button>
      {open && (
        <ReportDialog
          claims={claims}
          sectionTitle={sectionTitle}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  );
}

function ReportDialog({
  claims,
  sectionTitle,
  onClose,
}: {
  claims: RenderedClaim[];
  sectionTitle: string;
  onClose: () => void;
}) {
  const [claimId, setClaimId] = useState(claims[0]?.claim_id ?? "");
  const [reason, setReason] = useState<ReportReason>("outdated");
  const [note, setNote] = useState("");
  const report = useReportClaim();

  const filed = report.isSuccess;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="report-heading"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="w-full max-w-lg rounded-xl border border-line bg-surface p-5 shadow-lg">
        <p className="rule-label">{sectionTitle}</p>
        <h2 id="report-heading" className="mt-1 text-section font-semibold text-ink">
          {filed ? "Thanks — a person will look at this" : "Tell us what's wrong"}
        </h2>

        {filed ? (
          <>
            <p className="mt-3 text-sm text-ink-soft">
              This does not change the page yet, and that is deliberate. One report against a
              fact several students have confirmed is evidence about one drive, not about the
              company — so it goes to a reviewer rather than straight onto the page.
            </p>
            <p className="mt-3 text-sm text-ink-soft">
              The fastest way to correct it is your own submission: a second account is what
              moves a claim, and it takes about three minutes.
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <Btn variant="ghost" onClick={onClose}>
                Close
              </Btn>
            </div>
          </>
        ) : (
          <>
            <p className="mt-2 text-sm text-ink-soft">
              We will not remove the fact on one report. It queues a review, and your account
              is recorded beside the ones already there.
            </p>

            <label className="mt-4 block text-sm font-medium text-ink" htmlFor="report-claim">
              Which one?
            </label>
            <select
              id="report-claim"
              value={claimId}
              onChange={(event) => setClaimId(event.target.value)}
              className="mt-1 w-full rounded-md border border-line-strong bg-surface px-3 py-2 text-sm text-ink"
            >
              {claims.map((claim) => (
                <option key={claim.claim_id} value={claim.claim_id}>
                  {claim.text.length > 90 ? `${claim.text.slice(0, 90)}…` : claim.text}
                </option>
              ))}
            </select>

            <fieldset className="mt-4">
              <legend className="text-sm font-medium text-ink">What's wrong with it?</legend>
              <div className="mt-1.5 space-y-1.5">
                {REASONS.map((value) => (
                  <label key={value} className="flex items-center gap-2 text-sm text-ink-soft">
                    <input
                      type="radio"
                      name="report-reason"
                      value={value}
                      checked={reason === value}
                      onChange={() => setReason(value)}
                    />
                    {REPORT_REASON_LABEL[value]}
                  </label>
                ))}
              </div>
            </fieldset>

            <label className="mt-4 block text-sm font-medium text-ink" htmlFor="report-note">
              Anything else? <span className="font-normal text-ink-faint">(optional)</span>
            </label>
            <textarea
              id="report-note"
              value={note}
              onChange={(event) => setNote(event.target.value)}
              rows={3}
              className="mt-1 w-full rounded-md border border-line-strong bg-surface px-3 py-2 text-sm text-ink"
              placeholder="In my drive there were three rounds, not four."
            />

            {report.isError && (
              <p className="mt-3 text-sm text-contested">
                That didn't send. Nothing was recorded — try again.
              </p>
            )}

            <div className="mt-5 flex justify-end gap-2">
              <Btn variant="ghost" onClick={onClose}>
                Cancel
              </Btn>
              <Btn
                disabled={!claimId || report.isPending}
                onClick={() =>
                  report.mutate({
                    claimId,
                    reason,
                    note,
                    candidateId: localCandidateId(),
                  })
                }
              >
                {report.isPending ? "Sending…" : "Send to a reviewer"}
              </Btn>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
