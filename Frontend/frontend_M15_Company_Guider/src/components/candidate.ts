/**
 * A stable per-browser id.
 *
 * Enough to make "helpful" one vote per person and to ask M04 for this
 * student's theta, without a login. It is deliberately not an identity: the
 * submission form still offers anonymity, and an anonymous submission never
 * renders its candidate id.
 */
const KEY = "ai-interviewer.candidate-id";

export function localCandidateId(): string {
  let id = localStorage.getItem(KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(KEY, id);
  }
  return id;
}
