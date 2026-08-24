/**
 * Is the person at this browser placement-cell staff?
 *
 * ── The problem this gates ──────────────────────────────────────────────────
 * `/companies/:id/sources` is an internal curation console, and
 * `companySections()` put it in the navigation rail of every visitor with no
 * check at all. Any student could rewrite a company's five canonical URLs and
 * press **"Fetch now"**, firing an outbound crawl from the institution's IP,
 * and then read the request log with its status codes and robots.txt refusals.
 *
 * The screen's own argument for existing is good — *"a promise you cannot see
 * the state of is a promise nobody is keeping"* — and it is an argument for
 * TRANSPARENCY, which is a read-only panel. It is not an argument for putting
 * a write-capable admin form and a "start a crawl" button in a student's nav.
 * So the page now renders two different things, and this decides which.
 *
 * ── What this is honestly worth ─────────────────────────────────────────────
 * A localStorage flag is not authentication, and it must not be mistaken for
 * it. Anyone who opens the console can set it. It is the right amount of
 * mechanism for this module today for one reason: the module has no login at
 * all — `candidate.ts` is explicit that its id "is deliberately not an
 * identity" — so there is nothing to check a role against, and pretending
 * otherwise with a fake role check would be worse than an honest flag.
 *
 * **The real gate is the backend.** The write endpoints (`PUT
 * /v1/companies/:id/official-sources`, `POST …/fetch-official`) are what must
 * require a staff credential; this flag only decides whether the UI offers a
 * control that a student's request would be refused for anyway. Until those
 * endpoints are authenticated, this hides the affordance rather than closing
 * the hole, and that distinction should stay written down here rather than
 * discovered later.
 */

const KEY = "m15.staff";

/**
 * `VITE_M15_STAFF=1` at build time, or `?staff=1` once in the browser.
 *
 * The query parameter sets the flag and then the flag persists, so the
 * placement cell gets a link they can bookmark rather than a URL they have to
 * remember to append every time.
 */
export function isStaff(): boolean {
  if (import.meta.env.VITE_M15_STAFF === "1") return true;
  try {
    const params = new URLSearchParams(window.location.search);
    const asked = params.get("staff");
    if (asked === "1") {
      localStorage.setItem(KEY, "1");
      return true;
    }
    if (asked === "0") {
      localStorage.removeItem(KEY);
      return false;
    }
    return localStorage.getItem(KEY) === "1";
  } catch {
    return false;
  }
}
