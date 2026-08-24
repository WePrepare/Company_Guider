/**
 * M15 — Company Guider · public surface.
 *
 * Anything not exported here is private to this module.
 */

export { m15Routes } from "./routes";
// The platform shell provides this so the rail is drawn once, by the host.
export { HostShellContext, useHostShell } from "./ui/embed";
export type { HostShell, RailPayload, RailSection, RailContext } from "./ui/embed";
export { useCompanyPage, useCompanySearch } from "./api";
export type { CompanyPage, Company } from "./types";
