/**
 * M15 — Company Guider · API client.
 *
 * Spec: plan_in_depth/M15_Company_Guider.md §7 (API surface)
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@ai/core";
import type {
  Company,
  CompanyPage,
  ExperienceSubmissionIn,
  FetchLogRow,
  IngestReport,
  OfficialSources,
  RenderedExperience,
  SubmissionAccepted,
} from "./types";

export type OfficialSourcesIn = Omit<
  OfficialSources,
  "company_id" | "curated_at" | "robots_last_checked_at"
>;

/**
 * `@ai/core`'s client has get/post/del but no put, and curation is a genuine
 * upsert. Module-local rather than a core bump: one verb used by one admin
 * screen is not a platform contract, and the provenance components are the
 * only thing in core worth versioning over.
 */
async function putJson<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(path, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw new Error(`PUT ${path} failed: ${response.status} ${await response.text()}`);
  }
  return (await response.json()) as T;
}

export const m15Keys = {
  search: (q: string) => ["m15", "companies", q] as const,
  page: (id: string, candidate?: string) => ["m15", "page", id, candidate ?? null] as const,
  official: (id: string) => ["m15", "official", id] as const,
  fetchLog: (domain: string) => ["m15", "fetch-log", domain] as const,
};

export function useCompanySearch(q: string) {
  return useQuery({
    queryKey: m15Keys.search(q),
    queryFn: () => api.get<Company[]>(`/v1/companies?q=${encodeURIComponent(q)}`),
  });
}

export function useCompanyPage(companyId: string | undefined, candidateId?: string) {
  return useQuery({
    queryKey: m15Keys.page(companyId ?? "", candidateId),
    enabled: Boolean(companyId),
    queryFn: () => {
      const params = new URLSearchParams();
      if (candidateId) params.set("for_candidate", candidateId);
      const qs = params.toString();
      return api.get<CompanyPage>(`/v1/companies/${companyId}/page${qs ? `?${qs}` : ""}`);
    },
  });
}

export function useSubmitExperience(companyId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: ExperienceSubmissionIn) =>
      api.post<SubmissionAccepted>("/v1/submissions", payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["m15", "page", companyId] });
    },
  });
}

/* ------------------------------------------------------------------ */
/*  Admin / curation (§6.8)                                            */
/* ------------------------------------------------------------------ */

export function useOfficialSources(companyId: string | undefined) {
  return useQuery({
    queryKey: m15Keys.official(companyId ?? ""),
    enabled: Boolean(companyId),
    queryFn: () => api.get<OfficialSources | null>(`/v1/admin/companies/${companyId}/official`),
  });
}

export function useSaveOfficialSources(companyId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: OfficialSourcesIn) =>
      putJson<OfficialSources>(`/v1/admin/companies/${companyId}/official`, payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: m15Keys.official(companyId) });
    },
  });
}

export function useFetchOfficial(companyId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () =>
      api.post<IngestReport>(`/v1/admin/companies/${companyId}/official/fetch`, {}),
    onSuccess: () => {
      // A fetch writes claims, so the page it feeds is now out of date.
      qc.invalidateQueries({ queryKey: ["m15", "page", companyId] });
      qc.invalidateQueries({ queryKey: ["m15", "fetch-log"] });
    },
  });
}

export function useFetchLog(domain: string | undefined) {
  return useQuery({
    queryKey: m15Keys.fetchLog(domain ?? ""),
    enabled: Boolean(domain),
    queryFn: () =>
      api.get<FetchLogRow[]>(`/v1/admin/fetch-log?domain=${encodeURIComponent(domain ?? "")}`),
  });
}

export function useMarkHelpful(companyId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ submissionId, candidateId }: { submissionId: string; candidateId: string }) =>
      api.post<RenderedExperience>(`/v1/experiences/${submissionId}/helpful`, {
        candidate_id: candidateId,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["m15", "page", companyId] });
    },
  });
}
