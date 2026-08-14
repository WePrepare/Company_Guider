/**
 * Curated official sources (§6.8, build order day 9).
 *
 * Five URLs, recorded once by a human, about five minutes per company. It is
 * the highest-certainty work in the module — no students, no corpus, no model —
 * and it is what stops a new company page from being blank (AC-15.15).
 *
 * This screen exists to make the compliance VISIBLE rather than buried in a
 * log. robots.txt, the rate limit, the daily quota, the excerpt cap and the
 * validation result are all things we promise companies whose pages we read,
 * and a promise you cannot see the state of is a promise nobody is keeping.
 */

import { useState } from "react";
import { useParams } from "react-router-dom";

import { relativeDays } from "@ai/core";
import {
  type OfficialSourcesIn,
  useCompanyPage,
  useFetchLog,
  useFetchOfficial,
  useOfficialSources,
  useSaveOfficialSources,
} from "../api";
import type { CompanyPage } from "../types";
import { Btn, Empty, Panel, Section } from "../ui/primitives";
import { CompanyShell, CompanyShellFallback } from "./CompanyShell";

const FIELDS = [
  ["official_domain", "Official domain", "acme.com"],
  ["careers_url", "Careers", "https://acme.com/careers"],
  ["engineering_blog_url", "Engineering blog", "https://acme.com/blog"],
  ["newsroom_url", "Newsroom", "https://acme.com/news"],
  ["life_at_url", "Life at", "https://acme.com/life"],
] as const;

export function OfficialSourcesPage() {
  const { companyId } = useParams<{ companyId: string }>();
  const page = useCompanyPage(companyId);
  const sources = useOfficialSources(companyId);
  const save = useSaveOfficialSources(companyId ?? "");
  const fetchNow = useFetchOfficial(companyId ?? "");
  const log = useFetchLog(sources.data?.official_domain);
  const [draft, setDraft] = useState<Partial<OfficialSourcesIn> | null>(null);

  if (page.isLoading || page.error || !page.data) {
    return <CompanyShellFallback isLoading={page.isLoading} onRetry={() => page.refetch()} />;
  }

  const company: CompanyPage = page.data;
  const current = draft ?? sources.data ?? {};

  return (
    <CompanyShell page={company}>
      <header>
        <p className="rule-label">{company.company_name}</p>
        <h1 className="mt-1.5 text-title font-semibold text-ink">Official sources</h1>
        <p className="mt-2 max-w-2xl text-sm text-pretty text-ink-soft">
          Curated by hand, never discovered automatically. Company-name to domain resolution fails
          on acquisitions, regional sites, <code className="font-mono text-xs">.in</code> vs{" "}
          <code className="font-mono text-xs">.com</code> and the consulting arm versus the
          product arm — and every one of those failures produces a page confidently about the
          wrong company.
        </p>
      </header>

      <div className="mt-10 space-y-10">
        <Section
          title="The five URLs"
          meta={
            sources.data?.curated_at
              ? `curated ${relativeDays(sources.data.curated_at)}`
              : "not curated yet"
          }
        >
          <Panel className="divide-y divide-line">
            {FIELDS.map(([key, label, placeholder]) => (
              <label key={key} className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-center">
                <span className="w-40 shrink-0 text-sm font-medium text-ink">{label}</span>
                <input
                  value={(current as Record<string, string | null>)[key] ?? ""}
                  onChange={(event) =>
                    setDraft({ ...current, [key]: event.target.value } as OfficialSourcesIn)
                  }
                  placeholder={placeholder}
                  className="min-w-0 flex-1 rounded-md border border-line bg-surface px-2.5 py-1.5 font-mono text-xs text-ink outline-none focus:border-brand"
                />
              </label>
            ))}
          </Panel>

          <div className="mt-4 flex flex-wrap items-center gap-2">
            <Btn
              disabled={!draft || save.isPending}
              onClick={() => {
                save.mutate(current as OfficialSourcesIn, { onSuccess: () => setDraft(null) });
              }}
            >
              {save.isPending ? "Saving…" : "Save"}
            </Btn>
            <Btn
              variant="secondary"
              disabled={!sources.data?.official_domain || fetchNow.isPending}
              onClick={() => fetchNow.mutate()}
            >
              {fetchNow.isPending ? "Fetching…" : "Fetch now"}
            </Btn>
            <span className="provenance">
              robots.txt is checked before every request, always — including careers paths
            </span>
          </div>
        </Section>

        {fetchNow.data && (
          <Section title="Last run" meta={`${fetchNow.data.claims_written} claims written`}>
            <Panel className="divide-y divide-line">
              <div className="grid grid-cols-2 gap-4 px-4 py-3 sm:grid-cols-4">
                {(
                  [
                    ["pages fetched", `${fetchNow.data.urls_fetched}/${fetchNow.data.urls_attempted}`],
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
            <p className="provenance mt-2">
              Refusals are shown, not swallowed. A page blocked by robots.txt or a number the
              validator could not find is why a company looks thin — and you cannot fix what the
              screen hides.
            </p>
          </Section>
        )}

        <Section
          title="Request log"
          meta={sources.data?.official_domain ? sources.data.official_domain : undefined}
        >
          {log.data && log.data.length > 0 ? (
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
                <tbody className="divide-y divide-line">
                  {log.data.slice(0, 20).map((row) => (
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
                        <span
                          className={`rounded border px-1.5 py-0.5 text-[11px] ${
                            row.ok
                              ? "border-confirmed-line bg-confirmed-soft text-confirmed"
                              : "border-reported-line bg-reported-soft text-reported"
                          }`}
                        >
                          {row.ok ? "fetched" : row.reason || "refused"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Panel>
          ) : (
            <Empty title="Nothing fetched yet">
              <p>
                Every outbound request lands here, including the ones we refused to make — that is
                how “did we honour robots.txt and the rate limit” becomes a question you can
                answer.
              </p>
            </Empty>
          )}
        </Section>
      </div>
    </CompanyShell>
  );
}
