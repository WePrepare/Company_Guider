/**
 * Find the company (§8).
 *
 * The old version was a centred column with a search box and three identical
 * cards — the layout every generated UI converges on, and it wasted the one
 * thing this module has that nothing else does: it knows how much evidence it
 * holds on each company *before* you click. A student who taps a company with
 * no reports and finds an empty page learns the product is thin. Showing the
 * report count in the list means they never make that trip.
 *
 * That was the docblock, and the report count was not rendered in the row — the
 * page's stated reason for existing was not implemented, because the list
 * endpoint did not send the number. It sends it now (`CompanyListItem`), and
 * the row carries it as evidence rather than as decoration: "11 reports" for a
 * company that has them, and "nobody has reported this drive yet" for one that
 * does not, which is the more useful of the two messages.
 */

import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import {
  ApiError,
  PageHeader,
} from "@ai/core";
import { useCompanySearch } from "../api";
import { rememberCompany, useRecentCompanies } from "../lib/recent";
import { globalSections } from "../nav";
import type { Company } from "../types";
import { readable } from "../lib/labels";
import { AppShell } from "../ui/AppShell";
import { Icon } from "../ui/Icon";
import { Btn, Callout, Empty, Kbd, Panel, Pill, SkeletonRows } from "../ui/primitives";

// Re-exported: `rememberCompany` moved to `lib/recent` when the home page
// needed it too, and three call sites import it from here.
export { rememberCompany } from "../lib/recent";

function initials(name: string) {
  const words = name.split(/\s+/).filter(Boolean);
  return ((words[0]?.[0] ?? "") + (words[1]?.[0] ?? words[0]?.[1] ?? "")).toUpperCase();
}

function CompanyRow({ company }: { company: Company }) {
  const facts = [readable(company.sector), company.hq, company.size_band].filter(Boolean);
  const reports = company.report_count ?? 0;

  return (
    <li>
      <Link
        to={`/companies/${company.id}`}
        onClick={() => rememberCompany(company.id)}
        className="group flex items-center gap-4 border-b border-hairline px-1 py-3.5 transition-colors last:border-b-0 hover:bg-surface-sunken"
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
            <span className="mt-0.5 block truncate text-xs text-ink-faint">
              also {company.aliases.join(", ")}
            </span>
          )}
        </span>

        {/*
          The evidence, before the click. `confirmed` green only from three
          reports up, because that is the threshold the rest of the module uses
          to stop calling a drive "thin" — the colour has to mean the same thing
          here as it does on the page it leads to.
        */}
        <span className="hidden shrink-0 sm:block">
          {reports > 0 ? (
            <Pill tone={reports >= 3 ? "confirmed" : "reported"} icon="document">
              {reports} {reports === 1 ? "report" : "reports"}
            </Pill>
          ) : (
            <Pill tone="neutral">no reports yet</Pill>
          )}
        </span>

        <Icon
          name="arrowRight"
          size={16}
          className="shrink-0 text-ink-faint transition-transform duration-150 group-hover:translate-x-0.5 group-hover:text-brand"
        />
      </Link>
    </li>
  );
}

export function CompanySearchPage() {
  const [q, setQ] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const { data, isLoading, error, refetch } = useCompanySearch(q);
  const { companies: recent } = useRecentCompanies();

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const tag = document.activeElement?.tagName;
      if (event.key === "/" && tag !== "INPUT" && tag !== "TEXTAREA") {
        event.preventDefault();
        inputRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  /*
    Focus the search box on a laptop; do NOT on a phone.

    `autoFocus` on a `type="search"` input opens the on-screen keyboard the
    instant the page loads, which covers the bottom half of the results the page
    just rendered — and on a list screen the results are the point. Guarded on a
    pointer query rather than a width, because the thing that actually matters
    is whether focusing a field summons a keyboard over the content.
  */
  useEffect(() => {
    if (window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
      inputRef.current?.focus();
    }
  }, []);

  const notFound = error instanceof ApiError && error.status === 404;
  // Nothing is listed until the student types: the page answers a search, it
  // does not hand over a directory of everything we hold.
  const searching = q.trim().length > 0;

  return (
    <AppShell sections={globalSections()}>
      <PageHeader
        title="What does this company actually ask?"
        subtitle="Rounds, real questions and cutoffs, from your seniors' post-drive reports."
        how={
          <p>
            Every fact shows its source and its date, and anything we can't source, we don't show.
            Where reports disagree, you see both sides rather than an average.
          </p>
        }
      />

      <div className="mt-8 max-w-2xl">
        <label htmlFor="company-q" className="sr-only">
          Company name
        </label>
        <div className="relative">
          <Icon
            name="search"
            size={17}
            className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-ink-faint"
          />
          <input
            ref={inputRef}
            id="company-q"
            type="search"
            value={q}
            onChange={(event) => setQ(event.target.value)}
            placeholder="TCS, Infosys, Fidelity…"
            autoComplete="off"
            className="w-full rounded-md border border-line-strong bg-surface py-2.5 pr-14 pl-10 text-ink transition-[border-color,box-shadow] outline-none placeholder:text-ink-faint hover:border-ink-faint focus:border-brand focus:ring-2 focus:ring-brand/25"
          />
          <span className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2">
            <Kbd>/</Kbd>
          </span>
        </div>
        <p className="mt-2 text-xs text-ink-faint">
          Name or any alias — “TCS”, “Tata Consultancy” and “NQT” all find the same company.
        </p>
      </div>

      {searching && isLoading && (
        <div className="mt-10">
          <SkeletonRows rows={4} />
        </div>
      )}

      {error && (
        <div className="mt-10 max-w-2xl">
          <Callout
            tone="warn"
            title={notFound ? "That list isn't there." : "We couldn't reach the server."}
            action={
              <Btn variant="secondary" size="sm" icon="refresh" onClick={() => refetch()}>
                Try again
              </Btn>
            }
          >
            <p className="mt-1">
              {notFound
                ? "The company service answered, but without the list. Nothing you typed caused this."
                : "This is on our side. Nothing you typed caused it, and trying again in a moment usually works."}
            </p>
            {/* For whoever runs the project; a production build leaves it out. */}
            {import.meta.env.DEV && (
              <p className="provenance mt-2">
                running locally? the M15 API answers on port 8115 · start_company.bat
              </p>
            )}
          </Callout>
        </div>
      )}

      {searching && data && data.length === 0 && (
        <div className="mt-10">
          <Empty title={`No company matches “${q}”`} icon="search">
            <p>
              We only hold companies that have visited your campus, or that the placement cell
              has added. Ask them to add it — that is a five-minute job, not a feature request.
            </p>
          </Empty>
        </div>
      )}

      {/* Somewhere to start before typing (2026-12-10): the companies seniors reported on most, from the same list a
          search reads. It used to open on one sentence under an empty box. */}
      {!searching && recent.length === 0 && data && data.length > 0 && (
        <section className="mt-10">
          <div className="flex items-baseline justify-between border-b border-line pb-2">
            {/* The claim needs reports behind it: with none yet, it sat above eight rows of "no reports yet". */}
            <p className="rule-label">
              {data.some((company) => (company.report_count ?? 0) > 0) ? "Most reported by your seniors" : "Companies to start with"}
            </p>
            <p className="text-xs text-ink-faint">or type any name above</p>
          </div>
          <Panel className="mt-2.5 px-3.5">
            <ul>
              {data.slice(0, 8).map((company) => (
                <CompanyRow key={company.id} company={company} />
              ))}
            </ul>
          </Panel>
        </section>
      )}
      {!searching && recent.length === 0 && (!data || data.length === 0) && (
        <p className="mt-10 max-w-2xl text-sm text-ink-soft">
          Start typing a company name and its page will come up here.
        </p>
      )}

      {data && data.length > 0 && (
        <>
          {/*
            Shown whenever there ARE recents, not only when the box is empty.
            The old condition was `!q && recent.length > 0` over a list derived
            from the current result set, so this section vanished on the first
            keystroke — precisely when a student hunting for a company they had
            open yesterday would want it.
          */}
          {recent.length > 0 && (
            <section className="mt-10">
              <div className="flex items-baseline justify-between border-b border-line pb-2">
                <p className="rule-label">Recently opened</p>
                <p className="provenance">yours, on this device only</p>
              </div>
              <Panel className="mt-2.5 px-3.5">
                <ul>
                  {recent.map((company) => (
                    <CompanyRow key={company.id} company={company} />
                  ))}
                </ul>
              </Panel>
            </section>
          )}

          {searching && (
          <section className="mt-10">
            <div className="flex items-baseline justify-between border-b border-line pb-2">
              <p className="rule-label">Matches</p>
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
          )}
        </>
      )}
    </AppShell>
  );
}
