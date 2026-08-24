/**
 * One icon per module.
 *
 * `@ai/core`'s `MODULES` registry is the source of truth for the nineteen
 * modules — id, name, phase, path, `live`, blurb — and it deliberately carries
 * no icon, because core must not depend on any module's icon set. So the
 * mapping lives here, in the module that draws the home page.
 *
 * Missing ids fall back to `layers`, which is also what a nineteenth-plus
 * module would get on the day somebody adds one to the registry and forgets
 * this file. A generic icon is a small wrong; a crash on the home page is not.
 */

import type { IconName } from "./Icon";

export const MODULE_ICON: Record<string, IconName> = {
  M01: "document", // resume in, verifiable claims out
  M02: "filter", // job description → coverage plan
  M03: "gitBranch", // what you actually built
  M04: "graph", // the skill graph
  M05: "listChecks", // the question bank
  M06: "mic", // the mock interview itself
  M07: "code", // live coding
  M08: "layers", // system design canvas
  M09: "chart", // ML / research viva
  M10: "clock", // timed aptitude
  M11: "mic", // voice
  M12: "users", // multimodal
  M13: "scales", // evaluation, and rater agreement
  M14: "users", // group discussion
  M15: "building", // companies
  M16: "compass", // the study plan
  M17: "quote", // communication
  M18: "shield", // integrity
  M19: "chart", // reports and the evidence ledger
};

export function moduleIcon(id: string): IconName {
  return MODULE_ICON[id] ?? "layers";
}
