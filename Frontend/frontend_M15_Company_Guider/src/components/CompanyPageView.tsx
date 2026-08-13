/**
 * The living company page (M15 §2.3).
 *
 * START HERE is above everything else, because at 11 p.m. three days before a
 * drive that is the only section that matters. Everything below it is for the
 * student who has a week.
 */

import { Link, useParams } from "react-router-dom";

import { Card, DegradedSection, DependencyAlert, ErrorNote, Layout, Spinner } from "@ai/core";
import {
  ClaimRow,
  CommunityTray,
  CompanySaysVsStudentsReport,
  ContestedFact,
  VerificationBadge,
} from "@ai/core";
import { relativeDays } from "@ai/core";
import { useCompanyPage, useMarkHelpful } from "../api";
import { BLOCK_TITLE, type BlockKind, type CompanyPage, type RenderedClaim } from "../types";
import { ExperienceCard } from "./ExperienceCard";
import { TopicFrequencyBars } from "./TopicFrequencyBars";

/** Stable per-browser id so "helpful" is one vote per person without login. */
function localCandidateId(): string {
  const KEY = "ai-interviewer.candidate-id";
  let id = localStorage.getItem(KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(KEY, id);
  }
  return id;
}

const CORPUS_BLOCKS: BlockKind[] = ["process", "questions_tech", "questions_hr", "tips"];
const OFFICIAL_BLOCKS: BlockKind[] = [
  "products",
  "tech_stack",
  "recent_work",
  "locations",
  "eligibility",
  "compensation",
];

function splitByState(claims: RenderedClaim[]) {
  return {
    solid: claims.filter(
      (c) => c.verification_state === "confirmed" && c.corroboration_count > 1,
    ),
    single: claims.filter((c) => c.verification_state === "reported"),
    contested: claims.filter((c) => c.verification_state === "contested"),
  };
}

export function CompanyPageView() {
  const { companyId } = useParams<{ companyId: string }>();
  const candidateId = localCandidateId();
  const { data, isLoading, error, refetch } = useCompanyPage(companyId, candidateId);
  const helpful = useMarkHelpful(companyId ?? "");

  if (isLoading) return <Layout><Spinner label="Assembling this company's page…" /></Layout>;
  if (error || !data)
    return (
      <Layout>
        <ErrorNote
          message="We could not load this company. Is the backend running on port 8000?"
          onRetry={() => refetch()}
        />
      </Layout>
    );

  const page: CompanyPage = data;
  const technical = page.fact_blocks.technical?.claims ?? [];
  const culture = page.fact_blocks.culture?.claims ?? [];

  // The preparation block needs M04's skill graph. If M04 is the reason it is
  // absent, say so; if it is absent because the corpus is thin, that is a
  // different message and not a dependency problem.
  const preparationBlockedBy = page.degraded.find((d) => d.needs_module === "M04");

  return (
    <Layout>
      <header className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h1 className="text-2xl font-semibold text-ink">{page.company_name}</h1>
          <p className="text-sm text-ink-soft">
            {page.report_count === 0
              ? "No student reports yet"
              : `${page.report_count} student ${page.report_count === 1 ? "report" : "reports"}`}
            {page.campus && ` · ${page.campus}`} · updated {relativeDays(page.assembled_at)}
          </p>
        </div>
        <Link
          to={`/companies/${companyId}/submit`}
          className="rounded bg-brand px-3 py-1.5 text-sm font-medium text-white"
        >
          I gave this drive
        </Link>
      </header>

      {/* ---------- missing upstream modules ----------
          Above the fold on purpose: if part of this page is switched off, the
          student should learn that before they read the rest, not discover a
          gap and assume the product is broken. */}
      {page.degraded.length > 0 && (
        <div className="mt-4">
          <DependencyAlert degraded={page.degraded} />
        </div>
      )}

      {/* ---------- START HERE ---------- */}
      {page.start_here && (
        <section className="mt-4 rounded-lg border-2 border-brand bg-brand-soft/60 p-4">
          <p className="text-xs font-semibold tracking-wide text-brand uppercase">
            ⚡ Start here
          </p>
          <h2 className="mt-1 text-lg font-semibold text-ink">{page.start_here.headline}</h2>
          <p className="mt-1 text-sm text-ink-soft">{page.start_here.detail}</p>
          <button
            type="button"
            className="mt-3 rounded bg-brand px-4 py-2 text-sm font-medium text-white"
          >
            {page.start_here.cta_label}
          </button>
        </section>
      )}

      {/* ---------- thin-data honesty ---------- */}
      {page.data_sufficiency === "none" && (
        <section className="mt-4 rounded-lg border border-dashed border-line p-5">
          <h2 className="font-semibold text-ink">We don't have much on this company yet.</h2>
          <p className="mt-1 text-sm text-ink-soft">
            What we'd normally show: round structure, topic frequencies, HR
            questions, cutoffs. We would rather tell you that than invent it.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Link
              to={`/companies/${companyId}/submit`}
              className="rounded border border-line px-3 py-1.5 text-sm hover:border-brand"
            >
              Add your experience
            </Link>
            <button
              type="button"
              onClick={() => navigator.clipboard?.writeText(window.location.href)}
              className="rounded border border-line px-3 py-1.5 text-sm hover:border-brand"
            >
              Copy link for your seniors
            </button>
          </div>
        </section>
      )}

      {page.data_sufficiency === "thin" && (
        <p className="mt-4 rounded border border-reported/40 bg-reported-soft/40 p-2 text-sm text-ink-soft">
          Only {page.report_count} report so far — treat everything below as one
          person's experience, not the pattern.
        </p>
      )}

      {/* ---------- corpus blocks ---------- */}
      {CORPUS_BLOCKS.map((kind) => {
        const block = page.fact_blocks[kind];
        if (!block || block.claims.length === 0) return null;
        const { solid, single, contested } = splitByState(block.claims);
        return (
          <div key={kind} className="mt-4">
            <Card
              title={BLOCK_TITLE[kind]}
              action={
                solid.length > 0 ? (
                  <VerificationBadge state="confirmed" count={solid[0].corroboration_count} />
                ) : undefined
              }
            >
              {solid.length > 0 ? (
                <ul className="divide-y divide-line/60">
                  {solid.map((c) => (
                    <ClaimRow key={c.claim_id} claim={c} />
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-ink-faint">
                  Nothing confirmed here yet — see the community tray below.
                </p>
              )}
              <ContestedFact claims={contested} />
              <CommunityTray claims={single} />
            </Card>
          </div>
        );
      })}

      {/* ---------- what they ask ---------- */}
      {technical.length > 0 && (
        <div className="mt-4">
          <Card title="What they ask" icon="💻">
            <TopicFrequencyBars claims={technical} />
            <p className="mt-2 text-xs text-ink-faint">
              Counts, not percentages — the sample is small and we would rather
              show you its size than round it into false confidence.
            </p>
          </Card>
        </div>
      )}

      {/* ---------- experiences ---------- */}
      {page.experiences.length > 0 && (
        <div className="mt-4">
          <Card title={`Student experiences (${page.experiences.length})`} icon="🎓">
            <div className="space-y-3">
              {page.experiences.map((e) => (
                <ExperienceCard
                  key={e.submission_id}
                  experience={e}
                  busy={helpful.isPending}
                  onHelpful={() =>
                    helpful.mutate({ submissionId: e.submission_id, candidateId })
                  }
                />
              ))}
            </div>
          </Card>
        </div>
      )}

      {/* ---------- company says vs students report ---------- */}
      {(culture.length > 0 || page.ratings.length > 0) && (
        <div className="mt-4">
          <CompanySaysVsStudentsReport
            companyClaims={culture.filter((c) => c.stance === "company_stated")}
            studentClaims={culture.filter((c) => c.stance === "fact")}
            ratings={page.ratings}
          />
        </div>
      )}

      {/* ---------- talking points ---------- */}
      {page.talking_points.length > 0 && (
        <div className="mt-4">
          <Card title="What you can talk about" icon="🗣️">
            <p className="mb-2 text-xs text-ink-soft">
              Suggested framing only. Every company fact below is linked to a
              source — the wording is ours, the knowledge is theirs.
            </p>
            <div className="space-y-3">
              {page.talking_points.map((tp) => (
                <div key={tp.id} className="rounded border border-line p-3">
                  <p className="font-medium text-ink">“{tp.prompt}”</p>
                  <p className="mt-1 text-sm text-ink-soft">→ {tp.suggested_angle}</p>
                  {tp.likely_followups.length > 0 && (
                    <ul className="mt-1 text-xs text-ink-faint">
                      {tp.likely_followups.map((f, i) => (
                        <li key={i}>↳ likely follow-up: {f}</li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}

      {/* ---------- official blocks ---------- */}
      {OFFICIAL_BLOCKS.some((k) => page.fact_blocks[k]?.claims.length) && (
        <div className="mt-4">
          <Card title="About the company" icon="🏢">
            {OFFICIAL_BLOCKS.map((kind) => {
              const block = page.fact_blocks[kind];
              if (!block || block.claims.length === 0) return null;
              return (
                <div key={kind} className="mb-3">
                  <h3 className="text-xs font-semibold tracking-wide text-ink-soft uppercase">
                    {BLOCK_TITLE[kind]}
                  </h3>
                  <ul className="divide-y divide-line/60">
                    {block.claims.map((c) => (
                      <ClaimRow key={c.claim_id} claim={c} />
                    ))}
                  </ul>
                </div>
              );
            })}
          </Card>
        </div>
      )}

      {/* ---------- preparation ----------
          When M04 is down we render DegradedSection IN PLACE of this block,
          never an empty card next to it: a gap with no explanation is exactly
          the failure this is meant to prevent. */}
      <div className="mt-4">
        {!page.preparation && preparationBlockedBy ? (
          <DegradedSection title="Your preparation" icon="🎯" needs={preparationBlockedBy}>
            Everything above is from student reports and does not depend on it.
          </DegradedSection>
        ) : (
        <Card title="Your preparation" icon="🎯">
          {page.preparation ? (
            <>
              <ul className="space-y-1">
                {Object.entries(page.preparation.per_topic).map(([topic, score]) => (
                  <li key={topic} className="flex items-center gap-2">
                    <span className="w-32 shrink-0 text-sm capitalize">{topic}</span>
                    <span className="h-2 flex-1 overflow-hidden rounded-full bg-line/60">
                      <span
                        className="block h-full rounded-full bg-confirmed"
                        style={{ width: `${Math.round(score * 100)}%` }}
                      />
                    </span>
                    <span className="tabular w-10 text-right text-xs text-ink-soft">
                      {Math.round(score * 100)}%
                    </span>
                  </li>
                ))}
              </ul>
              {page.preparation.weakest.length > 0 && (
                <p className="mt-2 text-sm text-ink">
                  Main gap:{" "}
                  <strong className="capitalize">{page.preparation.weakest[0]}</strong>
                </p>
              )}
            </>
          ) : (
            <p className="text-sm text-ink-soft">
              Not enough reports for this drive yet — we need at least three
              before comparing you against its bar. We would rather show nothing
              than a number we cannot stand behind.
            </p>
          )}
        </Card>
        )}
      </div>

      <p className="mt-6 text-xs text-ink-faint">
        Assembled {relativeDays(page.assembled_at)}. Something look wrong?
        Reporting it is the fastest way to fix it for the next student.
      </p>
    </Layout>
  );
}
