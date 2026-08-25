"""
End-to-end smoke sweep for the M15 UI.

    npm run dev --workspace @ai/m15-company-guider     # :5215, with the API on 8115
    python tests/smoke.py                              # in another shell

── What this guards ────────────────────────────────────────────────────────
Not appearance — the contrast contract (tests/contrast.mjs) covers colour, and
nothing here has an opinion about how a page looks. This guards the class of
defect that the UI review found again and again: a thing that renders without
erroring while being *wrong*.

Every check below corresponds to a bug that was really shipped:

  · every route renders                a catch-all `<Navigate to="/companies">`
                                       meant /m01…/m19 and every typo silently
                                       became the company search
  · no console errors                  duplicate React keys and a crashed page
                                       both hide behind a screenshot that looks
                                       fine
  · no duplicate DOM ids               four copies of `id="community-tray-heading"`
                                       on one page, so every `aria-labelledby`
                                       resolved to the first
  · no emoji in body text              the icon "system" was OS emoji plus one
                                       glyph (⌕) that renders as tofu on Windows
  · both fonts actually load           the type scale named a font that had no
                                       @font-face anywhere, so `.provenance`
                                       rendered in Courier New
  · phone navigation reachable         the rail was `hidden md:flex` with no
                                       replacement: four of six sections were
                                       unreachable on a phone
  · focus trap holds, Escape closes    both modals claimed `aria-modal="true"`
                                       and neither trapped focus

── Why Python ──────────────────────────────────────────────────────────────
Playwright's Node package is not a dependency of this workspace, and adding one
means an `npm install`, which currently cannot resolve `@ai/core` until the
v0.7.0 tag is pushed. The Python binding is already installed on this machine.
If the Node dependency is added later, port this file — the assertions matter,
the language does not.

Exit code is 0 when everything passes, 1 otherwise, so it can go in CI as-is.
"""

from __future__ import annotations

import re
import sys

from playwright.sync_api import sync_playwright

BASE = "http://localhost:5215"

# Any seeded company works; this one has reports, ratings and a community tray,
# so the provenance components actually render rather than short-circuiting.
COMPANY = "adf3e43f-00db-4052-b331-a7a309c65105"

ROUTES = [
    ("home", "/"),
    ("search", "/companies"),
    ("overview", f"/companies/{COMPANY}"),
    ("questions", f"/companies/{COMPANY}/questions"),
    ("preparation", f"/companies/{COMPANY}/prep"),
    ("experiences", f"/companies/{COMPANY}/experiences"),
    ("submit", f"/companies/{COMPANY}/submit"),
    ("sources", f"/companies/{COMPANY}/sources"),
    ("handoff", f"/mock?company={COMPANY}"),
    ("module stub", "/m07"),
    ("built elsewhere", "/resume"),
    ("my reports", "/me"),
    ("review (student)", "/review"),
    ("ops (student)", "/ops"),
    ("404", "/definitely-not-a-page"),
]

# The two staff screens, which render a "this is for staff" explainer without
# the flag and the real thing with it. Both must be clean either way — a screen
# that only staff can see is still a screen a student can reach by URL.
STAFF_ROUTES = [
    ("review (staff)", "/review?staff=1"),
    ("ops (staff)", "/ops?staff=1"),
]

# Emoji, dingbats, and the specific strays that were in use.
EMOJI = re.compile(
    "[\U0001f300-\U0001faff☀-➿⬀-⯿ⓘ⌛★⌕⊘]"
)

failures: list[str] = []


def check(ok: bool, label: str, detail: str = "") -> None:
    if ok:
        print(f"  ok    {label}")
    else:
        failures.append(f"{label}{f' — {detail}' if detail else ''}")
        print(f"  FAIL  {label}{f' — {detail}' if detail else ''}")


DUPLICATE_IDS = """() => {
  const seen = {}, dupes = [];
  document.querySelectorAll('[id]').forEach(el => {
    seen[el.id] = (seen[el.id] || 0) + 1;
    if (seen[el.id] === 2) dupes.push(el.id);
  });
  return dupes;
}"""

FONTS_LOADED = """async () => {
  await document.fonts.ready;
  const want = ['InterVariable', 'JetBrains Mono Variable'];
  return want.filter(f => !document.fonts.check(`16px "${f}"`));
}"""


def main() -> int:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")

        print("\nroutes render, cleanly\n")
        for name, path in ROUTES:
            errors: list[str] = []
            ctx = browser.new_context(viewport={"width": 1366, "height": 900})
            page = ctx.new_page()
            page.on(
                "console",
                lambda m, e=errors: e.append(m.text) if m.type == "error" else None,
            )
            page.on("pageerror", lambda exc, e=errors: e.append(str(exc)))
            try:
                page.goto(BASE + path, wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(500)
                # A rendered page always has a heading. A blank one does not,
                # and a blank one is what a silent redirect used to produce.
                heading = page.locator("h1").first.inner_text(timeout=5000)
                check(bool(heading.strip()), f"{name:12} renders a heading", heading[:40])
                check(not errors, f"{name:12} no console errors", "; ".join(errors[:2]))
                check(
                    not page.evaluate(DUPLICATE_IDS),
                    f"{name:12} no duplicate DOM ids",
                    str(page.evaluate(DUPLICATE_IDS)),
                )
                strays = EMOJI.findall(page.evaluate("() => document.body.innerText"))
                check(not strays, f"{name:12} no emoji in body text", "".join(strays[:6]))
            except Exception as exc:  # noqa: BLE001 — the failure IS the result
                check(False, f"{name:12} loads", str(exc).splitlines()[0][:90])
            finally:
                ctx.close()

        print("\nthe staff screens\n")
        for name, path in STAFF_ROUTES:
            errors = []
            ctx = browser.new_context(viewport={"width": 1366, "height": 900})
            page = ctx.new_page()
            page.on(
                "console",
                lambda m, e=errors: e.append(m.text) if m.type == "error" else None,
            )
            page.on("pageerror", lambda exc, e=errors: e.append(str(exc)))
            try:
                # `?staff=1` sets the flag and then the flag persists, so the
                # first load arms it and the reload is the one under test.
                page.goto(BASE + path, wait_until="networkidle", timeout=30000)
                page.reload(wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(600)
                heading = page.locator("h1").first.inner_text(timeout=5000)
                check(
                    "for staff" not in heading,
                    f"{name:16} shows the real screen",
                    heading[:44],
                )
                check(not errors, f"{name:16} no console errors", "; ".join(errors[:2]))
            except Exception as exc:  # noqa: BLE001
                check(False, f"{name:16} loads", str(exc).splitlines()[0][:90])
            finally:
                ctx.close()


        print("\nthe type system is not a bluff\n")
        ctx = browser.new_context(viewport={"width": 1366, "height": 900})
        page = ctx.new_page()
        page.goto(f"{BASE}/companies/{COMPANY}", wait_until="networkidle")
        missing = page.evaluate(FONTS_LOADED)
        check(not missing, "both self-hosted faces loaded", f"missing {missing}")
        ctx.close()

        print("\nnavigation exists on a phone\n")
        ctx = browser.new_context(viewport={"width": 375, "height": 812})
        page = ctx.new_page()
        page.goto(f"{BASE}/companies/{COMPANY}", wait_until="networkidle")
        page.wait_for_timeout(400)
        page.get_by_role("button", name="Open navigation").click()
        page.wait_for_timeout(400)
        sheet = page.get_by_role("dialog", name="Navigation")
        for section in ("What they ask", "Student experiences", "I gave this drive"):
            check(
                sheet.get_by_role("link", name=section).count() > 0
                or sheet.get_by_text(section).count() > 0,
                f"phone nav reaches {section!r}",
            )
        ctx.close()

        print("\nthe modals keep the promise they make\n")
        ctx = browser.new_context(viewport={"width": 1366, "height": 900})
        page = ctx.new_page()
        page.goto(f"{BASE}/companies/{COMPANY}", wait_until="networkidle")
        page.wait_for_timeout(400)
        page.keyboard.press("Control+k")
        page.wait_for_timeout(400)
        check(page.locator("[role=dialog]").count() == 1, "Ctrl+K opens the palette")
        inside = []
        for _ in range(14):
            page.keyboard.press("Tab")
            inside.append(
                page.evaluate(
                    "() => !!document.querySelector('[role=dialog]')"
                    "?.contains(document.activeElement)"
                )
            )
        check(all(inside), "focus stays trapped through 14 tabs", f"escaped at {inside.index(False) + 1}" if False in inside else "")
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        check(page.locator("[role=dialog]").count() == 0, "Escape closes it")
        ctx.close()

        browser.close()

    print()
    if failures:
        print(f"FAIL — {len(failures)} problem(s)\n")
        for f in failures:
            print(f"  · {f}")
        print()
        return 1
    print("PASS — every check green\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"\ncould not run: {exc}")
        print(f"is the dev server up on {BASE}, with the API on :8115?\n")
        sys.exit(2)
