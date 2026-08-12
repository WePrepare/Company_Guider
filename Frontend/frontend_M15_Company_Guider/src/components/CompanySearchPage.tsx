import { useState } from "react";
import { Link } from "react-router-dom";

import { ErrorNote, Layout, Spinner } from "@ai/core";
import { useCompanySearch } from "../api";

export function CompanySearchPage() {
  const [q, setQ] = useState("");
  const { data, isLoading, error, refetch } = useCompanySearch(q);

  return (
    <Layout>
      <h1 className="text-xl font-semibold text-ink">Find a company</h1>
      <p className="mt-1 text-sm text-ink-soft">
        Search by name or any alias — “TCS”, “Tata Consultancy”, “NQT” all work.
      </p>

      <label htmlFor="company-q" className="sr-only">
        Company name
      </label>
      <input
        id="company-q"
        type="search"
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Zoho, TCS, Fidelity…"
        autoComplete="off"
        className="mt-3 w-full rounded-lg border border-line bg-surface-raised px-3 py-2 text-ink placeholder:text-ink-faint"
      />

      {isLoading && <Spinner label="Searching companies…" />}
      {error && (
        <div className="mt-4">
          <ErrorNote
            message="Could not reach the server. Is the backend running on port 8000?"
            onRetry={() => refetch()}
          />
        </div>
      )}

      {data && data.length === 0 && (
        <div className="mt-6 rounded-lg border border-dashed border-line p-6 text-center">
          <p className="font-medium text-ink">No company matches “{q}”.</p>
          <p className="mt-1 text-sm text-ink-soft">
            We only hold companies that have visited your campus, or that the
            placement cell has added. Ask them to add it.
          </p>
        </div>
      )}

      {data && data.length > 0 && (
        <ul className="mt-4 space-y-2">
          {data.map((c) => (
            <li key={c.id}>
              <Link
                to={`/companies/${c.id}`}
                className="block rounded-lg border border-line bg-surface-raised p-3 hover:border-brand"
              >
                <p className="font-medium text-ink">{c.canonical_name}</p>
                <p className="text-sm text-ink-soft">
                  {[c.sector, c.hq, c.size_band].filter(Boolean).join(" · ")}
                </p>
                {c.aliases.length > 0 && (
                  <p className="mt-1 text-xs text-ink-faint">
                    also known as {c.aliases.join(", ")}
                  </p>
                )}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Layout>
  );
}
