/**
 * Is the person at this browser placement-cell staff?
 *
 * The signed-in role (`@ai/core`'s session, v0.12.0): a placement officer or
 * an administrator. In Platform_Shell that is whoever signed in on its screen;
 * standalone, `?as=placement_officer` signs in as one and stays signed in, so
 * the placement cell still has a link to bookmark.
 *
 * ── What this decides, and what it does not ─────────────────────────────────
 * Until 2026-10-02 this was a localStorage flag set by `?staff=1`, and it said
 * of itself: *"this hides the affordance rather than closing the hole"* — the
 * curation console, the review queue and the crawl trigger answered any
 * caller. **The backend closes it now**: those routes take `require_role`
 * (Platform_Core v0.12.0) and refuse a student with a 403. This still only
 * decides which screen to render, so a student sees a sentence explaining the
 * page rather than a form whose every request would be refused.
 */
import { isStaff as sessionIsStaff } from "@ai/core";

export function isStaff(): boolean {
  return sessionIsStaff();
}
