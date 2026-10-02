/**
 * Who is at this browser, while the platform has no login (PLATFORM_TODO §1).
 *
 * Enough to make "helpful" one vote per person, to ask M04 for this student's
 * mastery, and — since M15's backend checks who is asking (Platform_Core
 * v0.11.0, 2026-10-02) — to say so on every request. It is still not
 * authentication: the backend honours these headers only under
 * `AI_AUTH_MODE=dev`, and the submission form still offers anonymity.
 *
 * M01's key is read first, as M06 does, so that every module mounted in the
 * shell presents the SAME student. `setIdentityHeaders` is one setting for the
 * whole page; a module publishing its own private id would make the student
 * whoever loaded last.
 */
import { setIdentityHeaders } from "@ai/core";

const KEY = "ai-interviewer.candidate-id";
const SHARED_KEY = "m01.candidateId";

export function localCandidateId(): string {
  let id = localStorage.getItem(SHARED_KEY) ?? localStorage.getItem(KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(KEY, id);
  }
  return id;
}

/** The dev identity every request carries. */
export function publishIdentity(): void {
  setIdentityHeaders({ "X-Role": "student", "X-Candidate-Id": localCandidateId() });
}
