/**
 * Rail contents for the screens that are not about one company.
 *
 * `M15_NAV` is gone. It typed `NavItem[]` for `@ai/core`'s `Layout`, which this
 * module does not render and never did — the export was imported by nothing, in
 * a file imported by nothing, describing a nav for a component the app replaced
 * with `AppShell`. Three layers of dead code agreeing with each other.
 *
 * What the rail actually needs is a `RailSection[]`, and the reason it needs one
 * on the home page and the search page too is the fix in §3 of the critique: the
 * rail used to be EMPTY on every screen outside a company, so the only way back
 * to anywhere was the wordmark.
 */

import type { RailSection } from "./ui/embed";

export function globalSections(): RailSection[] {
  return [
    { to: "/", label: "Home", icon: "compass" },
    { to: "/companies", label: "Companies", icon: "building" },
    { to: "/me", label: "Your reports", icon: "send" },
  ];
}

/**
 * The rail for the two staff screens.
 *
 * Separate from `globalSections` rather than appended to it, because these are
 * a different job: `/review` decides what every student reads and `/ops` is
 * about upstream health. A student never sees either, and a reviewer working a
 * queue should not have to hunt for the queue among a student's sections.
 *
 * `lib/staff.ts` gates them — and is explicit that a localStorage flag hides an
 * affordance rather than closing a hole. The write endpoints behind these
 * screens are what actually need authenticating.
 */
export function staffSections(): RailSection[] {
  return [
    { to: "/review", label: "Review queue", icon: "scales" },
    { to: "/ops", label: "Upstream health", icon: "layers" },
    { to: "/companies", label: "Companies", icon: "building" },
    { to: "/", label: "Home", icon: "compass" },
  ];
}
