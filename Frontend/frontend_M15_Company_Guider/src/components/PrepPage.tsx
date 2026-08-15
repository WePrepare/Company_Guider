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
 */

import { Link, useParams } from "react-router-dom";

import { DependencyAlert } from "@ai/core";
import { useCompanyPage } from "../api";
import type { CompanyPage, RenderedTalkingPoint } from "../types";
import { BtnLink, CountBar, Empty, Panel, Section, Stat, StatRail } from "../ui/primitives";
import { CompanyShell, CompanyShellFallback } from "./CompanyShell";
import { localCandidateId } from "./candidate";

function TalkingPoint({ point }: { point: RenderedTalkingPoint }) {
  const stated = point.stance === "company_stated";

  return (
    <li
      className={`rounded-panel border p-4 ${
        stated ? "border-company-line bg-company-soft" : "border-line bg-surface"
      }`}
    >
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <p className="min-w-0 flex-1 text-section font-medium text-ink">“{point.prompt}”</p>
        {point.prompt_corroboration > 0 && (
          <span className="provenance shrink-0">
            asked in {point.prompt_corroboration} reports
          </span>
        )}
      </div>

      {stated && (
        <p className="mt-1.5 inline-flex items-center gap-1.5 rounded border border-company-line px-1.5 py-0.5 text-[11px] font-medium text-company">
          Company says — not independently confirmed
        </p>
      )}

      <div className="mt-3 border-l-2 border-brand-line pl-3.5">
        <p className="text-sm text-ink">{point.suggested_angle}</p>
        <p className="provenance mt-1">
          our suggested framing · grounded on {point.grounding_claim_ids.length}{" "}
          {point.grounding_claim_ids.length === 1 ? "sourced fact" : "sourced facts"}
        </p>
      </div>

      {point.likely_followups.length > 0 && (
        <ul className="mt-3 space-y-1">
          {point.likely_followups.map((followup, index) => (
            <li key={index} className="flex gap-2 text-sm text-ink-soft">
              <span aria-hidden className="text-ink-faint">
                ↳
              </span>
              <span>{followup}</span>
            </li>
          ))}
        </ul>
      )}

      {point.avoid && (
        <p className="mt-3 rounded border border-contested-line bg-contested-soft px-2.5 py-1.5 text-sm text-ink">
          <strong className="font-medium">Don't say:</strong> {point.avoid}
        </p>
      )}
    </li>
  );
}

export function PrepPage() {
  const { companyId } = useParams<{ companyId: string }>();
  const { data, isLoading, error, refetch } = useCompanyPage(companyId, localCandidateId());

  if (isLoading || error || !data) {
    return <CompanyShellFallback isLoading={isLoading} onRetry={() => refetch()} />;
  }

  const page: CompanyPage = data;
  const blockedByM04 = page.degraded.find((d) => d.needs_module === "M04");
  const generationOff = page.degraded.find((d) => d.needs_module === "LLM");
  const topics = Object.entries(page.preparation?.per_topic ?? {}).sort((a, b) => a[1] - b[1]);

  return (
    <CompanyShell page={page}>
      <header>
        <p className="rule-label">{page.company_name}</p>
        <h1 className="mt-1.5 text-title font-semibold text-ink">Your preparation</h1>
      </header>

      {page.start_here && (
        <Panel tone="brand" className="mt-6 p-5">
          <p className="rule-label text-brand">Start here</p>
          <h2 className="mt-1.5 text-section font-semibold text-ink">{page.start_here.headline}</h2>
          <p className="mt-1 max-w-2xl text-sm text-ink-soft">{page.start_here.detail}</p>
          <BtnLink to={page.start_here.cta_target} className="mt-4">
            {page.start_here.cta_label} →
          </BtnLink>
        </Panel>
      )}

      <div className="mt-10 space-y-10">
        <Section
          label="You, against this drive"
          title="Coverage by topic"
          meta={page.preparation ? `${page.preparation.based_on_reports} reports` : undefined}
        >
          {blockedByM04 ? (
            <DependencyAlert degraded={[blockedByM04]} />
          ) : page.preparation && topics.length > 0 ? (
            <>
              <StatRail>
                <Stat
                  value={page.preparation.weakest[0] ?? "—"}
                  label="biggest gap"
                  sub="lowest mastery among topics they ask"
                  tone="reported"
                />
                <Stat value={topics.length} label="topics compared" sub="from the corpus" />
                <Stat
                  value={page.preparation.based_on_reports}
                  label="reports behind this"
                  sub="minimum three"
                  tone="muted"
                />
              </StatRail>
              <Panel className="mt-6 px-4 py-3">
                <ul>
                  {topics.map(([topic, score]) => (
                    <CountBar
                      key={topic}
                      label={topic}
                      count={Math.round(score * 100)}
                      max={100}
                    />
                  ))}
                </ul>
              </Panel>
              <p className="provenance mt-2">
                Coverage bars, not a readiness score. A single number like “62% ready” is the most
                memorable thing on a page and the least defensible.
              </p>
            </>
          ) : (
            <Empty title="Not enough reports for this drive yet">
              <p>
                We need at least three before comparing you against its bar. We would rather show
                nothing than a number we cannot stand behind.
              </p>
            </Empty>
          )}
        </Section>

        <Section
          label="The one generated block"
          title="What you can talk about"
          meta={page.talking_points.length > 0 ? `${page.talking_points.length} points` : undefined}
        >
          <p className="mb-4 max-w-2xl text-sm text-ink-soft">
            The wording below is ours; the knowledge is your seniors'. Every company-specific fact
            in a suggestion traces to a sourced claim, and a point whose evidence has gone stale is
            removed rather than shown with a warning — an out-of-date “I'm excited about your
            recent work on X” is worse than saying nothing.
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
            <Empty title="No talking points yet">
              <p>
                We generate these from confirmed facts about the company, and there are not enough
                of them yet. Nothing here is invented to fill the space.
              </p>
            </Empty>
          )}
        </Section>

        <Section title="Practise it">
          <div className="flex flex-wrap gap-2">
            <BtnLink to={`/mock?company=${companyId}`}>Practise this format →</BtnLink>
            <Link
              to={`/companies/${companyId}/questions`}
              className="inline-flex items-center rounded-md border border-line-strong px-3.5 py-1.5 text-sm font-medium text-ink transition-colors hover:bg-surface-sunken"
            >
              See what they ask
            </Link>
          </div>
        </Section>
      </div>
    </CompanyShell>
  );
}
