/**
 * M15 — Company Guider · API types.
 *
 * Mirrors backend/modules/M15_Company_Guider/models.py. Keep them in step; the
 * backend's OpenAPI schema at /openapi.json is the arbiter.
 */

import type { DegradedFeature, RenderedClaim } from "@ai/core";

export type { DegradedFeature, RenderedClaim };

export type BlockKind =
  | "products"
  | "tech_stack"
  | "recent_work"
  | "locations"
  | "growth"
  | "process"
  | "technical"
  | "questions_tech"
  | "questions_hr"
  | "tips"
  | "culture"
  | "eligibility"
  | "compensation";

export type DataSufficiency = "rich" | "adequate" | "thin" | "none";

export type Outcome =
  | "selected"
  | "rejected_r1"
  | "rejected_r2"
  | "rejected_r3"
  | "rejected_hr"
  | "withdrew"
  | "result_pending";

export type RoundKind =
  | "online_test"
  | "written_test"
  | "coding"
  | "technical"
  | "hr"
  | "gd"
  | "managerial"
  | "aptitude";

/**
 * A row in the company list.
 *
 * Mirrors `CompanyListItem`, not the `Company` table. `report_count` is the
 * field that makes the list screen worth having: it is the one thing this
 * module knows that nothing else does — how much evidence exists on a company
 * — and knowing it BEFORE the click is what stops a student tapping a company
 * with nothing behind it and concluding the product is thin.
 */
export interface Company {
  id: string;
  canonical_name: string;
  aliases: string[];
  sector: string;
  size_band: string;
  hq: string;
  /** Live post-drive submissions. Optional so an older API still deserialises. */
  report_count?: number;
}

export interface FactBlock {
  kind: BlockKind;
  claims: RenderedClaim[];
  freshest_source_at: string | null;
  is_stale: boolean;
}

export interface RenderedExperience {
  submission_id: string;
  candidate_id: string | null;
  outcome: Outcome;
  round_summary: string[];
  narrative: string | null;
  tip: string | null;
  helpful_count: number;
  submitted_at: string;
  /** The day of the drive it describes, which can be long before it was written. */
  drive_date: string | null;
}

export interface RatingAggregate {
  aspect: string;
  mean: number;
  count: number;
}

export interface RenderedTalkingPoint {
  id: string;
  /** Copied verbatim from a reported question claim — never model text. */
  prompt: string;
  suggested_angle: string;
  grounding_claim_ids: string[];
  likely_followups: string[];
  /** Provenance for the QUESTION itself: "asked 7 of 8 reports". */
  prompt_claim_id: string | null;
  prompt_corroboration: number;
  /**
   * `company_stated` when every grounding claim is the company describing
   * itself. Must render as "Company says", never with confirmed styling
   * (AC-15.7).
   */
  stance: "fact" | "company_stated";
  avoid: string | null;
  avoid_grounding_claim_ids: string[];
}

export interface OfficialSources {
  company_id: string;
  official_domain: string;
  careers_url: string | null;
  engineering_blog_url: string | null;
  newsroom_url: string | null;
  life_at_url: string | null;
  jd_urls: string[];
  curated_by: string;
  curated_at: string | null;
  robots_last_checked_at: string | null;
}

export interface IngestReport {
  company_id: string;
  urls_attempted: number;
  urls_fetched: number;
  facts_extracted: number;
  facts_validated: number;
  claims_written: number;
  notes: string[];
}

export interface FetchLogRow {
  id: string;
  domain: string;
  url: string;
  status: number;
  ok: boolean;
  reason: string;
  bytes_read: number;
  fetched_at: string;
}

/**
 * One reported question in §6.9's order.
 *
 * Note what is absent: the score and every term behind it. §6.4 keeps
 * confidence, trust weights and corroboration arithmetic off the page — a
 * `0.72` beside a question is all three at once. The ordering, `matches_gap`
 * and `reason` are what a student is allowed to see.
 */
export interface RankedQuestion {
  claim_id: string;
  block: BlockKind;
  text: string;
  topic: string | null;
  corroboration_count: number;
  verification_state: "confirmed" | "reported" | "contested" | "rejected";
  is_stale: boolean;
  /** This question's topic is one the candidate is weakest on. */
  matches_gap: boolean;
  /** Why it sits here, in words: "your weakest topic — recursion". */
  reason: string;
}

export interface PreparationCoverage {
  per_topic: Record<string, number>;
  weakest: string[];
  based_on_reports: number;
}

export interface StartHere {
  headline: string;
  detail: string;
  cta_label: string;
  cta_target: string;
}

export interface CompanyPage {
  company_id: string;
  company_name: string;
  drive_variant_id: string | null;
  campus: string;
  candidate_id: string | null;
  fact_blocks: Partial<Record<BlockKind, FactBlock>>;
  experiences: RenderedExperience[];
  ratings: RatingAggregate[];
  talking_points: RenderedTalkingPoint[];
  /** Question blocks in §6.9's order, gap-weighted for this candidate. */
  ranked_questions: RankedQuestion[];
  start_here: StartHere | null;
  preparation: PreparationCoverage | null;
  assembled_at: string;
  data_sufficiency: DataSufficiency;
  report_count: number;
  /** Features switched off because an upstream module isn't running. */
  degraded: DegradedFeature[];
}

export interface SubmittedRoundIn {
  index: number;
  kind: RoundKind;
  duration_min: number | null;
  topics: string[];
  remembered_questions: string[];
  difficulty: "easy" | "medium" | "hard";
  notes: string | null;
}

export interface ExperienceSubmissionIn {
  candidate_id: string;
  company_id: string;
  drive_variant_id: string | null;
  drive_id: string | null;
  drive_date: string;
  campus: string;
  anonymous: boolean;
  rounds: SubmittedRoundIn[];
  outcome: Outcome;
  package_offered_lpa: number | null;
  narrative: string | null;
  tip: string | null;
  ratings: {
    interviewer_behaviour: number | null;
    mentorship: number | null;
    work_life: number | null;
    overall: number | null;
  };
}

/**
 * A submission row as the API stores it.
 *
 * `RenderedExperience` is the PUBLIC projection — anonymised, with the
 * candidate id stripped when the student asked for that. This is the raw row,
 * and it is only ever fetched by two screens: the student looking at their own
 * contributions, and a reviewer working the queue. Keeping the two types
 * separate is what stops a reviewer-only field leaking onto a public page by
 * an autocomplete.
 */
export interface StoredSubmission {
  id: string;
  candidate_id: string;
  company_id: string;
  drive_variant_id: string | null;
  drive_id: string | null;
  drive_date: string;
  campus: string;
  anonymous: boolean;
  outcome: Outcome;
  package_offered_lpa: number | null;
  narrative: string | null;
  tip: string | null;
  helpful_count: number;
  verification_plausible: boolean;
  verification_duplicate_of: string | null;
  verification_consistency: number;
  verification_flags: string[];
  verification_reviewed_by_human: boolean;
  submitted_at: string;
  deleted_at: string | null;
}

/**
 * A submission in the review queue. The raw row, except that `candidate_id`
 * is null when the student submitted anonymously — a reviewer judges the
 * narrative, not who wrote it (M15 backend, 2026-10-02).
 */
export type QueuedSubmission = Omit<StoredSubmission, "candidate_id"> & {
  candidate_id: string | null;
};

/** TCS NQT and TCS Digital are DIFFERENT drives at the same company. */
export interface DriveVariant {
  id: string;
  company_id: string;
  name: string;
  role_archetype: string;
  typical_package_lpa: number | null;
  typical_locations: string[];
  bond_months: number | null;
}

/**
 * One language-model call, its tokens and its bill (§11).
 *
 * `cached_in` earns its place: a prompt cache that stops working fails
 * SILENTLY, by design of the API, so the only symptom is the money. A budget
 * you cannot measure is a wish.
 */
export interface ModelCall {
  id: string;
  job: string;
  model: string;
  company_id: string | null;
  ok: boolean;
  reason: string;
  tokens_in: number;
  tokens_out: number;
  cached_in: number;
  cache_write: number;
  cost_inr: number;
  latency_ms: number;
  created_at: string;
}

/** A correction or removal request, and when it was honoured (§6.8). */
export interface Takedown {
  id: string;
  company_id: string | null;
  url: string;
  domain: string;
  requester: string;
  reason: string;
  received_at: string;
  actioned_at: string | null;
  sources_purged: number;
  blocks_refetch: boolean;
}

export interface TakedownIn {
  company_id?: string | null;
  url?: string;
  domain?: string;
  requester?: string;
  reason?: string;
  /** Purge immediately rather than queueing for the next review. */
  action_now?: boolean;
}

/** Upstream module health, for the ops screen. */
export interface DependencyStatus {
  module_id: string;
  name: string;
  available: boolean;
  required: boolean;
  reason: string;
  on_missing: string;
  base_url: string;
  checked_at: string;
  detail: string;
}

/** FR-15.14 — why a student says a fact is wrong. */
export type ReportReason =
  | "outdated"
  | "never_happened"
  | "wrong_detail"
  | "not_this_company"
  | "other";

export const REPORT_REASON_LABEL: Record<ReportReason, string> = {
  outdated: "This is out of date",
  never_happened: "This didn't happen in my drive",
  wrong_detail: "A detail is wrong",
  not_this_company: "This isn't about this company",
  other: "Something else",
};

export interface ClaimReport {
  id: string;
  claim_id: string;
  company_id: string;
  candidate_id: string | null;
  reason: ReportReason;
  note: string;
  created_at: string;
  reviewed_at: string | null;
  upheld: boolean | null;
  resolution: string;
}

/** FR-15.12 — what another module needs to continue from here. */
export interface HandoffConfig {
  kind: string;
  module: string;
  company_id: string;
  company: string;
  based_on_reports: number;
  data_sufficiency: DataSufficiency;
  rounds: { text: string; corroboration_count: number; verification_state: string }[];
  topics: { topic: string | null; matches_gap: boolean }[];
  days?: number;
  weakest_topics?: string[];
}

export interface HandoffResponse {
  handoff: HandoffConfig;
  target_module: string;
  target_available: boolean;
  /** Null when the target is running. Rule 1: the absence always has a name. */
  note: string | null;
}

export interface SubmissionAccepted {
  id: string;
  flags: string[];
  queued_for_review: boolean;
}

export const OUTCOME_LABEL: Record<Outcome, string> = {
  selected: "Selected",
  rejected_r1: "Rejected at round 1",
  rejected_r2: "Rejected at round 2",
  rejected_r3: "Rejected at round 3",
  rejected_hr: "Rejected at HR",
  withdrew: "Withdrew",
  result_pending: "Result pending",
};

export const ROUND_LABEL: Record<RoundKind, string> = {
  online_test: "Online test",
  written_test: "Written test",
  coding: "Coding",
  technical: "Technical",
  hr: "HR",
  gd: "Group discussion",
  managerial: "Managerial",
  aptitude: "Aptitude",
};

export const BLOCK_TITLE: Record<BlockKind, string> = {
  process: "The process",
  technical: "What they ask",
  questions_tech: "Technical questions asked",
  questions_hr: "HR questions asked",
  eligibility: "Can you apply?",
  compensation: "Compensation",
  products: "What they build",
  tech_stack: "Technology",
  recent_work: "Recent work",
  locations: "Locations",
  growth: "Growth & careers",
  culture: "Culture",
  tips: "Tips from seniors",
};
