import { useState } from "react";
import { Link } from "react-router-dom";

import { EmptyState, ErrorNote, Layout, Spinner, reportCount } from "@ai/core";
import { useCompanySearch } from "../api";
import { M15_NAV } from "../nav";

export function CompanySearchPage() {
  const [q, setQ] = useState("");
  const { data, isLoading, error, refetch } = useCompanySearch(q);

  return (
    <Layout nav={M15_NAV} moduleLabel="M15 · Company Guider">
      <div className="mx-auto max-w-2xl">
        <p className="eyebrow">Company Guider</p>
        <h1 className="mt-1 text-2xl font-semibold text-ink">
          What does this company actually ask?
        </h1>
        <p className="mt-2 text-ink-soft">
          Round structure, real questions and cutoffs — assembled from your
          seniors' post-drive reports. Every fact shows its source and its date.
        </p>

        <div className="mt-6">
          <label htmlFor="company-q" className="sr-only">
            Company name
          </label>
          <div className="relative">
            <span
              aria-hidden
              className="pointer-events-none absolute top-1/2 left-4 -translate-y-1/2 text-ink-faint"
            >
              ⌕
            </span>
            <input
              id="company-q"
              type="search"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Zoho, TCS, Fidelity…"
              autoComplete="off"
              autoFocus
              className="w-full rounded-xl border border-line bg-surface py-3 pr-4 pl-10 text-ink shadow-card transition-colors placeholder:text-ink-faint hover:border-line-strong focus:border-brand"
            />
          </div>
          <p className="mt-2 text-xs text-ink-faint">
            Search by name or any alias — “TCS”, “Tata Consultancy” and “NQT”
            all find the same company.
          </p>
        </div>

        {isLoading && <Spinner label="Searching companies…" />}

        {error && (
          <div className="mt-6">
            <ErrorNote
              message="We couldn't reach the server."
              detail="Is the backend running on port 8115?  start.bat"
              onRetry={() => refetch()}
            />
          </div>
        )}

        {data && data.length === 0 && (
          <div className="mt-6">
            <EmptyState title={`No company matches “${q}”`}>
              <p>
                We only hold companies that have visited your campus, or that
                the placement cell has added. Ask them to add it.
              </p>
            </EmptyState>
          </div>
        )}

        {data && data.length > 0 && (
          <>
            <p className="mt-8 mb-2 text-xs text-ink-faint">
              {reportCount(data.length).replace("report", "company").replace("companys", "companies")}
            </p>
            <ul className="space-y-2">
              {data.map((c) => (
                <li key={c.id}>
                  <Link
                    to={`/companies/${c.id}`}
                    className="group flex items-center gap-4 rounded-xl border border-line bg-surface p-4 shadow-card transition-colors hover:border-brand-line hover:bg-brand-soft/40"
                  >
                    <span
                      aria-hidden
                      className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-surface-sunken text-sm font-semibold text-ink-soft"
                    >
                      {c.canonical_name.slice(0, 2).toUpperCase()}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block font-medium text-ink">
                        {c.canonical_name}
                      </span>
                      <span className="block truncate text-sm text-ink-soft">
                        {[c.sector, c.hq, c.size_band].filter(Boolean).join(" · ")}
                      </span>
                      {c.aliases.length > 0 && (
                        <span className="mt-1 block truncate text-xs text-ink-faint">
                          also {c.aliases.join(", ")}
                        </span>
                      )}
                    </span>
                    <span
                      aria-hidden
                      className="shrink-0 text-ink-faint transition-transform group-hover:translate-x-0.5 group-hover:text-brand"
                    >
                      →
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </Layout>
  );
}
