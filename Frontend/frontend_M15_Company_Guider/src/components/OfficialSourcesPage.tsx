/**
 * Where this page's official material came from (§6.8, build order day 9).
 *
 * Five URLs, recorded once by a human, about five minutes per company. It is
 * the highest-certainty work in the module — no students, no corpus, no model —
 * and it is what stops a new company page from being blank (AC-15.15).
 *
 * This screen exists to make the compliance VISIBLE rather than buried in a
 * log. robots.txt, the rate limit, the daily quota, the excerpt cap and the
 * validation result are all things we promise companies whose pages we read,
 * and a promise you cannot see the state of is a promise nobody is keeping.
 *
 * ── One screen, two audiences ───────────────────────────────────────────────
 * That argument is a good argument for TRANSPARENCY. It is not an argument for
 * what was shipped: `companySections()` put this route in the navigation rail of
 * every visitor with no gate, and the page let anybody rewrite a company's five
 * canonical URLs and press **"Fetch now"** — firing an outbound crawl from the
 * institution's IP — then read back the request log with its status codes and
 * robots refusals. A write-capable admin console in a student's nav is the one
 * screen here that would embarrass a demo.
 *
 * So the read-only half is what a student sees, reached from the "where this
 * came from" link beside the assembled date on the overview, which is where the
 * question actually gets asked. The editable half renders only for placement
 * staff (`lib/staff.ts`, which is honest about being an affordance gate rather
 * than authentication — the real gate has to be on the write endpoints).
 *
 * Nothing was thrown away in the split. The compliance record was the best
 * layout in the module and the students are the audience with the most reason to
 * want it: it is the difference between "trust us" and "here is the page, here
 * is the date we read it, here is what we were refused."
 */

import { useState } from "react";
import { useParams } from "react-router-dom";

import { relativeDays, shortDate } from "@ai/core";
import { isStaff } from "../lib/staff";
import {
  type OfficialSourcesIn,
  useCompanyPage,
  useCreateTakedown,
  useFetchLog,
  useFetchOfficial,
  useOfficialSources,
  useSaveOfficialSources,
} from "../api";
import type { CompanyPage, OfficialSources } from "../types";
import { Field, TextInput } from "../ui/fields";
import { Icon } from "../ui/Icon";
import { Btn, Callout, Empty, Panel, Pill, Section, Stat, StatRail } from "../ui/primitives";
import { CompanyShell, CompanyShellFallback } from "./CompanyShell";

/**
 * Just enough of the `useOfficialSources` result for the two children.
 *
 * A structural type rather than react-query's `UseQueryResult`: these
 * components read `data` and nothing else, and typing the whole query result
 * would make them impossible to render from a test or a story without building
 * a query client.
 */
type SourcesQuery = { data?: OfficialSources | null };

const FIELDS = [
  ["official_domain", "Official domain", "acme.com"],
  ["careers_url", "Careers", "https://acme.com/careers"],
  ["engineering_blog_url", "Engineering blog", "https://acme.com/blog"],
  ["newsroom_url", "Newsroom", "https://acme.com/news"],
  ["life_at_url", "Life at", "https://acme.com/life"],
] as const;

const FIELD_LABEL = Object.fromEntries(FIELDS.map(([key, label]) => [key, label])) as Record<
  string,
  string
>;

/**
 * A URL, checked before it is sent.
 *
 * The curation form had no validation at all, and a malformed URL here does not
 * fail loudly — it produces a fetch that 404s, a company page that stays thin,
 * and no obvious connection between the two. The domain field takes a bare
 * hostname; everything else must be an absolute http(s) URL.
 */
function urlProblem(key: string, value: string): string | null {
  if (!value.trim()) return null;
  if (key === "official_domain") {
    return /^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/i.test(value.trim())
      ? null
      : "A bare hostname, with no scheme and no path — “acme.com”.";
  }
  try {
    const parsed = new URL(value.trim());
    return parsed.protocol === "http:" || parsed.protocol === "https:"
      ? null
      : "Only http and https can be fetched.";
  } catch {
    return "That is not a full URL — it needs to start with https://.";
  }
}

export function OfficialSourcesPage() {
  const { companyId } = useParams<{ companyId: string }>();
  const page = useCompanyPage(companyId);
  const sources = useOfficialSources(companyId);
  const log = useFetchLog(sources.data?.official_domain);
  const staff = isStaff();

  if (page.isLoading || page.error || !page.data) {
    return (
      <CompanyShellFallback
        isLoading={page.isLoading}
        error={page.error}
        onRetry={() => page.refetch()}
      />
    );
  }

  const company: CompanyPage = page.data;
  const rows = log.data ?? [];
  const refused = rows.filter((row) => !row.ok);

  return (
    <CompanyShell page={company}>
      <header>
        <p className="rule-label">{company.company_name}</p>
        <h1 className="mt-1.5 text-title font-semibold text-ink">
          {staff ? "Official sources" : "Where this came from"}
        </h1>
        <p className="measure mt-3 text-read text-pretty text-ink-soft">
          The company's own material on this page comes from five URLs a human recorded by hand —
          never discovered automatically. Company-name to domain resolution fails on acquisitions,
          regional sites, <code className="font-mono text-sm">.in</code> versus{" "}
          <code className="font-mono text-sm">.com</code> and the consulting arm versus the product
          arm, and every one of those failures produces a page confidently about the wrong company.
        </p>
      </header>

      <div className="mt-8">
        <StatRail>
          <Stat
            value={rows.length}
            label="requests made"
            sub={sources.data?.official_domain ?? "no domain recorded"}
          />
          <Stat value={refused.length} label="we did not make" sub="robots.txt or rate limit" />
          <Stat
            value={FIELDS.filter(
              ([key]) => (sources.data as Record<string, string | null> | undefined)?.[key],
            ).length}
            label="of 5 URLs recorded"
            sub={
              sources.data?.curated_at
                ? `curated ${relativeDays(sources.data.curated_at)}`
                : "not curated yet"
            }
          />
          <Stat
            value={sources.data?.robots_last_checked_at ? "yes" : "—"}
            label="robots.txt checked"
            sub={
              sources.data?.robots_last_checked_at
                ? shortDate(sources.data.robots_last_checked_at)
                : "no fetch attempted yet"
            }
          />
        </StatRail>
      </div>

      <div className="mt-10 space-y-10">
        {staff ? (
          <>
            <CurationConsole companyId={companyId ?? ""} sources={sources} />
            <TakedownForm companyId={companyId ?? ""} />
          </>
        ) : (
          <SourceList sources={sources} />
        )}

        <Section
          title="Every request, including the ones we refused to make"
          icon="document"
          meta={sources.data?.official_domain ?? undefined}
        >
          {rows.length > 0 ? (
            <>
              <Panel className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-line">
                      {["when", "url", "status", "outcome"].map((heading) => (
                        <th key={heading} className="rule-label px-4 py-2 font-semibold">
                          {heading}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-hairline">
                    {rows.slice(0, 20).map((row) => (
                      <tr key={row.id}>
                        <td className="provenance px-4 py-2 whitespace-nowrap">
                          {relativeDays(row.fetched_at)}
                        </td>
                        <td className="max-w-xs truncate px-4 py-2 font-mono text-xs text-ink-soft">
                          {row.url}
                        </td>
                        <td className="px-4 py-2 font-mono text-xs" data-numeric>
                          {row.status || "—"}
                        </td>
                        <td className="px-4 py-2">
                          <Pill
                            tone={row.ok ? "confirmed" : "reported"}
                            icon={row.ok ? "check" : "slash"}
                          >
                            {row.ok ? "fetched" : row.reason || "refused"}
                          </Pill>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Panel>
              {/* The cap used to be a silent `.slice(0, 20)` — a truncated
                  compliance record that does not say it is truncated is the one
                  kind of log that is worse than no log. */}
              <p className="provenance mt-2">
                {rows.length > 20
                  ? `showing the 20 most recent of ${rows.length}`
                  : `all ${rows.length} on record`}{" "}
                · refusals are shown, not swallowed — a page blocked by robots.txt or a number the
                validator could not find is why a company looks thin
              </p>
            </>
          ) : (
            <Empty title="Nothing fetched yet" icon="document">
              <p>
                Every outbound request lands here, including the ones we refused to make — that is
                how “did we honour robots.txt and the rate limit” becomes a question you can
                answer rather than a claim you have to believe.
              </p>
            </Empty>
          )}
        </Section>
      </div>
    </CompanyShell>
  );
}

/**
 * Read-only: the five URLs as links, which is all a student needs.
 *
 * Declared at module scope, like `CurationConsole` below, and not nested inside
 * `OfficialSourcesPage`. A component declared in a render body is a NEW
 * component type on every render, so React unmounts and remounts it each time
 * the parent renders — which throws away `CurationConsole`'s draft state on
 * every keystroke and drops focus out of the field being typed in.
 */
function SourceList({ sources }: { sources: SourcesQuery }) {
  const current = (sources.data ?? {}) as Record<string, string | null>;
  const recorded = FIELDS.filter(([key]) => current[key]);

  return (
    <Section
      title="The five URLs"
      icon="link"
      meta={
        sources.data?.curated_at
          ? `curated ${relativeDays(sources.data.curated_at)}`
          : "not curated yet"
      }
    >
      {recorded.length === 0 ? (
        <Empty title="Nobody has recorded this company's sources yet" icon="link">
          <p>
            Which is why the official half of this company's page is empty. It is about five
            minutes of work for the placement cell, and it is the difference between a blank
            page and a page.
          </p>
        </Empty>
      ) : (
        <Panel className="divide-y divide-hairline">
          {recorded.map(([key, label]) => {
            const value = current[key]!;
            const href = key === "official_domain" ? `https://${value}` : value;
            return (
              <div
                key={key}
                className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2.5"
              >
                <span className="w-40 shrink-0 text-sm font-medium text-ink">{label}</span>
                <a
                  href={href}
                  target="_blank"
                  rel="noreferrer noopener"
                  className="inline-flex min-w-0 items-center gap-1.5 font-mono text-xs text-brand hover:underline"
                >
                  <span className="truncate">{value}</span>
                  <Icon name="externalLink" size={12} />
                </a>
              </div>
            );
          })}
        </Panel>
      )}
      <p className="provenance mt-2">
        robots.txt is checked before every request, always — including careers paths.
      </p>
    </Section>
  );
}

/** Staff only: the same five URLs, editable, plus the crawl trigger. */
function CurationConsole({ companyId: id, sources }: { companyId: string; sources: SourcesQuery }) {
  const save = useSaveOfficialSources(id);
  const fetchNow = useFetchOfficial(id);
  const [draft, setDraft] = useState<Record<string, string | null> | null>(null);
  const current = draft ?? ((sources.data ?? {}) as Record<string, string | null>);
  const [confirming, setConfirming] = useState(false);

  const problems = FIELDS.map(([key]) => [key, urlProblem(key, current[key] ?? "")] as const)
    .filter(([, problem]) => problem)
    .map(([key, problem]) => `${FIELD_LABEL[key]}: ${problem}`);

  return (
    <Section
      title="Curate the five URLs"
      icon="shield"
      meta={
        sources.data?.curated_at ? `curated ${relativeDays(sources.data.curated_at)}` : "new"
      }
    >
      <Callout tone="warn" icon="shield" title="Staff view.">
        <p className="mt-0.5">
          Saving these changes what every student reads on this company's page, and “Fetch now”
          makes real outbound requests from this network. Students see the read-only version of
          this screen.
        </p>
      </Callout>

      <div className="mt-4 space-y-4">
        {FIELDS.map(([key, label, placeholder]) => (
          <Field key={key} label={label} error={urlProblem(key, current[key] ?? "")}>
            {({ id: fieldId, invalid }) => (
              <TextInput
                id={fieldId}
                aria-invalid={invalid || undefined}
                inputMode="url"
                spellCheck={false}
                value={current[key] ?? ""}
                onChange={(event) => setDraft({ ...current, [key]: event.target.value })}
                placeholder={placeholder}
                className="font-mono text-xs"
              />
            )}
          </Field>
        ))}
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-2">
        <Btn
          icon="check"
          disabled={!draft || save.isPending || problems.length > 0}
          onClick={() =>
            save.mutate(current as unknown as OfficialSourcesIn, {
              onSuccess: () => setDraft(null),
            })
          }
        >
          {save.isPending ? "Saving…" : "Save"}
        </Btn>

        {/*
          A confirmation step before a network action.

          "Fetch now" used to fire on one click. It is an outbound crawl of a
          third party's site from the institution's address, against a quota
          we promise them — the one action on this screen that reaches outside
          the building, and it was the easiest to press by accident.
        */}
        {confirming ? (
          <span className="flex flex-wrap items-center gap-2">
            <Btn
              variant="danger"
              icon="send"
              disabled={fetchNow.isPending}
              onClick={() => {
                setConfirming(false);
                fetchNow.mutate();
              }}
            >
              Yes, fetch {sources.data?.official_domain}
            </Btn>
            <Btn variant="ghost" onClick={() => setConfirming(false)}>
              Cancel
            </Btn>
          </span>
        ) : (
          <Btn
            variant="secondary"
            icon="refresh"
            disabled={!sources.data?.official_domain || fetchNow.isPending || Boolean(draft)}
            onClick={() => setConfirming(true)}
          >
            {fetchNow.isPending ? "Fetching…" : "Fetch now"}
          </Btn>
        )}

        {draft && <span className="provenance">save before fetching</span>}
      </div>

      {problems.length > 0 && (
        <ul className="mt-3 space-y-1">
          {problems.map((problem) => (
            <li key={problem} className="provenance text-contested">
              {problem}
            </li>
          ))}
        </ul>
      )}

      {/*
        `aria-live`, because this region appears after a network round trip
        with no other change on screen. Without it, a staff member using a
        screen reader presses "Fetch" and is told nothing at all.
      */}
      <div aria-live="polite" className="mt-6">
        {fetchNow.data && (
          <Panel className="divide-y divide-hairline">
            <div className="grid grid-cols-2 gap-4 px-4 py-3 sm:grid-cols-4">
              {(
                [
                  [
                    "pages fetched",
                    `${fetchNow.data.urls_fetched}/${fetchNow.data.urls_attempted}`,
                  ],
                  ["facts extracted", fetchNow.data.facts_extracted],
                  ["validated", fetchNow.data.facts_validated],
                  ["claims written", fetchNow.data.claims_written],
                ] as const
              ).map(([label, value]) => (
                <div key={label}>
                  <p className="text-section font-semibold text-ink" data-numeric>
                    {value}
                  </p>
                  <p className="provenance">{label}</p>
                </div>
              ))}
            </div>
            {fetchNow.data.notes.length > 0 && (
              <ul className="space-y-1 px-4 py-3">
                {fetchNow.data.notes.map((note, index) => (
                  <li key={index} className="provenance">
                    {note}
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        )}
        {fetchNow.isError && (
          <Callout tone="contested" title="The fetch did not run.">
            <p className="mt-0.5">
              Nothing was written and nothing was requested from the company's site.
            </p>
          </Callout>
        )}
      </div>
    </Section>
  );
}

/**
 * Honouring a removal request (§6.8).
 *
 * The spec publishes a **seven-day SLA** for corrections and removals, and the
 * backend stores the request, the action taken and the gap between them exactly
 * so that the promise is queryable rather than asserted. `POST /admin/takedown`
 * had no caller, so the only way to honour a company's request was to send the
 * request by hand — which means the SLA was a sentence in a document.
 *
 * Two things this form has to make impossible to get wrong.
 *
 * **It is not the same button as "uphold a report".** A student saying a fact
 * is wrong goes to the review queue and ends in the claim being marked
 * contested, because §6.4 shows disagreement rather than hiding it. A COMPANY
 * asking for their material to be removed is a different basis and a different
 * outcome: the sources are purged. Rendering the two as variants of each other
 * is how a reviewer eventually reaches for the wrong one.
 *
 * **`blocks_refetch` is the part that makes it real.** Deleting the rows alone
 * would be silently undone by the next nightly crawl, so the block is on by
 * default and the copy says why.
 */
function TakedownForm({ companyId }: { companyId: string }) {
  const takedown = useCreateTakedown();
  const [url, setUrl] = useState("");
  const [domain, setDomain] = useState("");
  const [requester, setRequester] = useState("");
  const [reason, setReason] = useState("");
  const [confirming, setConfirming] = useState(false);

  const targeted = url.trim() || domain.trim();

  return (
    <Section title="Removal request" icon="shield" meta="7-day SLA">
      <Callout tone="warn" icon="alert" title="This is the company's path, not a student's.">
        <p className="mt-0.5">
          A student who says a fact is wrong goes to the review queue, and upholding marks the
          claim <strong className="font-medium text-ink">contested</strong> so both accounts stay
          visible. This is for the other case — the company asking us to stop using their
          material. It purges the sources and blocks re-fetching, and it is not reversible from
          this screen.
        </p>
      </Callout>

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <Field
          label="URL"
          optional
          hint="One page. Leave blank and give a domain to cover everything from it."
          error={urlProblem("careers_url", url)}
        >
          {({ id, describedBy, invalid }) => (
            <TextInput
              id={id}
              aria-describedby={describedBy}
              aria-invalid={invalid || undefined}
              inputMode="url"
              spellCheck={false}
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              placeholder="https://acme.com/careers"
              className="font-mono text-xs"
            />
          )}
        </Field>
        <Field label="Domain" optional error={urlProblem("official_domain", domain)}>
          {({ id, invalid }) => (
            <TextInput
              id={id}
              aria-invalid={invalid || undefined}
              spellCheck={false}
              value={domain}
              onChange={(event) => setDomain(event.target.value)}
              placeholder="acme.com"
              className="font-mono text-xs"
            />
          )}
        </Field>
        <Field label="Who asked" hint="Recorded against the request.">
          {({ id, describedBy }) => (
            <TextInput
              id={id}
              aria-describedby={describedBy}
              value={requester}
              onChange={(event) => setRequester(event.target.value)}
              placeholder="careers@acme.com"
            />
          )}
        </Field>
        <Field label="Reason">
          {({ id }) => (
            <TextInput
              id={id}
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              placeholder="Asked us to stop using their careers copy."
            />
          )}
        </Field>
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-2">
        {confirming ? (
          <>
            <Btn
              variant="danger"
              icon="shield"
              disabled={takedown.isPending}
              onClick={() => {
                setConfirming(false);
                takedown.mutate({
                  company_id: companyId || null,
                  url: url.trim(),
                  domain: domain.trim(),
                  requester: requester.trim(),
                  reason: reason.trim(),
                  action_now: true,
                });
              }}
            >
              Yes, purge and block re-fetching
            </Btn>
            <Btn variant="ghost" onClick={() => setConfirming(false)}>
              Cancel
            </Btn>
          </>
        ) : (
          <Btn
            variant="secondary"
            icon="shield"
            disabled={!targeted || takedown.isPending}
            onClick={() => setConfirming(true)}
          >
            {takedown.isPending ? "Honouring…" : "Honour this request"}
          </Btn>
        )}
        {!targeted && <span className="provenance">a URL or a domain is required</span>}
      </div>

      <div aria-live="polite" className="mt-4">
        {takedown.data && (
          <Callout
            tone="positive"
            icon="checkCircle"
            title={`Honoured — ${takedown.data.sources_purged} source${
              takedown.data.sources_purged === 1 ? "" : "s"
            } purged.`}
          >
            <p className="mt-0.5">
              {takedown.data.blocks_refetch
                ? "Re-fetching is blocked, so the next crawl will not undo this."
                : "Re-fetching is NOT blocked — the next crawl may restore it."}
            </p>
            <p className="provenance mt-1.5">
              recorded {relativeDays(takedown.data.received_at)} · request{" "}
              {takedown.data.id.slice(0, 8)}
            </p>
          </Callout>
        )}
        {takedown.isError && (
          <Callout tone="contested" title="Nothing was purged.">
            <p className="mt-0.5">The request did not save, so the SLA clock has not started.</p>
          </Callout>
        )}
      </div>
    </Section>
  );
}
