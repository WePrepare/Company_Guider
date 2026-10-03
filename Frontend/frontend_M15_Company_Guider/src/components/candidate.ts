/**
 * Who is at this browser — `@ai/core`'s session (v0.12.0), in M15's words.
 *
 * Enough to make "helpful" one vote per person, to ask M04 for this student's
 * mastery, and to say on every request who is asking (the session sets the
 * headers itself). It is still not authentication: the backend honours the dev
 * headers only under `AI_AUTH_MODE=dev`, and the submission form still offers
 * anonymity.
 *
 * Until 2026-10-02 this file kept its own random id and set the page's
 * identity headers itself, as M01, M02 and M06 each did; in the shell the
 * student was whoever's module loaded last. The old key is migrated by the
 * session.
 */
import { SEEDED_CANDIDATE_ID, candidateIdOf, getSession } from "@ai/core";

/** This browser's person: who votes, submits and reports. */
export function localCandidateId(): string {
  return getSession()?.subject ?? SEEDED_CANDIDATE_ID;
}

/**
 * The student a company page is personalised for (`for_candidate`), or
 * undefined for staff. A placement officer is nobody's candidate: naming one
 * would ask for a student's mastery they may not see, and the guard would
 * refuse the whole page rather than the personal part of it.
 */
export function pageCandidateId(): string | undefined {
  return candidateIdOf(getSession()) ?? undefined;
}
