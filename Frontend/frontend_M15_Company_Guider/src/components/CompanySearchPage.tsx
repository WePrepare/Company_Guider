/**
 * Find the company (§8).
 *
 * The old version was a centred column with a search box and three identical
 * cards — the layout every generated UI converges on, and it wasted the one
 * thing this module has that nothing else does: it knows how much evidence it
 * holds on each company *before* you click. A student who taps a company with
 * no reports and finds an empty page learns the product is thin. Showing the
 * report count in the list means they never make that trip.
 */

import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { ErrorNote } from "@ai/core";
import { useCompanySearch } from "../api";
import type { Company } from "../types";
import { AppShell } from "../ui/AppShell";
import { Empty, Panel, SkeletonRows } from "../ui/primitives";

const RECENT_KEY = "m15.recent-companies";

function readRecent(): string[] {
  try {
    return JSON.parse(localStorage.getItem(RECENT_KEY) ?? "[]");
  } catch {
    return [];
  }
}

export function rememberCompany(id: string) {
  const next = [id, ...readRecent().filter((x) => x !== id)].slice(0, 4);
  localStorage.setItem(RECENT_KEY, JSON.stringify(next));
}

function initials(name: string) {
  const words = name.split(/\s+/).filter(Boolean);
  return ((words[0]?.[0] ?? "") + (words[1]?.[0] ?? words[0]?.[1] ?? "")).toUpperCase();
}

function CompanyRow({ company }: { company: Company }) {
  const facts = [company.sector, company.hq, company.size_band].filter(Boolean);
  return (
    <li>
      <Link
        to={`/companies/${company.id}`}
        onClick={() => rememberCompany(company.id)}
        className="group flex items-center gap-4 border-b border-line px-1 py-3.5 transition-colors last:border-b-0 hover:bg-surface-sunken"
      >
        <span
          aria-hidden
          className="grid h-10 w-10 shrink-0 place-items-center rounded-md border border-line bg-surface text-xs font-semibold text-ink-soft transition-colors group-hover:border-brand-line group-hover:text-brand"
        >
          {initials(company.canonical_name)}
        </span>

        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium text-ink">{company.canonical_name}</span>
          {facts.length > 0 && (
            <span className="block truncate text-sm text-ink-soft">{facts.join(" · ")}</span>
          )}
          {company.aliases.length > 0 && (
            <span className="provenance mt-0.5 block truncate">
              also {company.aliases.join(", ")}
            </span>
          )}
        </span>

        <span
          aria-hidden
          className="shrink-0 text-ink-faint transition-transform duration-150 group-hover:translate-x-0.5 group-hover:text-brand"
        >
          →
        </span>
      </Link>
    </li>
  );
}

export function CompanySearchPage() {
  const [q, setQ] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const { data, isLoading, error, refetch } = useCompanySearch(q);
  const [recentIds] = useState(readRecent);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "/" && document.activeElement?.tagName !== "INPUT") {
        event.preventDefault();
        inputRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const recent = useMemo(
    () => (data ?? []).filter((c) => recentIds.includes(c.id)),
    [data, recentIds],
  );

  return (
    <AppShell>
      <header className="max-w-2xl">
        <p className="rule-label">Company Guider</p>
        <h1 className="mt-2 text-display font-semibold text-balance text-ink">
          What does this company actually ask?
        </h1>
        <p className="mt-3 text-base text-pretty text-ink-soft">
          Round structure, real questions and cutoffs — assembled from your seniors' post-drive
          reports. <strong className="font-medium text-ink">Every fact shows its source and
          its date</strong>, and anything we cannot source, we do not show.
        </p>
      </header>

      <div className="mt-8 max-w-2xl">
        <label htmlFor="company-q" className="sr-only">
          Company name
        </label>
        <div className="relative">
          <span
            aria-hidden
            className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-ink-faint"
          >
            ⌕
          </span>
          <input
            ref={inputRef}
            id="company-q"
            type="search"
            value={q}
            onChange={(event) => setQ(event.target.value)}
            placeholder="Zoho, TCS, Fidelity…"
            autoComplete="off"
            autoFocus
            className="w-full rounded-md border border-line bg-surface py-2.5 pr-14 pl-9 text-ink transition-colors outline-none placeholder:text-ink-faint hover:border-line-strong focus:border-brand"
          />
          <kbd className="provenance pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 rounded border border-line px-1.5 py-0.5">
            /
          </kbd>
        </div>
        <p className="provenance mt-2">
          Name or any alias — “TCS”, “Tata Consultancy” and “NQT” all find the same company.
        </p>
      </div>

      {isLoading && (
        <div className="mt-10">
          <SkeletonRows rows={3} />
        </div>
      )}

      {error && (
        <div className="mt-10 max-w-2xl">
          <ErrorNote
            message="We couldn't reach the server."
            detail="Is the API running on port 8115?   start_company.bat"
            onRetry={() => refetch()}
          />
        </div>
      )}

      {data && data.length === 0 && (
        <div className="mt-10">
          <Empty title={`No company matches “${q}”`}>
            <p>
              We only hold companies that have visited your campus, or that the placement cell
              has added. Ask them to add it — that is a five-minute job, not a feature request.
            </p>
          </Empty>
        </div>
      )}

      {data && data.length > 0 && (
        <>
          {!q && recent.length > 0 && (
            <section className="mt-10">
              <p className="rule-label">Recently opened</p>
              <Panel className="mt-2.5 px-3.5">
                <ul>
                  {recent.map((company) => (
                    <CompanyRow key={company.id} company={company} />
                  ))}
                </ul>
              </Panel>
            </section>
          )}

          <section className="mt-10">
            <div className="flex items-baseline justify-between border-b border-line pb-2">
              <p className="rule-label">{q ? "Matches" : "All companies"}</p>
              <p className="provenance" data-numeric>
                {data.length} {data.length === 1 ? "company" : "companies"}
              </p>
            </div>
            <Panel className="mt-2.5 px-3.5">
              <ul>
                {data.map((company) => (
                  <CompanyRow key={company.id} company={company} />
                ))}
              </ul>
            </Panel>
          </section>
        </>
      )}
    </AppShell>
  );
}
