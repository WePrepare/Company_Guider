/**
 * The corpus, verbatim (§6.7).
 *
 * The narrative and the tip are rendered exactly as written and are never
 * ground into claims. That free text is the Quora/Glassdoor value that pure
 * claim extraction destroys, and it is why this screen is a reading list
 * rather than a table.
 *
 * Helpfulness orders these cards and nothing else — it must never feed the
 * promotion rule, because a narrative can be helpful precisely BECAUSE it is
 * an outlier warning that the process changed (§16.7).
 */

import { useParams } from "react-router-dom";

import { relativeDays } from "@ai/core";
import { useCompanyPage, useMarkHelpful } from "../api";
import { OUTCOME_LABEL, type CompanyPage, type RenderedExperience } from "../types";
import { Btn, Empty, Panel, Section } from "../ui/primitives";
import { CompanyShell, CompanyShellFallback } from "./CompanyShell";
import { localCandidateId } from "./candidate";

function outcomeTone(outcome: RenderedExperience["outcome"]) {
  if (outcome === "selected") return "border-confirmed-line bg-confirmed-soft text-confirmed";
  if (outcome === "result_pending" || outcome === "withdrew")
    return "border-line bg-surface-sunken text-ink-soft";
  return "border-reported-line bg-reported-soft text-reported";
}

function ExperienceCard({
  experience,
  busy,
  onHelpful,
}: {
  experience: RenderedExperience;
  busy: boolean;
  onHelpful: () => void;
}) {
  return (
    <li className="panel p-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <span
          className={`rounded border px-1.5 py-0.5 text-[11px] font-medium ${outcomeTone(
            experience.outcome,
          )}`}
        >
          {OUTCOME_LABEL[experience.outcome]}
        </span>
        {experience.round_summary.length > 0 && (
          <span className="provenance">{experience.round_summary.join(" → ")}</span>
        )}
        <span className="provenance ml-auto">
          {experience.candidate_id ? "named" : "anonymous"} ·{" "}
          {relativeDays(experience.submitted_at)}
        </span>
      </div>

      {experience.narrative && (
        <blockquote className="mt-3 border-l-2 border-line pl-3.5 text-sm text-pretty text-ink">
          {experience.narrative}
        </blockquote>
      )}

      {experience.tip && (
        <p className="mt-3 rounded border border-confirmed-line bg-confirmed-soft px-2.5 py-1.5 text-sm text-ink">
          <strong className="font-medium">Their tip:</strong> {experience.tip}
        </p>
      )}

      <div className="mt-3.5 flex items-center gap-3">
        <Btn variant="secondary" size="sm" disabled={busy} onClick={onHelpful}>
          Helpful
        </Btn>
        <span className="provenance" data-numeric>
          {experience.helpful_count}{" "}
          {experience.helpful_count === 1 ? "person" : "people"} found this helpful
        </span>
      </div>
    </li>
  );
}

export function ExperiencesPage() {
  const { companyId } = useParams<{ companyId: string }>();
  const candidateId = localCandidateId();
  const { data, isLoading, error, refetch } = useCompanyPage(companyId, candidateId);
  const helpful = useMarkHelpful(companyId ?? "");

  if (isLoading || error || !data) {
    return <CompanyShellFallback isLoading={isLoading} onRetry={() => refetch()} />;
  }

  const page: CompanyPage = data;

  return (
    <CompanyShell page={page}>
      <header>
        <p className="rule-label">{page.company_name}</p>
        <h1 className="mt-1.5 text-title font-semibold text-ink">Student experiences</h1>
        <p className="mt-2 max-w-2xl text-sm text-pretty text-ink-soft">
          Written by people who sat this drive, shown exactly as they wrote it. We do not
          summarise these or turn them into facts — the whole point is that a person is telling
          you what surprised them.
        </p>
      </header>

      <div className="mt-10">
        <Section title="Reports" meta={`${page.experiences.length} in total`}>
          {page.experiences.length > 0 ? (
            <ul className="space-y-3">
              {page.experiences.map((experience) => (
                <ExperienceCard
                  key={experience.submission_id}
                  experience={experience}
                  busy={helpful.isPending}
                  onHelpful={() =>
                    helpful.mutate({ submissionId: experience.submission_id, candidateId })
                  }
                />
              ))}
            </ul>
          ) : (
            <Empty title="Nobody has written one yet">
              <p>
                If you sat this drive, three minutes of your time is the entire reason the next
                batch has anything to read.
              </p>
            </Empty>
          )}
        </Section>

        {page.ratings.length > 0 && (
          <div className="mt-10">
            <Section label="Aggregated" title="How it felt">
              <Panel className="divide-y divide-line">
                {page.ratings.map((rating) => (
                  <div key={rating.aspect} className="flex items-center gap-4 px-4 py-2.5">
                    <span className="flex-1 text-sm capitalize text-ink">
                      {rating.aspect.replace(/_/g, " ")}
                    </span>
                    <span className="text-sm font-medium text-ink" data-numeric>
                      {rating.mean.toFixed(1)} / 5
                    </span>
                    <span className="provenance w-20 text-right" data-numeric>
                      {rating.count} {rating.count === 1 ? "rating" : "ratings"}
                    </span>
                  </div>
                ))}
              </Panel>
              <p className="provenance mt-2">
                A plain average of the Likert rows on each submission. No sentiment was extracted
                from anybody's writing.
              </p>
            </Section>
          </div>
        )}
      </div>
    </CompanyShell>
  );
}
