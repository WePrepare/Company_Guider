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
  RenderedExperience,
  SubmissionAccepted,
} from "./types";

export const m15Keys = {
  search: (q: string) => ["m15", "companies", q] as const,
  page: (id: string, candidate?: string) => ["m15", "page", id, candidate ?? null] as const,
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
