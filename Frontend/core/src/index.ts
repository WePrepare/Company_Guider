/**
 * `@ai/core` — everything shared across module frontends.
 *
 * The provenance components are the platform's trust contract (M15 §8). They
 * live here rather than inside a module so there is exactly ONE definition of
 * what a sourced fact looks like. If each module owned a copy they would drift,
 * and the "every fact shows its source" guarantee would quietly die.
 */

export {
  ClaimRow,
  CommunityTray,
  CompanySaysVsStudentsReport,
  ContestedFact,
  SourceChip,
  StaleBadge,
  VerificationBadge,
} from "./components/Provenance";
export type {
  ClaimSource,
  RenderedClaim,
  Stance,
  VerificationState,
} from "./components/Provenance";

export { Card, ErrorNote, Layout, ModulePlaceholder, Spinner } from "./components/Shell";

export { ApiError, api } from "./lib/api";
export { relativeDays, reportCount, shortDate } from "./lib/format";
export { LIVE_MODULES, MODULES, PLANNED_MODULES } from "./lib/modules";
export type { ModuleInfo } from "./lib/modules";
