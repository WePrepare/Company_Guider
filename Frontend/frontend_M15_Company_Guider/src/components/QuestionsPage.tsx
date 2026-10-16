/**
 * What they ask (§6.5, §6.9).
 *
 * Topic frequencies as COUNTS, never percentages: at n = 11 a percentage
 * fabricates precision we do not have, and students read `70%` as a property
 * of the company rather than of our sample.
 *
 * The questions themselves render verbatim with their own provenance, and
 * single-source ones stay in the community tray — a rumour must never look
 * like an established fact (AC-15.4).
 *
 * **Order comes from the backend, weighted by this student's own gaps** (§6.9).
 * What arrives is an ordering, a `matches_gap` flag and a reason in words —
 * never the score behind it, because a `0.72` beside a question is confidence,
 * trust weights and corroboration arithmetic all at once (§6.4). Gap-matched
 * questions lead their section under their own heading rather than being
 * silently floated: a student who cannot see *why* the order changed learns
 * nothing from it.
 */

import { useParams } from "react-router-dom";

import { ClaimRow, CommunityTray, ContestedFact, relativeDays } from "@ai/core";
import { useCompanyPage } from "../api";
import type { CompanyPage, RankedQuestion, RenderedClaim } from "../types";
import { Icon } from "../ui/Icon";
import { CountBar, Empty, Panel, Section } from "../ui/primitives";
import { CompanyShell, CompanyShellFallback } from "./CompanyShell";
import { pageCandidateId } from "./candidate";

function topicCounts(claims: RenderedClaim[]): [string, number][] {
  const counts = new Map<string, number>();
  for (const claim of claims) {
    const topic = claim.structured?.topic;
    if (typeof topic === "string") {
      counts.set(topic, (counts.get(topic) ?? 0) + (claim.corroboration_count || 1));
    }
  }
  return [...counts.entries()].sort((a, b) => b[1] - a[1]);
}

/** Claim id → its place in the ranking, so a block renders in §6.9's order. */
function rankIndex(ranked: RankedQuestion[]): Map<string, number> {
  return new Map(ranked.map((q, index) => [q.claim_id, index]));
}

function byRank(claims: RenderedClaim[], rank: Map<string, number>): RenderedClaim[] {
  return [...claims].sort(
    (a, b) =>
      (rank.get(a.claim_id) ?? Number.MAX_SAFE_INTEGER) -
      (rank.get(b.claim_id) ?? Number.MAX_SAFE_INTEGER),
  );
}

function QuestionList({
  claims,
  ranked,
}: {
  claims: RenderedClaim[];
  ranked: RankedQuestion[];
}) {
  const rank = rankIndex(ranked);
  const gaps = new Map(ranked.filter((q) => q.matches_gap).map((q) => [q.claim_id, q]));

  const ordered = byRank(claims, rank);
  const solid = ordered.filter((c) => c.verification_state === "confirmed");
  const single = ordered.filter((c) => c.verification_state === "reported");
  const contested = ordered.filter((c) => c.verification_state === "contested");

  // Gap-matched questions lead, but only within their own verification group:
  // personalisation reorders what a student sees first, it never promotes a
  // one-source rumour out of the community tray (AC-15.4).
  const yours = solid.filter((c) => gaps.has(c.claim_id));
  const rest = solid.filter((c) => !gaps.has(c.claim_id));

  return (
    <>
      {yours.length > 0 && (
        <div className="mb-5 rounded-panel border border-brand-line bg-brand-soft p-3.5">
          {/* h3, not h4. The page runs h1 → h2 (Section) → this, and jumping to
              h4 left a hole in the outline that a screen-reader user navigating
              by heading falls straight through. */}
          <h3 className="flex items-center gap-1.5 text-xs font-semibold tracking-wide text-brand uppercase">
            <Icon name="target" size={13} />
            Start with these — your weakest topics
          </h3>
          {/*
            This sentence is the ENTIRE explanation of why the order on this
            page changed, which the module's own docblock calls essential — a
            student who cannot see why the order changed learns nothing from it.
            It was 11px `.provenance` at 3.95:1 on `brand-soft`: the hardest
            text on the page to read. `.provenance` is now 12px at 5:1, and the
            explanation is set as body copy rather than as a footnote.
          */}
          <p className="mt-1.5 text-sm text-ink-soft">
            {gaps.get(yours[0].claim_id)?.reason}. Ranked against your skill graph, not against
            other students.
          </p>
          <ul className="mt-2 divide-y divide-hairline">
            {yours.map((claim) => (
              <ClaimRow key={claim.claim_id} claim={claim} />
            ))}
          </ul>
        </div>
      )}

      {rest.length > 0 ? (
        <ul className="divide-y divide-hairline">
          {rest.map((claim) => (
            <ClaimRow key={claim.claim_id} claim={claim} />
          ))}
        </ul>
      ) : (
        yours.length === 0 && (
          <p className="text-sm text-ink-faint">
            Nothing reported by two independent students yet.
          </p>
        )
      )}
      <ContestedFact claims={contested} />
      <CommunityTray claims={single} />
    </>
  );
}

export function QuestionsPage() {
  const { companyId } = useParams<{ companyId: string }>();
  const { data, isLoading, error, refetch } = useCompanyPage(companyId, pageCandidateId());

  if (isLoading || error || !data) {
    return (
      <CompanyShellFallback isLoading={isLoading} error={error} onRetry={() => refetch()} />
    );
  }

  const page: CompanyPage = data;
  const technical = page.fact_blocks.technical?.claims ?? [];
  const tech = page.fact_blocks.questions_tech?.claims ?? [];
  const hr = page.fact_blocks.questions_hr?.claims ?? [];
  const topics = topicCounts(technical);
  const max = topics[0]?.[1] ?? 0;
  const ranked = page.ranked_questions ?? [];
  const gapCount = ranked.filter((q) => q.matches_gap).length;

  return (
    <CompanyShell page={page}>
      <header>
        <p className="rule-label">{page.company_name}</p>
        <h1 className="mt-1.5 text-title font-semibold text-ink">What they ask</h1>
        <p className="mt-2 max-w-2xl text-sm text-pretty text-ink-soft">
          Every question here was reported by a student who sat this drive. Nothing on this page
          came from a question bank — practice items live in M5 and are never evidence that this
          company asked them.
        </p>
        {gapCount > 0 && (
          <p className="provenance mt-2">
            Ordered for you: {gapCount} {gapCount === 1 ? "question sits" : "questions sit"} on a
            topic you are weakest on.
          </p>
        )}
      </header>

      <div className="mt-10 space-y-10">
        {topics.length > 0 && (
          <Section
            label="From student reports"
            icon="chart"
            title="Topics, by how often they came up"
            meta={`${page.report_count} ${page.report_count === 1 ? "report" : "reports"}`}
          >
            <Panel className="px-4 py-3">
              <ul>
                {topics.map(([topic, count]) => (
                  <CountBar key={topic} label={topic} count={count} max={max} />
                ))}
              </ul>
            </Panel>
            <p className="provenance mt-2">
              Counts, not percentages — the sample is small and we would rather show you its size
              than round it into false confidence.
            </p>
          </Section>
        )}

        {tech.length > 0 && (
          <Section
            icon="code"
            title="Technical questions asked"
            meta={relativeDays(page.fact_blocks.questions_tech?.freshest_source_at ?? page.assembled_at)}
          >
            <QuestionList claims={tech} ranked={ranked} />
          </Section>
        )}

        {hr.length > 0 && (
          <Section
            icon="quote"
            title="HR questions asked"
            meta={relativeDays(page.fact_blocks.questions_hr?.freshest_source_at ?? page.assembled_at)}
          >
            <QuestionList claims={hr} ranked={ranked} />
          </Section>
        )}

        {topics.length === 0 && tech.length === 0 && hr.length === 0 && (
          <Empty title="No questions reported yet" icon="listChecks">
            <p>
              This is the part of the page that only your seniors can fill in. One post-drive
              report is three minutes and it is what the next batch reads.
            </p>
          </Empty>
        )}
      </div>
    </CompanyShell>
  );
}
