/**
 * M15 — Company Guider · API client.
 *
 * Spec: plan_in_depth/M15_Company_Guider.md §7 (API surface)
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "@ai/core";
import type {
  ClaimReport,
  Company,
  CompanyPage,
  DependencyStatus,
  DriveVariant,
  ModelCall,
  QueuedSubmission,
  StoredSubmission,
  Takedown,
  TakedownIn,
  ExperienceSubmissionIn,
  FetchLogRow,
  HandoffResponse,
  IngestReport,
  OfficialSources,
  RenderedExperience,
  ReportReason,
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
  handoff: (id: string, kind: string) => ["m15", "handoff", id, kind] as const,
  variants: (id: string) => ["m15", "variants", id] as const,
  mine: (candidateId: string) => ["m15", "submissions", "mine", candidateId] as const,
  queue: () => ["m15", "submissions", "queue"] as const,
  claimReports: (includeReviewed: boolean) =>
    ["m15", "claim-reports", includeReviewed] as const,
  deps: () => ["m15", "deps"] as const,
  modelCalls: (limit: number) => ["m15", "model-calls", limit] as const,
};

/**
 * `api` has get/post/del; DELETE here needs no body and returns 204, which
 * core's `del` already handles. Declared next to the others so the four verbs
 * this module uses are visible in one place.
 */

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

/* ------------------------------------------------------------------ */
/*  The correction path (FR-15.14) and the handoffs (FR-15.12)         */
/* ------------------------------------------------------------------ */

/**
 * "Something wrong?"
 *
 * Note what is NOT invalidated: the company page. Filing a report does not
 * move the claim — it queues a human — so refetching the page would show the
 * student an unchanged screen and teach them the button did nothing. The
 * confirmation lives in the dialog instead, and says what will happen next.
 */
export function useReportClaim() {
  return useMutation({
    mutationFn: ({
      claimId,
      reason,
      note,
      candidateId,
    }: {
      claimId: string;
      reason: ReportReason;
      note?: string;
      candidateId?: string | null;
    }) =>
      api.post<ClaimReport>(`/v1/claims/${claimId}/report`, {
        reason,
        note: note ?? "",
        candidate_id: candidateId ?? null,
      }),
  });
}

/**
 * Ask the backend what another module would need to continue from here.
 *
 * A query rather than a mutation despite the POST: it writes nothing, and the
 * page wants it on load so the CTA can say whether the target is running
 * before the student clicks it rather than after.
 */
export function useHandoff(
  companyId: string | undefined,
  kind: "mock" | "prep_plan" | "drill",
  options: { candidateId?: string | null; days?: number } = {},
) {
  const path = { mock: "mock", prep_plan: "prep-plan", drill: "drill" }[kind];
  return useQuery({
    queryKey: m15Keys.handoff(companyId ?? "", kind),
    enabled: Boolean(companyId),
    retry: false,
    queryFn: () =>
      api.post<HandoffResponse>(`/v1/companies/${companyId}/${path}`, {
        for_candidate: options.candidateId ?? null,
        days: options.days ?? null,
      }),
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

/* ------------------------------------------------------------------ */
/*  What the student gave, and taking it back                          */
/* ------------------------------------------------------------------ */

/**
 * The submissions this browser has contributed.
 *
 * The backend's own docblock puts it best: *"The corpus asks students to give
 * before it gives back, so it owes them a view of what they gave — and a
 * deletion they can find without support."* Both endpoints have existed since
 * the module was written; neither had a caller, so the debt was owed and never
 * paid.
 */
export function useMySubmissions(candidateId: string | undefined) {
  return useQuery({
    queryKey: m15Keys.mine(candidateId ?? ""),
    enabled: Boolean(candidateId),
    queryFn: () =>
      api.get<StoredSubmission[]>(
        `/v1/submissions/mine?candidate_id=${encodeURIComponent(candidateId!)}`,
      ),
  });
}

/**
 * Withdraw a submission.
 *
 * A SOFT delete on the server, and the difference matters enough to say on the
 * screen: the row is retained, but every claim it supported is re-verified
 * without it, so a fact that rested on two reports can drop from confirmed back
 * to reported (EC-15.13). Withdrawing is not "undo" — it changes what other
 * students see.
 */
export function useDeleteSubmission(candidateId: string | undefined) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (submissionId: string) => api.del<void>(`/v1/submissions/${submissionId}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: m15Keys.mine(candidateId ?? "") });
      // Any company page cached in this session may now show different
      // verification states, so none of them can be trusted.
      qc.invalidateQueries({ queryKey: ["m15", "page"] });
    },
  });
}

/* ------------------------------------------------------------------ */
/*  The reviewer surface                                               */
/* ------------------------------------------------------------------ */

/**
 * Submissions held for a human decision (§6.7).
 *
 * This is the endpoint behind the sentence the submission form shows a student
 * when their report is flagged — "a person will read this one first" — and the
 * one behind "a person will look at this" in the report-a-claim dialog. Both
 * strings shipped while this had no caller anywhere in the app, which made them
 * promises the product could not keep.
 */
export function useReviewQueue(enabled = true) {
  return useQuery({
    queryKey: m15Keys.queue(),
    enabled,
    queryFn: () => api.get<QueuedSubmission[]>("/v1/submissions/queue"),
  });
}

export function useReviewSubmission() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      submissionId,
      accepted,
      note,
    }: {
      submissionId: string;
      accepted: boolean;
      note: string;
    }) =>
      api.post<StoredSubmission | null>(`/v1/submissions/${submissionId}/review`, {
        accepted,
        note,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: m15Keys.queue() });
      // Rejecting withdraws the evidence and re-verifies every claim it
      // supported, so cached pages are stale by definition.
      qc.invalidateQueries({ queryKey: ["m15", "page"] });
    },
  });
}

/**
 * Reported claims awaiting a decision (FR-15.14).
 *
 * `include_reviewed` exists so a reviewer can audit what was already decided,
 * which is the difference between a queue and a log.
 */
export function useClaimReports(includeReviewed = false, enabled = true) {
  return useQuery({
    queryKey: m15Keys.claimReports(includeReviewed),
    enabled,
    queryFn: () =>
      api.get<ClaimReport[]>(`/v1/admin/claim-reports?include_reviewed=${includeReviewed}`),
  });
}

/**
 * Close a report.
 *
 * Upholding marks the claim CONTESTED, never deleted — the page then shows
 * both accounts with their counts, which is what §6.4 does with every
 * disagreement. Removal is the takedown path and a different decision, so the
 * UI must not offer them as two flavours of the same button.
 */
export function useResolveClaimReport() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      reportId,
      upheld,
      resolution,
      reviewedBy,
    }: {
      reportId: string;
      upheld: boolean;
      resolution: string;
      reviewedBy: string;
    }) =>
      api.post<ClaimReport>(`/v1/admin/claim-reports/${reportId}/resolve`, {
        upheld,
        resolution,
        reviewed_by: reviewedBy,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["m15", "claim-reports"] });
      qc.invalidateQueries({ queryKey: ["m15", "page"] });
    },
  });
}

/* ------------------------------------------------------------------ */
/*  Drive variants, and operations                                     */
/* ------------------------------------------------------------------ */

/**
 * TCS NQT and TCS Digital are different drives at the same company.
 *
 * §3.2.2 calls the identity chain Company -> DriveVariant -> Drive the one
 * modelling mistake that is not cheaply undoable, and the backend has carried
 * variants since the first commit. The UI never showed them, so a student
 * reading "the process" had no way to know which drive it described.
 */
export function useDriveVariants(companyId: string | undefined) {
  return useQuery({
    queryKey: m15Keys.variants(companyId ?? ""),
    enabled: Boolean(companyId),
    queryFn: () => api.get<DriveVariant[]>(`/v1/companies/${companyId}/variants`),
  });
}

/** Force a reassemble. The page is cached; this is how a curator sees a fix. */
export function useRefreshPage(companyId: string | undefined) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<CompanyPage>(`/v1/companies/${companyId}/page/refresh`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["m15", "page", companyId] }),
  });
}

/**
 * Upstream module health.
 *
 * The company page already carries `degraded`, which is what a STUDENT needs —
 * the name of the feature that is off, in words. This is the other half: which
 * module, which URL, checked when. It belongs on an ops screen and nowhere near
 * a student.
 */
/**
 * `/v1/deps` as M15 answers it: a bare list.
 *
 * Every module serves that path, and only the shell's dev server routes it to
 * the screen asking. Where that routing is missing (the production build),
 * another module's `{module, dependencies}` arrives, and the page's loop over
 * it throws (Deployment_Analysis e2e, 2026-12-05: M02's and M06's screens went
 * blank so). An answer that is not M15's reads as no rows, never as a crash
 * and never as another module's list.
 */
export function asOwnDeps(payload: unknown): DependencyStatus[] {
  if (Array.isArray(payload)) return payload as DependencyStatus[];
  if (payload && typeof payload === "object" && (payload as { module?: unknown }).module === "M15") {
    const list = (payload as { dependencies?: unknown }).dependencies;
    return Array.isArray(list) ? (list as DependencyStatus[]) : [];
  }
  return [];
}

export function useDeps(enabled = true) {
  return useQuery({
    queryKey: m15Keys.deps(),
    enabled,
    queryFn: async () => asOwnDeps(await api.get<unknown>("/v1/deps")),
    refetchInterval: 30_000,
  });
}

/**
 * What generation has cost, per call (§11).
 *
 * The module generates exactly one thing a student reads — the talking-point
 * angle — and Rule 3 says every number can be traced to a thing they said or
 * did. This is the other half of that: what the model was asked, what it cost,
 * and whether the prompt cache is still working. `cached_in` is the field that
 * matters, because a cache that stops working fails silently by design of the
 * API and the only symptom is the bill.
 */
export function useModelCalls(limit = 50, enabled = true) {
  return useQuery({
    queryKey: m15Keys.modelCalls(limit),
    enabled,
    queryFn: () => api.get<ModelCall[]>(`/v1/admin/model-calls?limit=${limit}`),
  });
}

/**
 * Record a correction or removal request (§6.8).
 *
 * The spec publishes a seven-day SLA, and the backend stores the request, the
 * action and the gap between them precisely so the promise is queryable rather
 * than asserted. It had no UI, which meant the only way to honour a company's
 * removal request was to POST it by hand.
 *
 * `blocks_refetch` is the part that makes it real: deleting the rows alone
 * would be undone by the next nightly crawl.
 */
export function useCreateTakedown() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: TakedownIn) => api.post<Takedown>("/v1/admin/takedown", payload),
    onSuccess: () => {
      // Purging sources changes what the page can say.
      qc.invalidateQueries({ queryKey: ["m15", "page"] });
      qc.invalidateQueries({ queryKey: ["m15", "fetch-log"] });
    },
  });
}
