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
 *
 * ── Colour, reduced ─────────────────────────────────────────────────────────
 * `theme.css` claims colour is "reserved almost entirely for verification
 * state", and that held token-by-token while collapsing in aggregate: one
 * viewport of this page could contain a brand-soft START HERE panel, a
 * `confirmed` green stat, a `reported` amber stat, a `contested` red tray, a
 * `company` purple block and a `reported-soft` thin-data warning. Six semantic
 * hues, all shouting, which reads as a status dashboard — the exact aesthetic
 * the design says it is avoiding — rather than as a document with citations.
 *
 * The rule now: **verification colour lives on the badge, never on the
 * surrounding surface.** The stat rail is ink; the sufficiency of the evidence
 * is a `Pill` under the number. Amber survives in exactly one place, the
 * thin-data callout, because "treat this as one person's experience" is a
 * warning and warnings are allowed to look like warnings.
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
import { useCompanyPage, useDriveVariants } from "../api";
import { isStaff } from "../lib/staff";
import { BLOCK_TITLE, ROUND_LABEL, type CompanyPage, type RenderedClaim, type RoundKind } from "../types";
import { Icon } from "../ui/Icon";
import {
  Btn,
  BtnLink,
  Callout,
  Empty,
  Panel,
  Pill,
  Section,
  Stat,
  StatRail,
  WithRail,
} from "../ui/primitives";
import { CompanyShell, CompanyShellFallback } from "./CompanyShell";
import { NewsCards } from "./NewsCards";
import { ReportClaimButton } from "./ReportClaim";
import { pageCandidateId } from "./candidate";

/** Only people who sat the drive count as "students report"; a public page does not. */
const STUDENT_SOURCES = new Set(["student_submission", "placement_archive"]);
const isStudentSourced = (claim: RenderedClaim) =>
  claim.sources.some((src) => STUDENT_SOURCES.has(String(src.source_type)));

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
        <li
          key={round.index}
          className="flex gap-3.5 border-b border-hairline py-2.5 last:border-b-0"
        >
          <span
            aria-hidden
            className="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full border border-line font-mono text-[11px] text-ink-soft"
          >
            {index + 1}
          </span>
          <span className="min-w-0 flex-1">
            {/*
              `ROUND_LABEL`, not `capitalize` over the raw enum. Title-casing
              `hr` gives "Hr", and `gd` gives "Gd" — the two round kinds that
              are initialisms are exactly the two that a generic transform gets
              wrong, and the lookup table with the right strings in it already
              exists and is already what the submission form offers.
            */}
            <span className="block text-sm font-medium text-ink">
              {ROUND_LABEL[round.kind as RoundKind] ?? round.kind.replace(/_/g, " ")}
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
  const { data, isLoading, error, refetch } = useCompanyPage(companyId, pageCandidateId());
  /*
    §3.2.2 calls Company -> DriveVariant -> Drive the one modelling mistake that
    is not cheaply undoable, and the backend has carried variants since the
    first commit. `GET /companies/{id}/variants` had no caller, so a student
    reading "the process" had no way to know WHICH drive it described — and at
    a company that runs two, that is the difference between preparing for the
    right interview and the wrong one.
  */
  const variants = useDriveVariants(companyId);

  if (isLoading || error || !data) {
    return (
      <CompanyShellFallback isLoading={isLoading} error={error} onRetry={() => refetch()} />
    );
  }

  const page: CompanyPage = data;
  const rounds = roundCount(page);
  const cutoff = eligibilitySummary(page);
  const confirmed = Object.values(page.fact_blocks)
    .flatMap((block) => block?.claims ?? [])
    .filter((claim) => claim.verification_state === "confirmed").length;

  const preparationBlockedBy = page.degraded.find((d) => d.needs_module === "M04");
  const process = page.fact_blocks.process?.claims ?? [];
  // `weakest` is indexed below. It was indexed with no guard, so an empty array
  // rendered an empty <strong> in the middle of a sentence — "your weakest topic
  // for this company is , across 4 reports".
  const weakest = page.preparation?.weakest?.[0];
  const submitTo = `/companies/${companyId}/submit`;

  return (
    <CompanyShell page={page}>
      <header className="border-b border-line pb-6">
        <h1 className="text-title font-semibold tracking-tight text-balance text-ink">{page.company_name}</h1>
        <p className="mt-2 flex flex-wrap items-center gap-x-2 text-xs text-ink-faint">
          <span>
            Updated {relativeDays(page.assembled_at)}
            {page.campus && ` · ${page.campus}`}
          </span>
          {/*
            The student's way into the compliance view. The curation console is
            staff-only now — it can rewrite a company's canonical URLs and start
            an outbound crawl, which has no business in a student's nav — but
            "where did this page come from" is exactly the question this module
            exists to answer, so the read-only half stays one tap from the
            provenance line that raises it.
          */}
          <Link
            to={`/companies/${companyId}/sources`}
            className="inline-flex items-center gap-1 text-brand underline decoration-dotted underline-offset-2 hover:no-underline"
          >
            where this came from
            <Icon name="chevronRight" size={12} />
          </Link>
        </p>
      </header>

      {/*
        Shown only when there is more than one. A single variant is just "the
        drive" and naming it would be noise; two or more is a fact the student
        has to act on, because the round format below belongs to one of them.
      */}
      {(variants.data?.length ?? 0) > 1 && (
        <div className="mt-5">
          <Callout tone="warn" icon="scales" title="This company runs more than one drive.">
            <p className="mt-0.5">
              The reports below are pooled across all of them, so check the round format against
              the one you are sitting.
            </p>
            <ul className="mt-2.5 flex flex-wrap gap-1.5">
              {variants.data!.map((variant) => (
                <li key={variant.id}>
                  <Pill tone="strong" icon="building">
                    {variant.name}
                    {variant.role_archetype && ` · ${variant.role_archetype}`}
                    {variant.typical_package_lpa != null &&
                      ` · ${variant.typical_package_lpa} LPA`}
                    {variant.bond_months != null && ` · ${variant.bond_months}-month bond`}
                  </Pill>
                </li>
              ))}
            </ul>
          </Callout>
        </div>
      )}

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
            sub={<Pill tone={page.report_count >= 3 ? "confirmed" : "reported"}>
              {page.data_sufficiency}
            </Pill>}
          />
          <Stat
            value={rounds ?? "—"}
            label="rounds reported"
            sub={rounds ? "from student reports" : "not reported"}
          />
          <Stat
            value={cutoff ?? "—"}
            label="stated cutoff"
            sub={cutoff ? "company stated" : "not stated"}
          />
          <Stat value={confirmed} label="confirmed facts" sub="two or more sources" />
        </StatRail>
      </div>

      <div className="mt-10">
        <WithRail
          rail={
            <>
              {page.start_here && (
                <Panel tone="brand" className="p-4">
                  <p className="rule-label flex items-center gap-1.5 text-brand">
                    <Icon name="zap" size={13} />
                    Start here
                  </p>
                  <h2 className="mt-1.5 text-sm font-semibold text-ink">
                    {page.start_here.headline}
                  </h2>
                  <p className="mt-1 text-sm text-ink-soft">{page.start_here.detail}</p>
                  <BtnLink
                    to={page.start_here.cta_target}
                    className="mt-3.5 w-full"
                    iconAfter="arrowRight"
                  >
                    {page.start_here.cta_label}
                  </BtnLink>
                </Panel>
              )}

              <Panel className="p-4">
                <p className="rule-label">Add your report</p>
                <p className="mt-1.5 text-sm text-ink-soft">
                  Three minutes of your time is the whole reason the next batch has anything to
                  read.
                </p>
                {/* One affordance, one component. There were two "go to submit"
                    buttons on this page — a hand-rolled <Link> with inline
                    classes here and a <Btn> in the empty state — styled
                    differently, on the same screen, for the same action. */}
                <BtnLink to={submitTo} variant="secondary" className="mt-3 w-full" icon="send">
                  I gave this drive
                </BtnLink>
              </Panel>

              {page.ratings.length > 0 && (
                <Panel className="p-4">
                  <p className="rule-label">How it felt</p>
                  <ul className="mt-2 space-y-1.5">
                    {page.ratings.map((rating) => (
                      <li key={rating.aspect} className="flex items-baseline gap-2 text-sm">
                        <span className="flex-1 truncate text-ink-soft capitalize">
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
              icon="building"
              action={
                <>
                  <BtnLink to={submitTo} icon="send">
                    Add your experience
                  </BtnLink>
                  <Btn
                    variant="secondary"
                    icon="copy"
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
            <Callout
              tone="warn"
              title={`Only ${page.report_count} ${
                page.report_count === 1 ? "report" : "reports"
              } so far.`}
            >
              <p className="mt-0.5">
                Treat everything below as one person's experience, not the pattern.
              </p>
            </Callout>
          )}

          {process.length > 0 && (
            <Section
              label="From student reports"
              icon="listChecks"
              title={BLOCK_TITLE.process}
              meta={`${process[0].corroboration_count} ${process[0].corroboration_count === 1 ? "report" : "reports"} · ${relativeDays(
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
                  <ul className="divide-y divide-hairline">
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
            const studentClaims = claims.filter(
              (c) => c.stance !== "company_stated" && isStudentSourced(c),
            );
            // Ratings belong to culture: they are how students answer the
            // mentorship claim. Growth has no Likert equivalent.
            const ratings = kind === "culture" ? page.ratings : [];

            if (companyClaims.length + studentClaims.length === 0 && ratings.length === 0) return null;

            return (
              <Section
                key={kind}
                label="The company says ↔ students report"
                icon="scales"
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

          {(page.fact_blocks.recent_work?.claims.length ?? 0) > 0 && (
            <Section
              label="Latest"
              icon="building"
              title="What they're working on"
              meta={relativeDays(page.fact_blocks.recent_work?.freshest_source_at ?? page.assembled_at)}
            >
              <NewsCards claims={page.fact_blocks.recent_work?.claims ?? []} />
            </Section>
          )}

          {(["growth", "products", "tech_stack", "locations"] as const).some((kind) =>
            kind === "growth"
              ? (page.fact_blocks.growth?.claims ?? []).some((c) => c.stance !== "company_stated" && !isStudentSourced(c))
              : page.fact_blocks[kind]?.claims.length,
          ) && (
            <Section label="Official material" icon="building" title="About the company">
              <div className="space-y-5">
                {(["growth", "products", "tech_stack", "locations"] as const).map((kind) => {
                  const block = page.fact_blocks[kind];
                  const shown = (block?.claims ?? []).filter(
                    (c) => kind !== "growth" || (c.stance !== "company_stated" && !isStudentSourced(c)),
                  );
                  if (!block || shown.length === 0) return null;
                  return (
                    <div key={kind}>
                      <h3 className="rule-label">{BLOCK_TITLE[kind]}</h3>
                      <ul className="mt-1 divide-y divide-hairline">
                        {shown.map((claim) => (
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
            icon="target"
            meta={preparationBlockedBy ? "needs your skill graph" : undefined}
            action={
              page.preparation ? (
                <Link
                  to={`/companies/${companyId}/prep`}
                  className="inline-flex items-center gap-1 text-sm font-medium text-brand hover:underline"
                >
                  Open
                  <Icon name="arrowRight" size={14} />
                </Link>
              ) : undefined
            }
          >
            {preparationBlockedBy ? (
              <Callout tone="warn">
                <p>{preparationBlockedBy.explanation}</p>
              </Callout>
            ) : page.preparation && weakest ? (
              <p className="text-sm text-ink-soft">
                Your weakest topic for this company is{" "}
                <strong className="font-medium text-ink capitalize">{weakest}</strong>, across{" "}
                {page.preparation.based_on_reports} reports.
              </p>
            ) : page.preparation ? (
              <p className="text-sm text-ink-soft">
                We compared you against {page.preparation.based_on_reports} reports for this drive
                and found no topic clearly behind the others. Open the section for the
                topic-by-topic view.
              </p>
            ) : (
              <p className="text-sm text-ink-soft">
                Not enough reports for this drive yet — we need at least three before comparing
                you against its bar. We would rather show nothing than a number we cannot stand
                behind.
              </p>
            )}
          </Section>

          {isStaff() && (
            <Callout tone="note" icon="shield" title="You are viewing this as placement staff.">
              <p className="mt-0.5">
                The curation console is in your rail. Students do not see it — they get the
                read-only compliance view from the “where this came from” link at the top.
              </p>
            </Callout>
          )}
        </WithRail>
      </div>
    </CompanyShell>
  );
}
