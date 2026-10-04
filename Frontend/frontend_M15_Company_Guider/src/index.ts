/**
 * M15 — Company Guider · public surface.
 *
 * Anything not exported here is private to this module.
 */

export { m15Routes } from "./routes";
// The platform shell provides this so the rail is drawn once, by the host.
export { HostShellContext, useHostShell } from "./ui/embed";
export type { HostShell, RailPayload, RailSection, RailContext } from "./ui/embed";
// The shell's welcome step and settings pick a company and the drive a
// student is sitting from here, so the countdown can plan an interview for it.
export { useCompanyPage, useCompanySearch, useDriveVariants } from "./api";
// A placement officer's first page counts what is waiting for them.
export { useClaimReports, useReviewQueue } from "./api";
export type { CompanyPage, Company, DriveVariant } from "./types";
