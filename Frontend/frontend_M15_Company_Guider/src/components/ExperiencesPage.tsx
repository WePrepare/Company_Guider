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
 *
 * ── Three things this screen got backwards ──────────────────────────────────
 * **The most valuable content was the smallest.** The blockquote — the thing
 * the docblock above calls the value that claim extraction destroys — was set
 * at `text-sm`, two steps below the surrounding UI chrome. It is now
 * `text-read` (16px/1.65) on a 68-character measure, which is what "this is
 * the part you came to read" looks like.
 *
 * **Nothing truncated.** §8: *"Experience cards truncate to three lines with
 * 'read more'."* A 600-word narrative rendered in full, so three verbose
 * reports made the page a wall and unnavigable on a phone. Now clamped, with
 * the expansion state per card.
 *
 * **"Helpful" was not a toggle.** No `aria-pressed`, no indication you had
 * already pressed it, nothing stopping a double click, and §8 asks for "a real
 * toggle button with an accessible name and pressed state" in so many words.
 *
 * ── And one colour decision ────────────────────────────────────────────────
 * Outcomes no longer render in the verification palette. "Selected" in
 * `confirmed` green and "rejected in round 2" in `reported` amber reuses the
 * TRUST palette to mean success and failure, which is the collision core's own
 * mastery comment warns about — and it also quietly grades people. An outcome
 * is a fact about one student's drive; it gets neutral ink and an icon.
 */

import { useState } from "react";
import { useParams } from "react-router-dom";

import { relativeDays } from "@ai/core";
import { useCompanyPage, useMarkHelpful } from "../api";
import { OUTCOME_LABEL, type CompanyPage, type RenderedExperience } from "../types";
import { Icon, type IconName } from "../ui/Icon";
import { BtnLink, Empty, Panel, Pill, Section, Toggle } from "../ui/primitives";
import { CompanyShell, CompanyShellFallback } from "./CompanyShell";
import { localCandidateId, pageCandidateId } from "./candidate";

/**
 * An icon per outcome, so the state does not depend on reading a colour — or,
 * now, on there being one.
 */
function outcomeIcon(outcome: RenderedExperience["outcome"]): IconName {
  if (outcome === "selected") return "checkCircle";
  if (outcome === "result_pending") return "clock";
  if (outcome === "withdrew") return "minus";
  return "close";
}

/** Roughly three lines at the reading measure, in characters. */
const CLAMP_AT = 260;

function ExperienceCard({
  experience,
  busy,
  helped,
  onHelpful,
}: {
  experience: RenderedExperience;
  busy: boolean;
  helped: boolean;
  onHelpful: () => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const narrative = experience.narrative ?? "";
  const long = narrative.length > CLAMP_AT;

  return (
    <li className="panel p-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <Pill tone="strong" icon={outcomeIcon(experience.outcome)}>
          {OUTCOME_LABEL[experience.outcome]}
        </Pill>
        {experience.round_summary.length > 0 && (
          <span className="provenance">{experience.round_summary.join(" → ")}</span>
        )}
        <span className="provenance ml-auto">
          {experience.candidate_id ? "named" : "anonymous"} ·{" "}
          {/* The drive's age, not the report's: "2 days ago" over a drive from two years back misled. */}
          {experience.drive_date
            ? `drive ${relativeDays(experience.drive_date)}`
            : relativeDays(experience.submitted_at)}
        </span>
      </div>

      {narrative && (
        <>
          <blockquote
            className={`measure mt-3 border-l-2 border-line pl-4 text-read text-pretty text-ink ${
              !expanded && long ? "line-clamp-3" : ""
            }`}
          >
            {narrative}
          </blockquote>
          {long && (
            /*
              A real button, not a "…more" span. It changes what is on screen,
              so it has to be reachable by keyboard and has to say which way it
              is going — `aria-expanded` does that; the visible label reads the
              same way.
            */
            <button
              type="button"
              onClick={() => setExpanded((open) => !open)}
              aria-expanded={expanded}
              className="mt-1.5 inline-flex items-center gap-1 text-xs font-medium text-brand hover:underline"
            >
              {expanded ? "Show less" : "Read the whole thing"}
              <Icon name={expanded ? "chevronUp" : "chevronDown"} size={13} />
            </button>
          )}
        </>
      )}

      {/*
        Neutral, not `confirmed` green.

        A tip is the single most human thing on this page and it deserves to be
        set apart — but green in this design system means "two or more
        independent sources agree", and one student's advice is the opposite of
        that. It is emphasis, so it gets a surface and an icon rather than a hue.
      */}
      {experience.tip && (
        <p className="mt-3 flex gap-2 rounded-md border border-line bg-surface-sunken px-3 py-2 text-sm text-ink">
          <Icon name="zap" size={15} className="mt-0.5 text-ink-faint" />
          <span>
            <strong className="font-medium">Their tip:</strong> {experience.tip}
          </span>
        </p>
      )}

      <div className="mt-3.5 flex flex-wrap items-center gap-x-3 gap-y-2">
        <Toggle
          pressed={helped}
          icon="thumbsUp"
          disabled={busy || helped}
          onClick={onHelpful}
          // The name says what the press MEANS, not what the button says.
          // "Helpful" on its own tells a screen-reader user nothing about which
          // of five reports they are about to mark.
          aria-label={
            helped
              ? "You marked this report helpful"
              : `Mark this ${OUTCOME_LABEL[experience.outcome]} report helpful`
          }
        >
          {helped ? "Marked helpful" : "Helpful"}
        </Toggle>
        <span className="provenance" data-numeric>
          {experience.helpful_count} {experience.helpful_count === 1 ? "person" : "people"} found
          this helpful
        </span>
      </div>
    </li>
  );
}

export function ExperiencesPage() {
  const { companyId } = useParams<{ companyId: string }>();
  const candidateId = localCandidateId();
  const { data, isLoading, error, refetch } = useCompanyPage(companyId, pageCandidateId());
  const helpful = useMarkHelpful(companyId ?? "");
  /*
    Which cards this browser has already voted on, this session.

    The vote is one-per-candidate on the server, but the response does not say
    which submissions this candidate has voted for, so a page reload forgets.
    Session-local is honest about that: it stops the double click and the "did
    that register?" second press, and it does not claim to be a durable record
    of anything.
  */
  const [helped, setHelped] = useState<Set<string>>(new Set());

  if (isLoading || error || !data) {
    return (
      <CompanyShellFallback isLoading={isLoading} error={error} onRetry={() => refetch()} />
    );
  }

  const page: CompanyPage = data;
  const submitTo = `/companies/${companyId}/submit`;

  return (
    <CompanyShell page={page}>
      <header>
        <p className="rule-label">{page.company_name}</p>
        <h1 className="mt-1.5 text-title font-semibold text-ink">Student experiences</h1>
        <p className="measure mt-3 text-read text-pretty text-ink-soft">
          Written by people who sat this drive, shown exactly as they wrote it. We do not
          summarise these or turn them into facts — the whole point is that a person is telling
          you what surprised them.
        </p>
      </header>

      <div className="mt-10 space-y-10">
        <Section
          title="Reports"
          icon="quote"
          meta={`${page.experiences.length} in total`}
          action={
            page.experiences.length > 0 ? (
              <BtnLink to={submitTo} variant="secondary" size="sm" icon="plus">
                Add yours
              </BtnLink>
            ) : undefined
          }
        >
          {page.experiences.length > 0 ? (
            <ul className="space-y-3">
              {page.experiences.map((experience) => (
                <ExperienceCard
                  key={experience.submission_id}
                  experience={experience}
                  busy={helpful.isPending}
                  helped={helped.has(experience.submission_id)}
                  onHelpful={() => {
                    setHelped((current) => new Set(current).add(experience.submission_id));
                    helpful.mutate({
                      submissionId: experience.submission_id,
                      candidateId,
                    });
                  }}
                />
              ))}
            </ul>
          ) : (
            <Empty
              title="Nobody has written one yet"
              icon="quote"
              action={
                <BtnLink to={submitTo} icon="send">
                  I gave this drive
                </BtnLink>
              }
            >
              <p>
                If you sat this drive, three minutes of your time is the entire reason the next
                batch has anything to read.
              </p>
            </Empty>
          )}
        </Section>

        {page.ratings.length > 0 && (
          <Section label="Aggregated" icon="chart" title="How it felt">
            <Panel className="divide-y divide-hairline">
              {page.ratings.map((rating) => (
                <div key={rating.aspect} className="flex items-center gap-4 px-4 py-2.5">
                  <span className="flex-1 text-sm text-ink capitalize">
                    {rating.aspect.replace(/_/g, " ")}
                  </span>
                  <span className="text-sm font-medium text-ink" data-numeric>
                    {rating.mean.toFixed(1)} / 5
                  </span>
                  <span className="provenance w-24 text-right" data-numeric>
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
        )}
      </div>
    </CompanyShell>
  );
}
