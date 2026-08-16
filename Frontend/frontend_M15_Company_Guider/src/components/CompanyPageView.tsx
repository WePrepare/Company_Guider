/**
 * The company overview (§2.3).
 *
 * START HERE is above everything else, because at 11 p.m. three days before a
 * drive that is the only section that matters. The old page put eight sections
 * in one column and made the student scroll past all of them; this one answers
 * the three questions they came with — what is the format, am I eligible, what
 * should I fix first — and links out to the detail.
 *
 * The stat rail is the change that does the most work. `4 reports · confirmed`
 * next to `4 rounds` next to `60% cutoff` is the whole company in one glance,
 * and every figure in it is a claim with a source behind it.
 */

import { Link, useParams } from "react-router-dom";

import {
  ClaimRow,
  CommunityTray,
  CompanySaysVsStudentsReport,
  ContestedFact,
  DependencyAlert,
  relativeDays,
} from "@ai/core";
import { useCompanyPage } from "../api";
import { BLOCK_TITLE, type CompanyPage, type RenderedClaim } from "../types";
import { Btn, BtnLink, Empty, Panel, Section, Stat, StatRail, WithRail } from "../ui/primitives";
import { CompanyShell, CompanyShellFallback } from "./CompanyShell";
import { ReportClaimButton } from "./ReportClaim";
import { localCandidateId } from "./candidate";

function splitByState(claims: RenderedClaim[]) {
  return {
    solid: claims.filter((c) => c.verification_state === "confirmed" && c.corroboration_count > 1),
    single: claims.filter((c) => c.verification_state === "reported"),
    contested: claims.filter((c) => c.verification_state === "contested"),
  };
}

/** The reported round structure, as a stepper rather than a sentence. */
function ProcessStepper({ claims }: { claims: RenderedClaim[] }) {
  const best = [...claims].sort((a, b) => b.corroboration_count - a.corroboration_count)[0];
  const rounds = (best?.structured?.rounds ?? []) as
    | { index: number; kind: string; duration_min: number | null }[]
    | undefined;

  if (!rounds || rounds.length === 0) return null;

  return (
    <ol className="space-y-0">
      {rounds.map((round, index) => (
        <li key={round.index} className="flex gap-3.5 border-b border-line py-2.5 last:border-b-0">
          <span
            aria-hidden
            className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full border border-line font-mono text-[11px] text-ink-soft"
          >
            {index + 1}
          </span>
          <span className="min-w-0 flex-1">
            <span className="block text-sm font-medium capitalize text-ink">
              {round.kind.replace(/_/g, " ")}
            </span>
          </span>
          {round.duration_min != null && (
            <span className="provenance shrink-0 self-center">{round.duration_min} min</span>
          )}
        </li>
      ))}
    </ol>
  );
}

function eligibilitySummary(page: CompanyPage): string | null {
  const claim = page.fact_blocks.eligibility?.claims[0];
  const pct = claim?.structured?.min_percentage;
  return pct != null ? `${pct}%` : null;
}

function roundCount(page: CompanyPage): number | null {
  const claims = page.fact_blocks.process?.claims ?? [];
  const best = [...claims].sort((a, b) => b.corroboration_count - a.corroboration_count)[0];
  const count = best?.structured?.round_count;
  return typeof count === "number" ? count : null;
}

export function CompanyPageView() {
  const { companyId } = useParams<{ companyId: string }>();
  const { data, isLoading, error, refetch } = useCompanyPage(companyId, localCandidateId());

  if (isLoading || error || !data) {
    return <CompanyShellFallback isLoading={isLoading} onRetry={() => refetch()} />;
  }

  const page: CompanyPage = data;
  const rounds = roundCount(page);
  const cutoff = eligibilitySummary(page);
  const confirmed = Object.values(page.fact_blocks)
    .flatMap((block) => block?.claims ?? [])
    .filter((claim) => claim.verification_state === "confirmed").length;

  const preparationBlockedBy = page.degraded.find((d) => d.needs_module === "M04");
  const process = page.fact_blocks.process?.claims ?? [];

  return (
    <CompanyShell page={page}>
      <header>
        <h1 className="text-display font-semibold text-balance text-ink">{page.company_name}</h1>
        <p className="provenance mt-2">
          assembled {relativeDays(page.assembled_at)}
          {page.campus && ` · ${page.campus}`}
        </p>
      </header>

      {/* Above the fold on purpose: if part of this page is switched off, the
          student learns that before reading the rest, rather than meeting a
          gap and assuming the product is broken. */}
      {page.degraded.length > 0 && (
        <div className="mt-6">
          <DependencyAlert degraded={page.degraded} />
        </div>
      )}

      <div className="mt-8">
        <StatRail>
          <Stat
            value={page.report_count}
            label={page.report_count === 1 ? "student report" : "student reports"}
            sub={page.data_sufficiency}
            tone={page.report_count >= 3 ? "confirmed" : "reported"}
          />
          <Stat value={rounds ?? "—"} label="rounds reported" sub={rounds ? "from the corpus" : "not reported"} />
          <Stat value={cutoff ?? "—"} label="stated cutoff" sub={cutoff ? "company stated" : "not stated"} />
          <Stat value={confirmed} label="confirmed facts" sub="two or more sources" tone="muted" />
        </StatRail>
      </div>

      <div className="mt-10">
        <WithRail
          rail={
            <>
              {page.start_here && (
                <Panel tone="brand" className="p-4">
                  <p className="rule-label text-brand">Start here</p>
                  <h2 className="mt-1.5 text-sm font-semibold text-ink">
                    {page.start_here.headline}
                  </h2>
                  <p className="mt-1 text-sm text-ink-soft">{page.start_here.detail}</p>
                  <BtnLink to={page.start_here.cta_target} className="mt-3.5 w-full" size="sm">
                    {page.start_here.cta_label} →
                  </BtnLink>
                </Panel>
              )}

              <Panel className="p-4">
                <p className="rule-label">Add to the corpus</p>
                <p className="mt-1.5 text-sm text-ink-soft">
                  Three minutes of your time is the whole reason the next batch has anything to
                  read.
                </p>
                <Link
                  to={`/companies/${companyId}/submit`}
                  className="mt-3 inline-flex w-full items-center justify-center rounded-md border border-line-strong px-3 py-1.5 text-sm font-medium text-ink transition-colors hover:bg-surface-sunken"
                >
                  I gave this drive
                </Link>
              </Panel>

              {page.ratings.length > 0 && (
                <Panel className="p-4">
                  <p className="rule-label">How it felt</p>
                  <ul className="mt-2 space-y-1.5">
                    {page.ratings.map((rating) => (
                      <li key={rating.aspect} className="flex items-baseline gap-2 text-sm">
                        <span className="flex-1 truncate capitalize text-ink-soft">
                          {rating.aspect.replace(/_/g, " ")}
                        </span>
                        <span className="font-medium text-ink" data-numeric>
                          {rating.mean.toFixed(1)}
                        </span>
                        <span className="provenance" data-numeric>
                          n={rating.count}
                        </span>
                      </li>
                    ))}
                  </ul>
                </Panel>
              )}
            </>
          }
        >
          {page.data_sufficiency === "none" && (
            <Empty
              title="We don't have much on this company yet"
              action={
                <>
                  <Link
                    to={`/companies/${companyId}/submit`}
                    className="rounded-md bg-brand px-3.5 py-1.5 text-sm font-medium text-white hover:bg-brand-hover"
                  >
                    Add your experience
                  </Link>
                  <Btn
                    variant="secondary"
                    onClick={() => navigator.clipboard?.writeText(window.location.href)}
                  >
                    Copy link for your seniors
                  </Btn>
                </>
              }
            >
              <p>
                What we'd normally show: round structure, topic frequencies, HR questions,
                cutoffs. We would rather tell you that than invent it.
              </p>
            </Empty>
          )}

          {page.data_sufficiency === "thin" && (
            <p className="rounded-panel border border-reported-line bg-reported-soft px-4 py-3 text-sm text-ink-soft">
              <strong className="font-medium text-ink">
                Only {page.report_count} report so far.
              </strong>{" "}
              Treat everything below as one person's experience, not the pattern.
            </p>
          )}

          {process.length > 0 && (
            <Section
              label="From the corpus"
              title={BLOCK_TITLE.process}
              meta={`${process[0].corroboration_count} reports · ${relativeDays(
                process[0].freshest_source_at,
              )}`}
              action={<ReportClaimButton claims={process} sectionTitle={BLOCK_TITLE.process} />}
            >
              <ProcessStepper claims={process} />
              <div className="mt-4">
                <ContestedFact claims={splitByState(process).contested} />
                <CommunityTray claims={splitByState(process).single} />
              </div>
            </Section>
          )}

          {(["eligibility", "compensation", "tips"] as const).map((kind) => {
            const block = page.fact_blocks[kind];
            if (!block || block.claims.length === 0) return null;
            const { solid, single, contested } = splitByState(block.claims);
            return (
              <Section
                key={kind}
                title={BLOCK_TITLE[kind]}
                meta={relativeDays(block.freshest_source_at ?? page.assembled_at)}
                action={
                  <ReportClaimButton claims={block.claims} sectionTitle={BLOCK_TITLE[kind]} />
                }
              >
                {solid.length > 0 ? (
                  <ul className="divide-y divide-line">
                    {solid.map((claim) => (
                      <ClaimRow key={claim.claim_id} claim={claim} />
                    ))}
                  </ul>
                ) : (
                  <p className="text-sm text-ink-faint">
                    Nothing confirmed here yet — see the community tray below.
                  </p>
                )}
                <ContestedFact claims={contested} />
                <CommunityTray claims={single} />
              </Section>
            );
          })}

          {/* §6.2b — the comparison only we can show. Neither side is presented
              as the truth: the company's own words sit beside what students who
              sat the drive actually rated, and the student decides. Rendering
              only the official half would make us the employer-brand channel
              (Trap 8); rendering only the student half would throw away the
              one block where the contrast IS the information. */}
          {(["culture", "growth"] as const).map((kind) => {
            const block = page.fact_blocks[kind];
            const claims = block?.claims ?? [];
            const companyClaims = claims.filter((c) => c.stance === "company_stated");
            const studentClaims = claims.filter((c) => c.stance !== "company_stated");
            // Ratings belong to culture: they are how students answer the
            // mentorship claim. Growth has no Likert equivalent.
            const ratings = kind === "culture" ? page.ratings : [];

            if (claims.length === 0 && ratings.length === 0) return null;

            return (
              <Section
                key={kind}
                label="Official material ↔ the corpus"
                title={BLOCK_TITLE[kind]}
                meta={relativeDays(block?.freshest_source_at ?? page.assembled_at)}
              >
                <CompanySaysVsStudentsReport
                  companyClaims={companyClaims}
                  studentClaims={studentClaims}
                  ratings={ratings}
                />
                <p className="provenance mt-2">
                  A careers page is authoritative about what the company says, and near-zero
                  evidence about whether it is true. Both halves are shown; neither is marked
                  confirmed.
                </p>
              </Section>
            );
          })}

          {(["products", "tech_stack", "recent_work", "locations"] as const).some(
            (kind) => page.fact_blocks[kind]?.claims.length,
          ) && (
            <Section label="Official material" title="About the company">
              <div className="space-y-5">
                {(["products", "tech_stack", "recent_work", "locations"] as const).map((kind) => {
                  const block = page.fact_blocks[kind];
                  if (!block || block.claims.length === 0) return null;
                  return (
                    <div key={kind}>
                      <p className="rule-label">{BLOCK_TITLE[kind]}</p>
                      <ul className="mt-1 divide-y divide-line">
                        {block.claims.map((claim) => (
                          <ClaimRow key={claim.claim_id} claim={claim} />
                        ))}
                      </ul>
                    </div>
                  );
                })}
              </div>
            </Section>
          )}

          <Section
            title="Your preparation"
            meta={preparationBlockedBy ? "needs M04" : undefined}
            action={
              page.preparation ? (
                <Link
                  to={`/companies/${companyId}/prep`}
                  className="text-sm font-medium text-brand hover:underline"
                >
                  Open →
                </Link>
              ) : undefined
            }
          >
            {preparationBlockedBy ? (
              <p className="rounded-panel border border-reported-line bg-reported-soft px-4 py-3 text-sm text-ink-soft">
                {preparationBlockedBy.explanation}
              </p>
            ) : page.preparation ? (
              <p className="text-sm text-ink-soft">
                Your weakest topic for this company is{" "}
                <strong className="font-medium text-ink capitalize">
                  {page.preparation.weakest[0]}
                </strong>
                , across {page.preparation.based_on_reports} reports.
              </p>
            ) : (
              <p className="text-sm text-ink-soft">
                Not enough reports for this drive yet — we need at least three before comparing
                you against its bar. We would rather show nothing than a number we cannot stand
                behind.
              </p>
            )}
          </Section>
        </WithRail>
      </div>
    </CompanyShell>
  );
}
