/**
 * Recently opened companies.
 *
 * ── Two bugs this file exists to fix ────────────────────────────────────────
 * This logic lived inside `CompanySearchPage`, and the derivation was:
 *
 *     const recent = data.filter((c) => recentIds.includes(c.id));
 *
 * Both halves are wrong. `data` is the CURRENT search result, so "Recently
 * opened" silently emptied itself the moment the student typed a character —
 * the one moment they are most likely to be looking for a company they had
 * open five minutes ago. And `filter` preserves the order of `data`, not of
 * `recentIds`, so the list was sorted alphabetically by whatever the server
 * returned rather than by recency, which is the only thing the word "recently"
 * promises.
 *
 * The list also has to survive the home page needing it, which is what moved
 * it out of a component in the first place.
 */

import { useMemo } from "react";

import { useCompanySearch } from "../api";
import type { Company } from "../types";

const KEY = "m15.recent-companies";
const LIMIT = 6;

export function readRecent(): string[] {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    // A hand-edited or half-written value must not take the page down with it.
    return Array.isArray(raw) ? raw.filter((x): x is string => typeof x === "string") : [];
  } catch {
    return [];
  }
}

export function rememberCompany(id: string) {
  try {
    const next = [id, ...readRecent().filter((x) => x !== id)].slice(0, LIMIT);
    localStorage.setItem(KEY, JSON.stringify(next));
  } catch {
    /* private mode: the visit still worked, it just is not remembered */
  }
}

/**
 * The recent companies, in recency order, resolved against the full list.
 *
 * Queries with an EMPTY string on purpose — the full company list, cached by
 * react-query under its own key — so what is shown does not depend on what the
 * student happens to be typing. Ids no longer in the corpus fall out silently:
 * a company the placement cell removed should stop appearing, not render as a
 * dead row.
 */
export function useRecentCompanies(): { companies: Company[]; isLoading: boolean } {
  const { data, isLoading } = useCompanySearch("");
  // Read once per mount rather than on every render: the list only changes on
  // navigation, and re-reading localStorage in a render body would make the
  // memo below meaningless.
  const ids = useMemo(readRecent, []);

  const companies = useMemo(() => {
    if (!data) return [];
    const byId = new Map(data.map((company) => [company.id, company]));
    return ids.map((id) => byId.get(id)).filter((company): company is Company => Boolean(company));
  }, [data, ids]);

  return { companies, isLoading };
}
