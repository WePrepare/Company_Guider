/**
 * Your preparation, and the talking points (§6.6, §6.10).
 *
 * These belong on one screen because they answer the same question from two
 * sides: what should I fix, and what should I say.
 *
 * **The talking-point card is the one place a model wrote anything a student
 * reads**, and the design says so out loud rather than hiding it. The question
 * is the heading and carries its own provenance — "asked 7 of 8 reports" —
 * because §6.6 makes the prompt a claim, not model output. The suggested angle
 * is visibly ours: indented, marked, and captioned. A point grounded only on
 * the company describing itself renders in the company palette with a "Company
 * says" label and never a check mark (AC-15.7).
 *
 * ── The coverage bars, and the bug that was in them ─────────────────────────
 * This screen used to render per-topic mastery through `CountBar`:
 *
 *     <CountBar label={topic} count={Math.round(score * 100)} max={100} />
 *
 * `CountBar`'s right column is `{count} report(s)`. `per_topic` is a mastery
 * score in [0, 1]. So a mastery of 0.62 rendered as **"arrays ▓▓▓▓▓▓░░░░ 62
 * reports"** — beside a stat saying there were three — and the page captioned
 * itself *"Coverage bars, not a readiness score. A single number like '62%
 * ready' is the most memorable thing on a page and the least defensible"* while
 * displaying exactly that number, mislabelled as evidence, in the module whose
 * identity is "counts, never percentages" and "if you cannot show the evidence,
 * do not show the number."
 *
 * The fix is not a `unit` prop. It is `MasteryBar` from `@ai/core` — the
 * component M04 owns for precisely this, which **cannot** render a bare number
 * because it renders a WORD ("needs work", "solid", "strong"), enforces "not
 * tested is not zero", and distinguishes its states by texture as well as hue
 * so they survive greyscale. Using it here also means the coverage view a
 * student sees in M15 is the same one they will see in M04 and M16, which is
 * the entire argument for core owning it.
 */

import { Link, useParams } from "react-router-dom";

import {
  DependencyAlert,
  MasteryBar,
  STATE_LABEL,
  type MasteryState,
  type MasteryValue,
} from "@ai/core";
import { useCompanyPage, useDriveVariants } from "../api";
import type { CompanyPage, DriveVariant, RenderedTalkingPoint } from "../types";
import { Icon } from "../ui/Icon";
import {
  BtnLink,
  Callout,
  Empty,
  Panel,
  Pill,
  Section,
  Stat,
  StatRail,
} from "../ui/primitives";
import { CompanyShell, CompanyShellFallback } from "./CompanyShell";
import { pageCandidateId } from "./candidate";

/**
 * A mastery probability, banded into the state `MasteryBar` renders.
 *
 * The bands live here rather than in core because they are a DISPLAY decision
 * and core's component takes the state as given. They are also a stopgap that
 * should be written down as one: `/preparation` sends `per_topic` as a bare
 * `Record<string, number>`, so M15 is banding a number whose semantics M04
 * owns. The moment that endpoint sends `MasteryValue` — with the real state,
 * `n_direct` and staleness — this function should be deleted rather than
 * tuned, because a second definition of "weak" in a second repo is exactly how
 * the platform ends up with two answers to the same question.
 *
 * Until then, note what is deliberately NOT done: nothing here can produce
 * `not_tested`. A topic absent from `per_topic` was never measured, and it is
 * absent from the list; inventing `not_tested` from a score of 0 would be the
 * exact regression AC-4.2 guards against.
 */
function bandOf(score: number): MasteryState {
  if (score < 0.4) return "weak";
  if (score < 0.7) return "adequate";
  return "strong";
}

function toMastery(topic: string, score: number): MasteryValue {
  return {
    concept_id: topic,
    name: topic,
    state: bandOf(score),
    mastery_p: score,
    // No `n_direct`: M15 does not see M04's evidence ledger, and core v0.6.0
    // made the field optional precisely so a caller in this position renders
    // no count rather than a fabricated "tested 0×".
  };
}

function TalkingPoint({ point }: { point: RenderedTalkingPoint }) {
  const stated = point.stance === "company_stated";

  /*
    One accent per card, not three.

    This could render a `company-soft` purple surface, a `brand-line` left rule
    and a `contested-soft` "Don't say" box within 120px of vertical space —
    three semantic hues in one card, on a page that is otherwise ink on white.
    The surface stays neutral; the stance is a `Pill`, which is where
    verification and stance colour belongs.
  */
  return (
    <li className="panel p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <p className="min-w-0 flex-1 text-section font-medium text-ink">“{point.prompt}”</p>
        {point.prompt_corroboration > 0 && (
          <span className="provenance shrink-0">
            asked in {point.prompt_corroboration}{" "}
            {point.prompt_corroboration === 1 ? "report" : "reports"}
          </span>
        )}
      </div>

      {stated && (
        <p className="mt-2">
          <Pill tone="company" icon="building">
            Company says — not independently confirmed
          </Pill>
        </p>
      )}

      <div className="mt-3 border-l-2 border-brand-line pl-3.5">
        <p className="text-read text-pretty text-ink">{point.suggested_angle}</p>
        {/* The one generated block on the page, marked as such. This caption
            was 11px at 3.75:1 — the label doing the disclosure was the least
            legible thing in the card it was disclosing. */}
        <p className="provenance mt-1.5 flex items-center gap-1.5">
          <Icon name="sparkles" size={12} />
          our suggested framing · grounded on {point.grounding_claim_ids.length}{" "}
          {point.grounding_claim_ids.length === 1 ? "sourced fact" : "sourced facts"}
        </p>
      </div>

      {point.likely_followups.length > 0 && (
        <ul className="mt-3 space-y-1">
          {point.likely_followups.map((followup, index) => (
            <li key={index} className="flex gap-2 text-sm text-ink-soft">
              <Icon name="cornerDownRight" size={14} className="mt-1 text-ink-faint" />
              <span>{followup}</span>
            </li>
          ))}
        </ul>
      )}

      {point.avoid && (
        <p className="mt-3 flex gap-2 rounded-md border border-contested-line bg-contested-soft px-2.5 py-2 text-sm text-ink">
          <Icon name="alert" size={15} className="mt-0.5 text-contested" />
          <span>
            <strong className="font-medium">Don't say:</strong> {point.avoid}
          </span>
        </p>
      )}
    </li>
  );
}

/**
 * "Practise this format" — one button per drive this company runs.
 *
 * It used to link `/mock?company=`, which M06 never read: the student got a
 * general interview under a callout promising this company's rounds and their
 * weakest topic first. An interview is planned from a requirement set, and M02
 * builds one per drive (`/jds/from-drive`), so each button names a drive and
 * M06 asks M02 for that drive's set. Which drive matters: TCS Digital and TCS
 * Ninja are different interviews, and M15 has known the variants all along.
 */
function PractiseDrives({ companyId, companyName }: { companyId: string; companyName: string }) {
  const variants = useDriveVariants(companyId);
  const drives = variants.data ?? [];

  const href = (drive: DriveVariant) =>
    `/mock?${new URLSearchParams({
      company: companyId,
      drive: drive.id,
      label: `${companyName} · ${drive.name}`,
    })}`;

  if (variants.isLoading) {
    return <p className="text-sm text-ink-faint">Finding this company's drives…</p>;
  }
  if (drives.length === 0) {
    return (
      <div className="space-y-2">
        <p className="text-sm text-ink-soft">
          No drive has been reported for {companyName} yet, so there is no requirement set to
          plan an interview from. Paste the posting instead and practise against that.
        </p>
        <BtnLink to="/jd" variant="secondary" icon="document">
          Paste the posting
        </BtnLink>
      </div>
    );
  }
  return (
    <>
      {drives.map((drive) => (
        <BtnLink key={drive.id} to={href(drive)} iconAfter="arrowRight">
          {drives.length === 1 ? "Practise this format" : `Practise ${drive.name}`}
        </BtnLink>
      ))}
    </>
  );
}

export function PrepPage() {
  const { companyId } = useParams<{ companyId: string }>();
  const { data, isLoading, error, refetch } = useCompanyPage(companyId, pageCandidateId());

  if (isLoading || error || !data) {
    return (
      <CompanyShellFallback isLoading={isLoading} error={error} onRetry={() => refetch()} />
    );
  }

  const page: CompanyPage = data;
  const blockedByM04 = page.degraded.find((d) => d.needs_module === "M04");
  const generationOff = page.degraded.find((d) => d.needs_module === "LLM");
  // Weakest first: the order IS the recommendation, and it is the only
  // personalisation on this screen.
  const topics = Object.entries(page.preparation?.per_topic ?? {}).sort((a, b) => a[1] - b[1]);
  const weakest = page.preparation?.weakest?.[0];

  return (
    <CompanyShell page={page}>
      <header>
        <p className="rule-label">{page.company_name}</p>
        <h1 className="mt-1.5 text-title font-semibold text-ink">Your preparation</h1>
      </header>

      {/* Not when it points here: the drives to choose from are further down this page. */}
      {page.start_here && page.start_here.cta_target !== `/companies/${companyId}/prep` && (
        <Panel tone="brand" className="mt-6 p-5">
          <p className="rule-label flex items-center gap-1.5 text-brand">
            <Icon name="zap" size={13} />
            Start here
          </p>
          <h2 className="mt-1.5 text-section font-semibold text-ink">{page.start_here.headline}</h2>
          <p className="measure mt-1 text-sm text-ink-soft">{page.start_here.detail}</p>
          <BtnLink to={page.start_here.cta_target} className="mt-4" iconAfter="arrowRight">
            {page.start_here.cta_label}
          </BtnLink>
        </Panel>
      )}

      <div className="mt-10 space-y-10">
        <Section
          label="You, against this drive"
          icon="target"
          title="Coverage by topic"
          meta={page.preparation ? `${page.preparation.based_on_reports} reports` : undefined}
        >
          {blockedByM04 ? (
            <DependencyAlert degraded={[blockedByM04]} />
          ) : page.preparation && topics.length > 0 ? (
            <>
              <StatRail>
                <Stat
                  value={weakest ? <span className="capitalize">{weakest}</span> : "—"}
                  label="biggest gap"
                  sub="lowest coverage among topics they ask"
                />
                <Stat
                  value={topics.length}
                  label={topics.length === 1 ? "topic compared" : "topics compared"}
                  sub="from student reports"
                />
                <Stat
                  value={page.preparation.based_on_reports}
                  label="reports behind this"
                  sub="minimum three"
                />
              </StatRail>

              <Panel className="mt-6 divide-y divide-hairline px-4">
                {topics.map(([topic, score]) => {
                  const value = toMastery(topic, score);
                  return (
                    <div
                      key={topic}
                      className="flex flex-wrap items-center gap-x-4 gap-y-1 py-2.5"
                    >
                      <span className="w-32 shrink-0 truncate text-sm text-ink capitalize">
                        {topic}
                      </span>
                      {/* Full-width track on a phone, as §8 asks. */}
                      <MasteryBar value={value} width="w-32 sm:w-40" />
                      <Link
                        to={`/companies/${companyId}/questions`}
                        className="provenance ml-auto text-brand underline decoration-dotted underline-offset-2 hover:no-underline"
                      >
                        see the questions
                      </Link>
                    </div>
                  );
                })}
              </Panel>

              <p className="provenance mt-2.5">
                In words, not a percentage: a handful of reports can tell {STATE_LABEL.weak} from{" "}
                {STATE_LABEL.adequate} from {STATE_LABEL.strong}, and nothing finer.
              </p>
            </>
          ) : (
            <Empty title="Not enough reports for this drive yet" icon="target">
              <p>
                We need at least three before comparing you against its bar. We would rather show
                nothing than a number we cannot stand behind.
              </p>
            </Empty>
          )}
        </Section>

        <Section
          label="AI-written, from sourced facts"
          icon="sparkles"
          title="What you can talk about"
          meta={
            page.talking_points.length > 0
              ? `${page.talking_points.length} ${page.talking_points.length === 1 ? "point" : "points"}`
              : undefined
          }
        >
          <p className="measure mb-4 text-sm text-pretty text-ink-soft">
            The wording is written for you; the facts are your seniors'. Every company fact in a
            point links to its source, and a point whose evidence has gone out of date is dropped
            rather than shown.
          </p>

          {page.talking_points.length > 0 ? (
            <ul className="space-y-3">
              {page.talking_points.map((point) => (
                <TalkingPoint key={point.id} point={point} />
              ))}
            </ul>
          ) : generationOff ? (
            <DependencyAlert degraded={[generationOff]} />
          ) : (
            <Empty title="No talking points yet" icon="sparkles">
              <p>
                We generate these from confirmed facts about the company, and there are not enough
                of them yet. Nothing here is invented to fill the space.
              </p>
            </Empty>
          )}
        </Section>

        <Section title="Practise it" icon="mic">
          <div className="flex flex-wrap gap-2">
            {companyId && <PractiseDrives companyId={companyId} companyName={page.company_name} />}
            <BtnLink
              to={`/companies/${companyId}/questions`}
              variant="secondary"
              icon="listChecks"
            >
              See what they ask
            </BtnLink>
          </div>
          <div className="mt-4">
            <Callout tone="note" icon="target">
              <p>
                A mock started here is planned from what the drive asks for — the same
                requirements its job-description page lists.
                {weakest && (
                  <>
                    {" "}
                    Among the topics they ask, your lowest coverage is{" "}
                    <strong className="font-medium text-ink capitalize">{weakest}</strong>.
                  </>
                )}
              </p>
            </Callout>
          </div>
        </Section>
      </div>
    </CompanyShell>
  );
}
