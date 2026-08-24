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
 *
 * ── What the rebuild changed ────────────────────────────────────────────────
 * The dialog was a hand-rolled `fixed inset-0` with `role="dialog"` and
 * `aria-modal="true"` on a plain div: no focus trap, so Tab walked out of it and
 * down the page behind; no focus restoration, so closing it dropped a keyboard
 * user at the top of the document; and no Escape handler at all. It now uses the
 * shared `Modal`, which owns all three. The success message also gained
 * `role="status"` — the dialog swaps its own content in place, and without a
 * live region a screen-reader user pressed "Send" and heard nothing back.
 */

import { useId, useState } from "react";

import type { RenderedClaim } from "@ai/core";
import { useReportClaim } from "../api";
import { REPORT_REASON_LABEL, type ReportReason } from "../types";
import { Field, SelectInput, TextArea } from "../ui/fields";
import { Icon } from "../ui/Icon";
import { Modal } from "../ui/Overlay";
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
        className="provenance inline-flex items-center gap-1 underline decoration-dotted underline-offset-2 hover:text-ink hover:no-underline"
      >
        <Icon name="alert" size={12} />
        Something wrong?
      </button>
      <ReportDialog
        open={open}
        claims={claims}
        sectionTitle={sectionTitle}
        onClose={() => setOpen(false)}
      />
    </>
  );
}

function ReportDialog({
  open,
  claims,
  sectionTitle,
  onClose,
}: {
  open: boolean;
  claims: RenderedClaim[];
  sectionTitle: string;
  onClose: () => void;
}) {
  const headingId = useId();
  const [claimId, setClaimId] = useState(claims[0]?.claim_id ?? "");
  const [reason, setReason] = useState<ReportReason>("outdated");
  const [note, setNote] = useState("");
  const report = useReportClaim();

  const filed = report.isSuccess;

  return (
    <Modal open={open} onClose={onClose} labelledBy={headingId} className="max-w-lg p-5">
      <p className="rule-label">{sectionTitle}</p>
      <h2 id={headingId} className="mt-1 text-section font-semibold text-ink">
        {filed ? "Thanks — a person will look at this" : "Tell us what's wrong"}
      </h2>

      {filed ? (
        <div role="status">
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
            <Btn variant="secondary" onClick={onClose}>
              Close
            </Btn>
          </div>
        </div>
      ) : (
        <>
          <p className="mt-2 text-sm text-ink-soft">
            We will not remove the fact on one report. It queues a review, and your account
            is recorded beside the ones already there.
          </p>

          <div className="mt-4 space-y-4">
            <Field label="Which one?">
              {({ id }) => (
                <SelectInput
                  id={id}
                  value={claimId}
                  onChange={(event) => setClaimId(event.target.value)}
                >
                  {claims.map((claim) => (
                    <option key={claim.claim_id} value={claim.claim_id}>
                      {claim.text.length > 90 ? `${claim.text.slice(0, 90)}…` : claim.text}
                    </option>
                  ))}
                </SelectInput>
              )}
            </Field>

            <fieldset>
              <legend className="text-sm font-medium text-ink">What's wrong with it?</legend>
              <div className="mt-2 space-y-1">
                {REASONS.map((value) => (
                  <label
                    key={value}
                    className="tap-target flex min-h-8 items-center gap-2.5 text-sm text-ink-soft"
                  >
                    <input
                      type="radio"
                      name="report-reason"
                      value={value}
                      checked={reason === value}
                      onChange={() => setReason(value)}
                      className="h-4 w-4 accent-brand"
                    />
                    {REPORT_REASON_LABEL[value]}
                  </label>
                ))}
              </div>
            </fieldset>

            <Field label="Anything else?" optional>
              {({ id }) => (
                <TextArea
                  id={id}
                  value={note}
                  onChange={(event) => setNote(event.target.value)}
                  rows={3}
                  placeholder="In my drive there were three rounds, not four."
                />
              )}
            </Field>
          </div>

          {report.isError && (
            <p role="alert" className="mt-3 flex items-center gap-1.5 text-sm text-contested">
              <Icon name="alert" size={14} />
              That didn't send. Nothing was recorded — try again.
            </p>
          )}

          <div className="mt-5 flex justify-end gap-2">
            <Btn variant="ghost" onClick={onClose}>
              Cancel
            </Btn>
            <Btn
              icon="send"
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
    </Modal>
  );
}
