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

export interface Company {
  id: string;
  canonical_name: string;
  aliases: string[];
  sector: string;
  size_band: string;
  hq: string;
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
}

export interface RatingAggregate {
  aspect: string;
  mean: number;
  count: number;
}

export interface RenderedTalkingPoint {
  id: string;
  prompt: string;
  suggested_angle: string;
  grounding_claim_ids: string[];
  likely_followups: string[];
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
