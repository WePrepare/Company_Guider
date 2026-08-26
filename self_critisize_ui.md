# Self-Criticism: the UI, page by page

**Date:** 2026-08-24 · **Reviewer:** adversarial read of the actual source, not the plan
**Scope:** `Frontend/frontend_M15_Company_Guider/`, `@ai/core` v0.6.0, and the §8 UI
specification of all nineteen modules in `plan_in_depth/`.

---

## 0. The verdict, before the excuses

Three sentences.

**One:** there is no product. There are seven screens of one module out of nineteen,
there is no home page, no shell, no route that resolves for M01–M14 or M16–M19, and
`Frontend/README.md` documents a `shell/` and a `core/` workspace **that do not exist
on disk**. Anyone who reads the README, runs `npm run dev`, and expects :5173 gets
nothing.

**Two:** the design layer is written like a manifesto and executed like a first draft.
`theme.css` contains 90 lines of prose about editorial type, hairlines instead of
shadows, and monospace provenance as "the whole visual thesis of the module." Every one
of those three commitments is measurably broken in the shipped CSS — the typeface is
never loaded, the hairlines sit at 1.20:1 contrast, and the provenance class fails WCAG
AA at 3.75:1 in 11px. The document is more designed than the design.

**Three:** the thing that reads as "outdated" is not taste, it is *unfinished
mechanics*. A dark-mode primary button at 2.51:1. A stale claim's date at 2.20:1.
Courier New standing in for the mono face on a stock Windows laptop. START HERE — the
spec's own "above everything" element — rendering **dead last** on a phone. These are
not opinions. They are arithmetic, and they are below.

The honest summary: **the writing is A-grade, the specification is A-grade, the
implementation is a competent 60% that has never been opened on a phone or in dark mode
by someone willing to say it looks bad.**

---

## 1. What I actually read

| Artifact | State |
|---|---|
| `Frontend/frontend_M15_Company_Guider/src/**` | 16 files, real, working |
| `Frontend/node_modules/@ai/core/src/**` | 8 files, pinned `github:MNEMOS-PREP/Platform_Core#v0.6.0` |
| `Frontend/shell/` | **does not exist** (README claims it does) |
| `Frontend/core/` | **does not exist** as a workspace (README claims it does) |
| Any other module frontend | **none.** `find` across the whole repo returns 16 `.tsx` files, all M15 |
| `plan_in_depth/M*.md` §8 | 19 UI specifications, all detailed, 18 unimplemented |

Contrast figures below were computed from the oklch token values in `theme.css` /
`@ai/core/src/styles.css`, converted to sRGB and run through WCAG 2.1 relative
luminance. They are not estimates.

---

## 2. Cross-cutting: the failures that infect every module

These live in `@ai/core` and `theme.css`. Every module built after this inherits them.

### 2.1 The typeface is never loaded — the entire type system is a bluff

```css
--font-sans: "Inter var", "Inter", ui-sans-serif, system-ui, "Segoe UI", Roboto, sans-serif;
--font-mono: ui-monospace, "Cascadia Code", "Source Code Pro", Menlo, monospace;
```

There is **no `@font-face`, no Google Fonts link, no `.woff2` anywhere** in the
frontend. `index.html` (source *and* built `dist/index.html`) has nothing in `<head>`
but charset, viewport and title. The `fonts/` directory at repo root is DejaVu TTFs for
`generate_pdf.py` — it is not wired to the web app.

So what actually renders:

| Platform | Sans resolves to | Mono resolves to |
|---|---|---|
| Windows (the dev machine, and most students' laptops) | Segoe UI | **Courier New** — unless Windows Terminal installed Cascadia |
| macOS | SF Pro | SF Mono |
| Android Chrome | Roboto | Roboto Mono |

The display scale is tuned at `--text-display: 2.75rem` with
`letter-spacing: -0.03em`. That tracking is calibrated for Inter's large x-height and
tight default sidebearings. Applied to Segoe UI at 44px it reads cramped and slightly
broken — letters touch. Applied to SF Pro it's fine. **The same page is three different
products on three devices, and none of them is the one that was designed.**

And the worse half: `.provenance` — the class the file itself calls "the whole visual
thesis of the module," carrying every date, every source count, every corroboration
number — renders in **Courier New at 11px** on a stock Windows laptop. Courier New is a
1955 typewriter face with a tiny x-height and no tabular figures worth the name, which
also silently defeats the `font-variant-numeric: tabular-nums` the file is so proud of.
This single unloaded font is, more than any other cause, why the UI "seems pretty
outdated." It literally is.

**Fix:** self-host Inter variable + JetBrains Mono / IBM Plex Mono as woff2, preload
them, or drop the negative tracking and design honestly for system-ui.

### 2.2 Colour: measured, not vibes

Light mode:

| Pair | Ratio | AA (needs 4.5) |
|---|---|---|
| `.provenance` / `ink-faint` on canvas, 11px | **3.75** | **FAIL** |
| `.provenance` on `surface`, 11px | **3.95** | **FAIL** |
| `.provenance` on `surface-sunken`, 11px | **3.60** | **FAIL** |
| `.rule-label` / `.eyebrow` (section labels), 11px | **3.75** | **FAIL** |
| stale claim provenance (`.is-stale` opacity .65) | **2.20** | **CATASTROPHIC** |
| disabled rail item (`text-rail-ink-soft/50`) | **2.45** | **FAIL** |
| `line` hairline on `surface` | **1.26** | fails 1.4.11 (needs 3.0) |
| `line` hairline on `canvas` | **1.20** | fails 1.4.11 |
| body `ink-soft` on canvas | 7.07 | pass |
| `brand` link on canvas | 6.72 | pass |
| verification palette on its own soft bg | 4.89–6.17 | pass |

Dark mode:

| Pair | Ratio | Verdict |
|---|---|---|
| **white on `brand` (every primary button)** | **2.51** | **BROKEN** |
| `.provenance` on `surface` | 4.44 | marginal fail |
| everything else | 4.8–8.2 | pass |

Three conclusions.

**(a) The dark-mode primary button is broken and nobody has looked.** Dark mode
lightens `--color-brand` from `oklch(0.47 0.17 264)` to `oklch(0.72 0.14 264)` — a
correct instinct for *text* on a dark canvas. But `primitives.tsx` and `Shell.tsx` both
hardcode `bg-brand text-white`, and nothing flips the label. Result: white on `#77a2fc`
at **2.51:1**. That is "Submit", "Practise this format →", "Send to a reviewer", "Add
your experience", "Back to the company" — every call to action in the module,
illegible, in the theme a student uses at 11 p.m. Fix is one token:
`--color-on-brand`, `#fff` in light, `ink` in dark.

**(b) The most important information on the page is the least legible.** The module's
entire thesis is "every fact shows its source and its date." That date is rendered in
`.provenance`: 11px, `ink-faint`, 3.75:1 — below AA — and when the claim is stale, the
`.is-stale { opacity: 0.65 }` rule drops it to **2.20:1**, which is functionally
invisible. Read that sequence again: *the staler the fact, the harder it is to read how
stale it is.* The design inverts its own priority. That is not a nitpick, it is the
product's central promise failing at the pixel level.

**(c) "Hairlines, not shadows" produced a page with no edges.** `--shadow-card: none`
plus `--color-line` at 1.20–1.26:1 means panels, table rows, dividers and the rail
border are all essentially invisible on a laptop screen at 60% brightness. The intended
effect was *editorial restraint*. The delivered effect is *unstyled*. This is the single
largest contributor to "seems pretty outdated" after the font — a 2011 Bootstrap page at
least had visible borders. Push `--color-line` to ≥ 3:1 against surface, or commit to
`--shadow-card` and stop pretending.

Also unfixed in dark: `--shadow-raised` is a dark shadow (`oklch(0.19 ... / 0.06)`)
never redefined for dark mode, so the command palette floats over a dark canvas with
zero separation. And `--color-mastery-*` (three tokens, used by `MasteryBar`, the
component M04 is supposed to own) has **no dark-mode definition at all**.

### 2.3 `bg-surface-raised` does not exist — four components render transparent

Grep result: `bg-surface-raised` is used in **4 places** and defined in **0**.

| File | What breaks |
|---|---|
| `@ai/core/Provenance.tsx:127` | **`SourceChip` popover** — the source list panel |
| `@ai/core/Provenance.tsx:234` | `ContestedFact` inner cards |
| `@ai/core/Provenance.tsx:293` | `CompanySaysVsStudentsReport` "Students report" column |
| `SubmissionFormPage.tsx:120` | **every input, select and textarea on the form** |

In Tailwind v4, a utility with no matching `--color-*` token is simply never generated.
So these get no background at all.

The worst of the four: `SourceChip`'s popover is `position: absolute`, `z-20`, `w-80`,
opening **over page content** — with a transparent background. The source list, the
excerpts, the dates all render directly on top of whatever text is behind them. This is
the "a student who wants to check can always check" affordance from §8. It is
unreadable. And it is in `@ai/core`, so it will be unreadable in all nineteen modules.

Second worst: the entire submission form — the module's declared moat — has form fields
with no fill, distinguishable from the page only by a 1.26:1 border.

### 2.4 Duplicate DOM ids on every company page

`@ai/core` hardcodes `id="community-tray-heading"`, `id="contested-heading"`,
`id="company-says"`, `id="students-report"`, `id="degraded-heading"` and pairs each with
`aria-labelledby`.

`CompanyPageView` renders `<CommunityTray>` and `<ContestedFact>` in the process section
**and again** inside the `["eligibility", "compensation", "tips"]` loop — up to **four
copies of the same id** in one document. `CompanySaysVsStudentsReport` renders twice
(culture, growth) — two more pairs.

Invalid HTML, and functionally: every `aria-labelledby` resolves to the *first* match,
so a screen reader announces the eligibility community tray with the process section's
heading. The accessibility claim in the file's own docblock — "the community tray is a
real `<section>` with a real heading so it lands in the document outline" — is false as
shipped. Ids must be generated (`useId()`), not hardcoded.

### 2.5 Heading hierarchy skips a level

`h1` (page) → `h2` (`Section`) → **`h4`** (`QuestionsPage.tsx:79`, "Start with these —
your weakest topics"). No `h3` in between. Meanwhile `@ai/core`'s trays use `h3` and
`DependencyAlert` uses `h2` *inside* a `Section` that is already an `h2`. The outline is
noise.

### 2.6 Two design systems, one app

`@ai/core` ships `Layout`, `Card`, `Button`, `EmptyState`, `Spinner`. M15 ships
`AppShell`, `Panel`, `Btn`, `Empty`, `Skeleton`. They overlap almost completely and
disagree on every value:

| | core | M15 |
|---|---|---|
| radius | `rounded-xl` (12px) | `rounded-panel` (10px) |
| button radius | `rounded-lg` | `rounded-md` |
| button padding | `px-4 py-2` | `px-3.5 py-1.5` |
| container | `max-w-5xl` | `max-w-4xl` |
| depth | `shadow-card` | hairline, `--shadow-card: none` |
| empty state | emoji 🔍 + `rounded-xl` | no icon + dashed |

`@ai/core`'s `Layout` — the component whose docblock says it exists "so the platform
looks like one product rather than nineteen student projects stapled together" — is
**imported by nothing**. It is dead code. The only module that exists ignored it and
built its own chrome. The one-product promise has already failed at n = 1.

### 2.7 Emoji as the icon system

`Card({ icon })`, `EmptyState` default `🔍`, `ModulePlaceholder` `🧱`,
`CompanySaysVsStudentsReport` `🏢`/`🎓`, `DependencyAlert` `⚠`, `StaleBadge` `⌛`, plus
`☀`/`☾`/`⌕`/`⊘`/`↳`/`→` scattered through M15. And the M15 §8 spec proposes
`⚡🧭💻👨‍🎓🏢🗣️🎯` as section markers.

Emoji render in the OS emoji font — Segoe UI Emoji on Windows, Apple Color Emoji on Mac,
Noto on Android. They are full-colour, differently-sized, differently-baselined, and
they are the single loudest "this was assembled quickly" signal in modern UI. `👨‍🎓` is a
ZWJ sequence that falls back to `👨` + `🎓` on older Windows builds. `⌕` (U+2315) has
**no glyph in Segoe UI** and renders as tofu — that is the search icon in the rail
button and in the search input.

A 24-icon inline SVG set is four hours of work and removes the entire category.

### 2.8 No favicon, no meta, guaranteed theme flash

`dist/index.html` in full:

```html
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>M15 — Company Guider</title>
  <script .../><link .../>
</head>
```

No favicon (Vite's default `/vite.svg` isn't in `public/` — the tab shows a broken
icon), no `<meta name="description">`, no `theme-color`, no
`<meta name="color-scheme">`. And the tab title a student sees is a **module code**:
"M15 — Company Guider" means nothing to the person using it.

The theme flash: `ThemeToggle` reads `localStorage` in a `useState` initializer but
applies `document.documentElement.dataset.theme` in a **`useEffect`** — i.e. after first
paint. A dark-mode user gets a full-brightness white flash on every load. There is also
**no `prefers-color-scheme` fallback** in `theme.css`; dark exists only under
`:root[data-theme="dark"]`, so a student whose OS is dark gets a light app until they
find a moon glyph in a sidebar that is hidden on their phone.

### 2.9 Loading states don't match what loads

`primitives.tsx` docblock: *"Loading that shows the SHAPE of what is coming... it says
'a list of companies is loading' rather than 'something is loading'."* Correct
principle. `CompanyShellFallback` then renders `SkeletonRows` — an avatar circle plus
two text lines, i.e. **the shape of a search result row** — while waiting for a 44px
display heading, a four-column stat rail and a two-column reading layout. The page
visibly jumps on arrival, which is the exact failure the component was written to
prevent.

---

## 3. The home page

**There is no home page.**

`standalone.tsx`:

```tsx
<Route path="*" element={<Navigate to="/companies" replace />} />
```

`/` does not render anything. It silently redirects to the company search. So do
`/m01`, `/dashboard`, `/settings`, `/profile`, and every typo. A student who lands on
the root of the app is dropped into a search box for one feature of nineteen with no
explanation of what the product is, no sense of what else exists, no session history, no
"you have a drive in 6 days."

`@ai/core/lib/modules.ts` contains a complete 19-row `MODULES` registry with
`live: false` on eighteen of them and a written blurb for each. `Shell.tsx` contains a
finished `ModulePlaceholder` component. **Both are dead code.** The honest home page —
"here is the platform, this one works, these eighteen are coming" — is 90% written and
never mounted. That is the cheapest, highest-impact screen in the repo and it does not
exist.

### The redirection audit

| Route | Standalone (:5215) | Should be |
|---|---|---|
| `/` | → `/companies` | a real home / dashboard |
| `/companies` | ✅ search | ✅ |
| `/companies/:id` | ✅ overview | ✅ |
| `/companies/:id/questions` | ✅ | ✅ |
| `/companies/:id/prep` | ✅ | ✅ |
| `/companies/:id/experiences` | ✅ | ✅ |
| `/companies/:id/submit` | ✅ — **but loses the rail** (§4.6) | keep company context |
| `/companies/:id/sources` | ✅ — **admin screen in the student's nav** (§4.7) | staff-gated |
| `/mock`, `/practice`, `/plan` | ✅ honest handoff page | ✅ (best screen in the repo) |
| `/m01` … `/m19` | **silently → `/companies`** | `ModulePlaceholder` |
| `/companies/does-not-exist` | error card "Is the API running on port 8115?" | a real 404 |
| anything else | **silently → `/companies`** | a real 404 |

Two specific sins. **One:** an unknown route silently redirecting to a feature page is
worse than a 404 — the student's URL changes under them and they never learn they
mistyped. **Two:** a *not-found company* renders the *server-is-down* error card
(`CompanyShellFallback` collapses `isLoading || error || !data` into one branch), so a
404 and a dead backend are the same screen. The copy — "Is the API running on port 8115?
`start_company.bat`" — is **a developer instruction shipped to students.** It is on the
search page too. That is the most literally unfinished string in the app.

---

## 4. M15 — Company Guider *(the only module with a UI)*

Seven screens, real, thoughtful, and the best work in the repo. Which is why it gets the
harshest read.

### 4.1 The shell — `ui/AppShell.tsx`

**Positioning.** A 240px dark rail (`w-60`, `bg-rail` `oklch(0.235 0.017 264)`), sticky
full-height, holding logo, ⌘K trigger, company context, section links, module label.
Content column `max-w-4xl` with `px-10 py-12`. The reasoning in the docblock is
genuinely good: the rail holds the *company*, so every screen doesn't have to repeat it
as a heading.

**The fatal flaw:**

```tsx
<div className="sticky top-0 hidden h-screen w-60 ... md:flex">
```

`hidden md:flex`. **Below 768px the entire rail is gone — and with it every section link
and the company context.** The mobile bar that replaces it contains exactly three
things: a wordmark, "⌕ Find", and the theme toggle. **No navigation.**

So on a phone, from a company overview page, there is no way to reach *What they ask*,
*Student experiences*, *I gave this drive*, or *Official sources*. Four of six sections
are unreachable. The only survivors are whatever inline links happen to exist — `/prep`
via "Open →" and `/submit` via a sidebar panel that, as §4.3 shows, has itself been
pushed to the bottom of the page.

This is a placement-prep tool for Indian engineering students. The device is a phone.
The module's own §8 has a **Mobile** paragraph. Nobody opened it at 375px.

**Font.** Rail labels `text-sm` (14px) `rail-ink-soft`, 5.79:1 — fine. Module label
`.provenance` 11px mono at ~4.4:1 on rail — marginal. Disabled sections at
`text-rail-ink-soft/50` = **2.45:1** — and those are precisely the items that teach
("Needs at least three reports"). Unreadable teaching is not teaching.

**Colour.** `bg-rail` at L=0.235 against a canvas at L=0.982 is a hard, high-contrast
vertical split. It reads less "editorial" than "admin console, circa Bootstrap 3
sidebar." The stated rationale — "pins the chrome to one edge and lets the reading
column be the only bright thing" — is sound in principle, but at 240px wide and
near-black it dominates a 1366px laptop screen, which is the modal student display. A
warmer, lower-contrast rail (L≈0.32) or a light rail with a strong right border would
land the same idea without the 2011 admin-panel association.

**Other.** ⌘K palette: no focus trap, no focus restoration on close, `role="dialog"` on
a div whose input is a plain `<input>` — no `role="combobox"`, no
`aria-activedescendant`, no `aria-controls`. Arrow-key navigation is invisible to a
screen reader. `⌘K` is displayed literally in the `<kbd>` on Windows, where the key is
Ctrl (the handler correctly accepts both; the label lies). Hint row reads "↑↓ move · ↵
open · esc close" in 11px at 3.95:1.

### 4.2 `/companies` — Company Search

**Page.** Eyebrow → 44px display headline "What does this company actually ask?" →
subhead → search input → recent → all companies. Rows: initials avatar, name, sector ·
hq · size, aliases, `→`.

**Positioning.** `max-w-2xl` header over a full-width list — good asymmetry. But
`text-display` at 2.75rem is a fixed size with **no responsive step-down**; on a 375px
phone the headline wraps to three lines and consumes the first screen before the search
box appears. Add `clamp()` or `md:` variants.

**Font.** Headline 44px `-0.03em` in — as established — Segoe UI, not Inter. The `⌕`
prefix glyph inside the input is tofu on Windows. The `/` keyboard hint is a nice touch
and correctly scoped to non-input focus.

**Colour.** Restrained and correct: ink, ink-soft, one brand accent on hover. The hover
treatment (`group-hover:border-brand-line`, arrow translate `0.5`) is the most modern
moment in the app. Row separators at 1.26:1 — the list looks like unspaced text rather
than a list.

**Other.** `autoFocus` on a `type="search"` input fires the on-screen keyboard the
instant a phone loads the page, covering the results it just rendered. Remove it below
`md`. `recent` is computed as `data.filter(c => recentIds.includes(c.id))` — it only
shows recents that happen to be in the *current* result set, and it does not preserve
recency order, so "Recently opened" silently disappears the moment you type. The
docblock promises the list shows "how much evidence it holds on each company *before*
you click" — **the report count is not rendered in the row.** The page's stated reason
for existing is not implemented.

### 4.3 `/companies/:id` — Overview

**Page.** h1 company name → assembled-date → `DependencyAlert` → 4-stat rail →
two-column `WithRail`: sections left, Start Here / Add-to-corpus / How-it-felt right.

**The mobile inversion.** `WithRail` renders `{children}` then `<aside>{rail}</aside>` in
a `lg:grid-cols-[1fr_17rem]`. Below `lg` it is one column — **children first**. So on a
phone the order is: process, eligibility, compensation, tips, culture, growth,
about-the-company, your-preparation … *and then* Start Here.

M15 §8, verbatim: *"⚡ What you need to know — **START HERE, above everything**"* and
*"**Mobile:** START HERE fills the first screen."*

It is dead last. The one element the specification puts above everything is below
everything on the device the spec names. Fix: `order-first lg:order-none` on the aside.

**Positioning.** `StatRail` is `grid-cols-2 sm:grid-cols-4` with
`border-l border-line pl-3.5 first:border-l-0`. On the 2-column mobile layout, `first:`
only clears item 1 — **item 3 keeps a left border at the start of row two**, a divider
hanging in space. Needs `[&:nth-child(2n+1)]:border-l-0 sm:[&:nth-child(2n+1)]:border-l`.

**Font.** h1 at `text-display` — a long name ("Tata Consultancy Services") wraps to
three 44px lines on mobile. Stats at `text-title` (28px) with `data-numeric` — correct
instinct, undermined by the tabular-figure fallback problem in §2.1.

**Colour.** This is the page where the palette breaks down. A single viewport can
contain: brand-soft Start Here panel, `confirmed` green stat, `reported` amber stat,
`contested` red tray, `company` purple block, plus `reported-soft` for the thin-data
warning. **Six hues, all semantic, all shouting.** The theme file's claim — "colour
reserved almost entirely for verification state" — holds token-by-token but collapses in
aggregate, because the page renders *every* verification state simultaneously. The result
reads like a status dashboard, not "a document with citations." Consider: verification
colour only on the badge, never on the surrounding surface.

**Other.** `ProcessStepper` is genuinely good — numbered rounds, duration right-aligned,
hairline separated. `page.preparation.weakest[0]` is indexed with no guard; if `weakest`
is `[]` this renders an empty `<strong>` mid-sentence. Two different "go to submit"
affordances on one page (sidebar panel, empty-state button) styled differently — one
hand-rolled `<Link>` with inline classes, one `Btn`.

### 4.4 `/companies/:id/questions` — What they ask

**Page.** The strongest screen. Topic count bars, gap-matched questions in a brand tray
under "Start with these — your weakest topics," then confirmed, then `ContestedFact`,
then `CommunityTray`. The information architecture correctly encodes the module's
ethics: personalisation reorders, it never promotes a rumour.

**Positioning.** `CountBar`: `w-28` label / flexible track / `w-16` count. At 375px that
leaves ~90px of bar — every topic looks the same length. Stack the label above the bar on
mobile.

**Font.** "Start with these" is `<h4>` — skips `h3` (§2.5) — at
`text-xs uppercase tracking-wide`, i.e. 12px caps in a fallback face. The `reason`
beneath it is `.provenance`, 11px, 3.95:1, on `brand-soft`. The explanation of *why the
order changed* — which the docblock calls essential — is the hardest text on the page to
read.

**Colour.** `CountBar` fills with `bg-confirmed` (green). Green means *confirmed* in this
design system. Here it means *frequency*. That is a direct violation of the platform's
own colour contract, in the module that wrote the contract. It should be `ink-soft` or
`line-strong` — a count is not a verification state.

**Other.** `TopicFrequencyBars.tsx` exists, exports `topicCounts` and a full component,
and **is imported by nothing**. `QuestionsPage` re-implements `topicCounts` locally and
uses `CountBar` instead. Two implementations of the same chart, differing in bar height
(h-2 vs h-1.5), label width (w-32 vs w-28) and fill colour (brand vs confirmed). Delete
one.

### 4.5 `/companies/:id/prep` — Your preparation

**The worst bug in the module.**

```tsx
<CountBar label={topic} count={Math.round(score * 100)} max={100} />
```

`CountBar` renders its right column as:

```tsx
{count} {count === 1 ? "report" : "reports"}
```

`page.preparation.per_topic` is a **mastery score in [0,1]**. So a mastery of 0.62
renders as:

> **arrays  ▓▓▓▓▓▓░░░░  62 reports**

There are not 62 reports. There are, per the stat beside it, three. The page then
captions it: *"Coverage bars, not a readiness score. A single number like '62% ready' is
the most memorable thing on a page and the least defensible."* — while displaying a
number derived from exactly that percentage, mislabelled as evidence, in a module whose
entire identity is **"counts, never percentages"** and **"if you cannot show the
evidence, do not show the number."**

This is not a styling nit. It is the product's core promise inverted by a prop mismatch,
on the personalised screen, and it will be the first thing a sharp examiner notices.
`CountBar` needs a `unit` prop, or prep needs its own `CoverageBar`.

**Positioning.** The Start Here panel gets a proper full-width treatment here (`p-5`),
which is correct — and makes the overview's cramped `p-4` sidebar version look like the
mistake it is.

**Font.** `TalkingPoint` prompt at `text-section` (17px) in quotes — good. The "Company
says" badge is `text-[11px]` — an arbitrary one-off outside the type scale. Grep the
codebase and you find `text-[11px]`, `text-[10px]`, `text-2xs`, and `.provenance` all
meaning roughly the same size with different provenance. The "real modular scale" has
four competing small sizes.

**Colour.** `TalkingPoint` can render `company-soft` purple surface + `brand-line` left
rule + `contested-soft` "Don't say" box **in one card**. Three semantic hues in 120px of
vertical space. It reads busy in a way the rest of the module doesn't.

**Other.** The `border-l-2 border-brand-line pl-3.5` for "our suggested framing" is the
right idea — visibly marking the one generated block — and it is undercut by the caption
being 11px at 3.75:1.

### 4.6 `/companies/:id/submit` — Submission form

**This screen is from a different application.** It is the only page that imports none of
`Section`, `Panel`, `Btn`, `BtnLink`, `Empty`, or `Stat`.

| | Rest of M15 | This page |
|---|---|---|
| heading | `text-title` (28px) | `text-xl` (20px) |
| radius | `rounded-md` / `rounded-panel` | `rounded` (4px) |
| buttons | `<Btn>` | 4 different hand-rolled `<button className>` |
| structure | `<Section>` with rule-label | bare `<h1>` + `<form>` |
| submit CTA | `Btn` `px-3.5 py-1.5` | `px-5 py-2` |

**Every input on it has no background** — `bg-surface-raised` (§2.3) — so fields are
defined solely by a 1.26:1 border. On a laptop at moderate brightness the form is close
to invisible as a form.

**It renders `<AppShell>` with no `sections` and no `context`.** You arrive here from a
company page; the rail throws away the company name, the report count, and all six
section links. The user's sense of place evaporates at the exact moment they are being
asked for a three-minute favour.

**Copy contradiction:** the rail and every CTA say "I gave this drive" / "three
minutes"; the h1 says "Two minutes?"; `CompanyPageView` says "Three minutes of your
time"; `ReportClaim` says "about three minutes." Pick a number.

**Other.** The `ratings` state declares four aspects (`interviewer_behaviour`,
`mentorship`, `work_life`, `overall`) and the form renders **two** — `mentorship` and
`work_life` are posted as permanent `null`, and `ExperiencesPage` then aggregates a "How
it felt" panel over aspects the form can never collect. Topic chips are
`px-2 py-0.5 text-xs` ≈ 22px tall; §8 says "thumb-optimised with large chips" and WCAG
says 44px. Likert buttons are `h-7 w-7` = 28px — same failure, same paragraph of the
spec. No client-side validation, no unsaved-changes guard, and on success it navigates
away with **no confirmation** that anything was recorded.

### 4.7 `/companies/:id/experiences` — Student experiences

**Page.** Outcome badge, round summary, named/anonymous, date, verbatim blockquote, tip,
Helpful button. Cleanest screen in the module.

**Positioning.** No truncation. §8: *"Experience cards truncate to three lines with 'read
more'."* A 600-word narrative renders in full, so three verbose reports and the page is a
wall. On mobile it is unnavigable.

**Font.** Blockquote at `text-sm` (14px) with `text-pretty` — this is the "Quora value
that claim extraction destroys," per the docblock, and it is set two steps *smaller* than
the surrounding UI copy. The most valuable content on the page is the smallest. Should be
16px+ with a reading measure.

**Colour.** Outcome tones map correctly to the verification palette — but they are
*outcomes*, not verification states. "selected" renders in `confirmed` green;
"rejected_r2" in `reported` amber. That reuses the trust palette to mean
success/failure, which is precisely the semantic collision `@ai/core`'s own mastery-token
comment warns against ("'Confirmed' and 'strong' are different claims... sharing a token
is how a later change to one silently restyles the other").

**Other.** The Helpful button is a `<Btn>`, not a toggle — no `aria-pressed`, no
optimistic state, no indication you already pressed it, and nothing stops a double click.
§8 explicitly requires "a real toggle button with an accessible name and pressed state."
Not implemented.

### 4.8 `/companies/:id/sources` — Official sources

**This is an internal curation console mounted in the student's navigation rail.**

`companySections()` adds "Official sources" for every visitor with no gate. The page lets
anyone edit the company's five canonical URLs and press **"Fetch now"**, firing an
outbound crawl. It then displays a request log with status codes and robots.txt refusals.

The docblock's argument — "a promise you cannot see the state of is a promise nobody is
keeping" — is a good argument for *transparency*, and it is not an argument for putting a
**write-capable admin form** in a student's nav. A visible read-only compliance panel is
the design that satisfies the stated goal. As built, it is the one screen that would
embarrass a demo.

**Positioning / Font / Colour.** Actually the most competent layout in the repo —
labelled rows, a real `<table>` with `overflow-x-auto`, mono URLs at `text-xs`, status
pills in the verification palette. Which makes the placement worse, not better: effort
spent on the wrong audience while the student's submission form (§4.6) has no
backgrounds.

**Other.** No `aria-live` on the fetch result. No confirmation before a network action.
Fields have no URL validation. The 20-row `.slice(0, 20)` cap is silent — no "showing 20
of N."

### 4.9 `/mock`, `/practice`, `/plan` — Handoff

**The best screen in the repository, and the only one I would demo unchanged.**

It names the module, states what it would have done, then renders the config M15 actually
assembled — round format with corroboration counts, gap-ranked topics. It turns a dead
end into a handover. The idea that an unbuilt dependency should *show its contract* is
genuinely original and it is the strongest argument in the whole frontend that this is a
designed system rather than a demo.

**Criticism, because it earns a real one:** it does not use `AppShell`. Bare
`<main className="mx-auto max-w-2xl px-6 py-16">` — no rail, no theme toggle, no footer,
no way back except two in-page links. Navigating from a company page to "Practise this
format →" drops the entire chrome, which feels like leaving the app. It should render
inside `AppShell` with the company's sections intact.

---

## 5. M01–M14, M16–M19 — the eighteen with no UI

For each: the route status, and what the §8 specification commits to that the current
design layer **cannot deliver as written**. This is the honest gap — not "unbuilt," but
"unbuildable without fixing §2 first."

### M01 — Resume Ingestion & Claim Extraction
**Route:** `/m01` → silently redirects to `/companies`.
**Positioning.** §8's `PdfHighlightViewer` (click a claim → the original PDF scrolls and
highlights that bbox) is the best trust idea in any module spec. It needs a split
viewport, which the current `max-w-4xl` single-column `AppShell` has no layout for.
Nothing in `primitives.tsx` supports a resizable two-pane.
**Font.** Risk-band `ClaimCard` copy has no size assigned anywhere; it will default to
the same 15px body as everything else, and the "one thing to fix first" card will read
identically to a fact row.
**Colour.** §8 says risk bands use "colour **and** an icon **and** a word." There is no
icon set (§2.7), so this ships as emoji, and there are **no risk-band tokens** in core —
it will either reuse the verification palette (making a risky resume claim look like a
contested company fact) or invent a fourth palette.
**Other.** `j/k/Enter/e` keyboard nav is specified; nothing in the codebase has a
roving-tabindex pattern to copy. The sticky mobile "one thing to fix" card is the same
`order-first` problem as §4.3, unsolved.

### M02 — JD Parser & Coverage Planner
**Route:** `/m02` → `/companies`.
**Positioning.** `CoveragePreview` with adjust sliders; no slider primitive exists.
**Font.** Inferred requirements at "70% opacity + dotted underline." At `ink-soft`
7.07:1 × 0.7 that lands near 4.4:1 — marginal; at `ink-faint` it is a repeat of the
`.is-stale` disaster (§2.2b).
**Colour.** The spec's best rule — *"'Not measured' must look different from 'weak'... If
a designer ever unifies these, the fairness property breaks"* — is already at risk:
`--color-mastery-weak/ok/strong` exist in core but **have no dark-mode values**, and the
`.mastery-hatch` texture uses `--color-line-strong`, which in dark mode is `oklch(0.40)`
against a `0.195` surface — a hatch that barely resolves.
**Other.** The amber non-blocking eligibility banner is right, and `reported-soft` is the
correct token. It'll work if built.

### M03 — GitHub Analyzer & Authorship Forensics
**Route:** `/m03` → `/companies`.
**Positioning.** `DecisionList` needs syntax-highlighted snippets; no code-block styling
exists in either stylesheet — no `pre`, no `code` treatment beyond an inline
`rounded bg-surface-sunken px-1` used ad hoc in two files.
**Font.** Snippets render in the mono stack, i.e. **Courier New on Windows** (§2.1). Code
review in Courier New is the single most dated thing a 2026 UI can do.
**Colour.** §8 requires "syntax highlighting meets contrast requirements in both themes."
There is no syntax palette, no dark variant, and `--shadow-raised` is unmapped for dark —
a floating code panel will have no separation.
**Other.** The copy rules (never *plagiarism/copied/fake*; contribution as a range) are
excellent and enforceable in review. Keep them.

### M04 — Candidate Skill Graph & Memory Core
**Route:** `/m04` → `/companies`.
**Positioning.** `MasteryBar` already ships in `@ai/core` — the only other module
component that exists. §8 correctly puts it in core. But `MasteryMap` is specified as "a
real `<table>` with prerequisite depth as a **column**", and `primitives.tsx` has no
table styling; `OfficialSourcesPage` hand-rolls the only table in the app.
**Font.** The "what I remember about you" screen is a reading list of sentences. It needs
a prose measure (~65ch) and the app's only container is a `max-w-4xl` grid.
**Colour.** Three measured states = two hues + a texture. Correct and well-argued — and,
as noted, **undefined in dark mode**. Build the dark tokens before this screen, not after.
**Other.** The three-different-deletes table is the best responsible-AI thinking in the
plan. The `✕` affordance will be an emoji-adjacent glyph without an icon set.

### M05 — Question Intelligence
**Route:** `/m05` → `/companies`. `/practice` → the handoff page (correct).
**Positioning.** `DifficultyPip` — "three dots with a relative label. Never a number." A
three-dot pip is 20×8px; there is no primitive, and it will be built inline in whichever
module renders a question first, then copy-pasted.
**Font.** The bank console is a dense internal table. At 15px body with 1.26:1 rules it
will be unreadable at the density the ASCII mock implies.
**Colour.** The console's `⚠ thin` / `⚠ drifted` markers need a warning treatment
distinct from `reported` (which means "one student said this"). Another palette collision
waiting to happen.
**Other.** `FlagQuestionButton` is specified as always-present. M15 already built the
equivalent (`ReportClaimButton`) as an 11px dotted-underline link at 3.75:1 — do not copy
that treatment.

### M06 — Mock Interview Engine
**Route:** `/m06` → `/companies`. `/mock` → handoff (correct, and it already renders the
config M06 would receive — genuinely good).
**Positioning.** `InterviewStage` is a full-bleed, chrome-less surface. `AppShell` has one
layout: rail + `max-w-4xl` column. There is no immersive/focus mode, and there is no plan
for how the rail behaves during a live session.
**Font.** The live transcript is the highest-stakes reading surface in the platform — a
student reads it under time pressure — and the current body size is 15px in a fallback
face with `line-height: 1.6`. It needs its own scale.
**Colour.** The state table (thinking / listening / processing / barge-in / degraded) is
excellent and needs **five states that are not verification states**. Sixth palette. The
design system has no answer for "transient session state" and must grow one before M06,
M11 and M14 each invent their own.
**Other.** "Silence held (deliberate) → nothing changes" is the best line in the entire
spec set. Protect it from a well-meaning developer adding a spinner.

### M07 — Live Coding Surface & Auto-Judge
**Route:** `/m07` → `/companies`.
**Positioning.** Monaco + a test panel needs a resizable split. Same missing layout as
M01/M03.
**Font.** §8 specifies "Font ≥ 14px, high-contrast theme in both light and dark" for the
editor. Monaco ships its own themes, which will not match `--color-*` at all — the editor
will look like a foreign object embedded in the page unless a theme is authored from the
tokens. Budget for it.
**Colour.** Test pass/fail will reach for `confirmed`/`contested`. A failing test is not a
*contested claim*. Seventh collision.
**Other.** "Never lock the editor during a run" and "Autocomplete OFF" are correct and
non-obvious. The `< 768px` exclusion with an honest plan-preview message is the right call
and the only place in the plan that handles mobile by *refusing* — which is more honest
than M15's current approach of shipping a broken one.

### M08 — System Design Canvas
**Route:** `/m08` → `/companies`.
**Positioning.** React Flow full-bleed. Same missing immersive layout.
**Font.** Node labels inside a canvas at 12–13px; if the sans stack is unresolved, node
text metrics differ per OS and auto-layout (dagre) produces different diagrams on
different machines. A real, subtle consequence of §2.1.
**Colour.** Node kinds (client/LB/cache/queue/store) need a *categorical* palette — the
eighth distinct colour system, and the first one that is genuinely non-semantic. This is
the module that should force the design system to separate "semantic state" from
"category," and nothing currently does.
**Other.** The structured text mode as a true alternative is excellent. Build it first,
actually — it is cheaper and it is the accessible path.

### M09 — ML / Research Viva
**Route:** `/m09` → `/companies`.
**Positioning.** `MaterialSplitView` with tabs; no tab primitive exists anywhere.
**Font.** LaTeX preview + a real `<table>` for results. The `tabular-nums` intent in
`theme.css` is exactly right here and exactly what the unloaded font breaks.
**Colour.** `HighlightedCell` ("Table 3 row 2 highlights and scrolls into view") needs a
highlight token. `brand-soft` at `oklch(0.962 0.024 264)` is only ~1.03:1 against canvas —
an invisible highlight. Needs a real one.
**Other.** "This must not be fiddly" about the maths editor is the correct instinct and
the one most likely to be ignored under deadline.

### M10 — Aptitude & Online-Assessment Engine
**Route:** `/m10` → `/companies`.
**Positioning.** Single-column, `≥48px` option targets, fully mobile-supported. **This is
the one module whose §8 mobile paragraph is unambiguous and buildable** — and M15 has
already demonstrated that mobile paragraphs get ignored (§4.1, §4.3, §4.6).
**Font.** "Font scaling to 200% without layout breakage." Nothing in the current codebase
is tested at 200%; `w-28` / `w-16` / `w-60` fixed widths in `CountBar` and the rail break
immediately.
**Colour.** "No colour-only signalling anywhere (the timer uses shape + text as well as
colour)" — correct. The timer needs an urgent state that is not `contested` red.
**Other.** Absolute-time-based timer with silent resync is the right architecture. DI
charts as SVG + adjacent `<table>` is the accessibility high point of the plan set.

### M11 — Voice & Conversation Engine
**Route:** `/m11` → `/companies`.
**Positioning.** Overlay indicators over the M06 stage. No overlay/portal layer exists —
both current modals hand-roll `fixed inset-0`, neither traps focus (§4.1).
**Font.** Captions are the primary channel for deaf/HoH users. Word-by-word partials with
"low-confidence words in a lighter weight" — in the current palette "lighter weight" means
`ink-faint` at **3.75:1**, which for the *primary* channel is unacceptable. This needs its
own token, not a reuse.
**Colour.** Amplitude ring, connection badge, barge-in duck. Transient state again (see
M06). And `prefers-reduced-motion` is already handled in core's base layer — good, keep
it.
**Other.** "Processing (< 800 ms): nothing changes" — correct, and it will be the first
thing someone "fixes."

### M12 — Multimodal Analysis Suite
**Route:** `/m12` → `/companies`.
**Positioning.** Rule 1 — "Presence is a visually separate section... impossible to
confuse with the technical score." The only separation vocabulary the system has is a
1.26:1 hairline (§2.2c). **Invisible separation cannot satisfy a fairness requirement.**
This module cannot be built correctly until `--color-line` is fixed.
**Font.** A persistent "not scored" label. In the current scale that lands as
`.rule-label`: 11px caps at 3.75:1 — a fairness-critical label at sub-AA contrast.
**Colour.** No emotion words, CI-greppable. Excellent. But the presence section needs a
visual language that reads as "measured but not scored," and the only non-hue texture in
the system is `.mastery-hatch`, which is spoken for.
**Other.** The live "you're backlit" banner is a genuinely thoughtful touch.

### M13 — Evaluation Engine
**Route:** `/m13` → `/companies`.
**Positioning.** `ScoreRow` — "dots + word, never a bare number." The rater workbench is
explicitly desktop-only with an honest small-screen message; that is the right call and
the second place in the plan set that refuses rather than degrades.
**Font.** The ASCII mock of the workbench implies a dense keyboard-first table. Anchors
"visible at the point of decision" means a lot of small text — at 11px/3.75:1 raters will
misread anchors, and rater noise is the module's whole risk model.
**Colour.** `AgreementBadge` is a fourth state alongside confirmed/reported/contested and
must not reuse them: "evaluators disagree" ≠ "students disagree."
**Other.** Voice-transformed audio + pseudonymised transcript at AC-13.15 [GATE] is the
right call and, as the spec says, impossible to retrofit. The `EvidenceDrawer` on mobile
(44px play target, stacking checklist) is specified — hold it to that, given M15's record.

### M14 — Group Discussion Arena
**Route:** `/m14` → `/companies`.
**Positioning.** `ParticipantStrip` horizontal-scroll on mobile, transcript takes the
screen. Buildable.
**Font.** Speaker-attributed live captions — same primary-channel legibility problem as
M11, same fix.
**Colour.** Per-participant avatar rings need a **categorical** palette (see M08),
distinguishable at ring-thickness for colour-blind users, plus an overlap amber that is
not `reported`.
**Other.** "Nobody speaking (real silence) → No prompt, no nudge. This is the entry
moment" — correct and brave. "The debrief is private by default" and never showing
individual quality scores in a shared room is the right social design.

### M16 — Counselor, Study Plan & Readiness Forecast
**Route:** `/m16` → `/companies`. `/plan` → handoff (correct).
**Positioning.** `TrajectoryChart` with a projection band and rubric-version markers.
There is no chart layer in the frontend at all — `CountBar` is a `<span>` with a width
percentage, which is the entire data-visualisation capability of this codebase.
**Font.** "Why this?" one-liners on every plan item — at `.provenance` they would be
3.75:1, and this is the copy the spec says adherence *depends* on.
**Colour.** `triage` amber banner "different copy register" and regression "neutral
framing, never alarm" — the palette's `contested` red is too loud for a regression and
`reported` amber is already spoken for. Needs thought.
**Other.** "Evidence playback everywhere" — every quoted moment has a ▶ playing 8s of the
student's own audio. That is the mechanism that makes the module credible, and there is no
audio player primitive anywhere.

### M17 — Communication Coach
**Route:** `/m17` → `/companies`.
**Positioning.** The `FusedTimelineChart` is called "the module's signature component" and
must "render legibly on a phone." A time-proportional horizontal chart with content hits
above the axis and delivery events below, on a 375px screen, with no chart layer and a
track that currently gets ~90px on mobile (§4.4). This is the hardest unbuilt component in
the plan and it has the least support beneath it.
**Font.** "Improvement is celebrated with the number: *6.1 → 4.3*" — a numeric callout
with no size in the scale. `text-title` is the closest and it is 28px, the same as a stat.
**Colour.** Content-above / delivery-below needs two channel colours that are not
verification states. Ninth collision.
**Other.** The copy rules (observation → consequence → action; never "you're bad at X";
`english_is_not_the_issue` prominent when true) are the best copy discipline in the plan
set.

### M18 — Integrity & Anti-Impersonation
**Route:** `/m18` → `/companies`.
**Positioning.** *"No integrity information appears anywhere near a score. Separate
section, separate visual language, ideally a separate page."* Again: separation is
currently a 1.26:1 hairline. And `RecordingIndicator` must be "always visible — top bar,
red dot, the word 'Recording'." **`AppShell` has no top bar on desktop** — the chrome is a
left rail — and no persistent slot for a session-wide indicator. The component the spec
calls unmissable has nowhere to live.
**Font.** Neutral copy — *"a 22-second gap where the window wasn't focused"* — at body
size, not fine print. Do not let this become `.provenance`.
**Colour.** A red dot that is not `contested` red. Red is already "reports disagree."
**Other.** "Appeal is one tap from any flag," and the staff view must make it impossible
to see a flag without its appeal status. Good, enforceable rules.

### M19 — Reports, Evidence Ledger & Dashboards
**Route:** `/m19` → `/companies`.
**Positioning.** *"the report is designed mobile-first — students read it on a phone, on a
bus, immediately after the session. The one-line card and the next action must fit the
first screen."* This is the exact commitment M15 made in its own §8 and broke (§4.3,
START HERE last on mobile). Given that precedent, treat this as the highest-risk line in
the plan.
**Font.** `ReportHeadline` — "one honest sentence, specific to this session. Never 'Great
job!'" — is the most-read string the platform produces and has no size in the scale. It
should be the second display size, and there is only one.
**Colour.** `WeakAreaHeatmap` needs a **sequential** ramp; the system has only categorical
semantic hues. A heatmap built from `confirmed → reported → contested` would encode "weak
areas" in the trust palette, which is the tenth and worst collision.
**Other.** "Every number is tappable → evidence" is Rule 3 made literal, and it is the
right north star. `k ≥ 20` cohort suppression and the jargon-free family explainer are
both excellent. PDF export must be *tagged* — a real, easily-skipped requirement.

---

## 6. What actually makes it feel dated — ranked

Not opinion. Ranked by how much each contributes to the "outdated" read.

1. **The mono font is Courier New on Windows** (§2.1). Every date, count and source in the
   product. Nothing signals "2011" harder.
2. **Nothing has visible edges** — hairlines at 1.20–1.26:1 with shadows disabled (§2.2c).
   Reads as unstyled, not as restrained.
3. **Emoji as the icon system** (§2.7), including a tofu `⌕` on Windows.
4. **No home page** (§3) — the app opens on a search box for one feature.
5. **The display face is Segoe UI wearing Inter's tracking** (§2.1) — subtly wrong
   letterfit at 44px, which the eye reads as "amateur" without knowing why.
6. **A near-black 240px sidebar** (§4.1) — the strongest visual association available is a
   2013 admin template.
7. **Dark mode is half-built** — broken primary buttons, no `prefers-color-scheme`, a
   guaranteed white flash on load (§2.2a, §2.8).
8. **Six semantic hues on one screen** (§4.3) — reads as a status dashboard, which is the
   aesthetic the theme file explicitly says it is avoiding.

---

## 7. Fix order

**Ship-blocking — half a day, fixes the "outdated" verdict outright**

1. Self-host Inter + a real mono (JetBrains Mono / IBM Plex Mono); preload woff2.
2. Add `--color-surface-raised` to both themes. Four components stop being transparent,
   including the source popover and the whole submission form.
3. Add `--color-on-brand` and use it. Fixes every primary button in dark mode
   (2.51 → pass).
4. Raise `--color-line` to ≥ 3:1 against `surface`. The design gets edges.
5. Raise `.provenance` and `.rule-label` to `ink-soft` (7.07:1), 12px. Drop `.is-stale` to
   opacity `0.85` and rely on the badge for the message.
6. Render the rail's sections in the mobile bar — a sheet or a horizontal scroller. Four
   of six routes stop being unreachable on a phone.
7. `order-first lg:order-none` on `WithRail`'s aside. START HERE returns to the top on
   mobile.
8. `CountBar` `unit` prop. "62 reports" stops being a lie.

**Next — one day**

9. Mount a real home page from the `MODULES` registry + `ModulePlaceholder` that already
   exist. Add a real 404. Stop silently redirecting unknown routes.
10. Replace all emoji with an inline SVG set.
11. `useId()` for every hardcoded id in `@ai/core`.
12. `SubmissionFormPage` rebuilt on `Section` / `Panel` / `Btn`; 44px tap targets; render
    all four rating aspects or delete two from the payload.
13. Apply the theme in an inline `<head>` script; add `<meta name="color-scheme">`; add a
    favicon and a description; retitle the tab for humans, not module codes.
14. `sources` behind a staff flag. Ship a read-only compliance panel to students.
15. Delete `TopicFrequencyBars.tsx`. Delete or adopt `@ai/core`'s `Layout`.
16. Focus trap + restore + Escape on both modals.
17. Replace the "Is the API running on port 8115? `start_company.bat`" copy with something
    a student can read. Split 404 from 500.

**Before the next module gets a UI — non-negotiable**

18. Extend the token set with the things ten specs need and none of them have: **transient
    session state** (M06/M11/M14), a **categorical** palette (M08/M14), a **sequential**
    ramp (M19), an **evaluator-agreement** state (M13), and dark-mode values for
    `--color-mastery-*` and `--shadow-raised`.
19. Add the missing layout primitives: split-pane, tabs, table, chart, audio player,
    immersive/focus mode, and a portal layer with a real focus trap. Ten of the eighteen
    unbuilt §8 specs are blocked on one or more of these.
20. Decide `@ai/core` owns chrome, or M15 does. Right now both do and they disagree on
    every value.

---

## 8. What is genuinely good — and should not be lost in a redesign

Being fair, because there is real quality here and most of it is invisible in a
screenshot.

- **The handoff page** (§4.9). Showing the config an unbuilt dependency *would* have
  received is an original idea and the strongest evidence the system is designed.
- **`CommunityTray` / `ContestedFact`.** Segregating single-source claims into a real
  `<section>` with a real heading, and showing both sides of a contested fact with counts,
  is a trust model most commercial products do not attempt.
- **Counts, never percentages.** The reasoning — at n=11 a percentage invents precision and
  students read "70%" as a property of the company — is correct and rare. (Which is why
  §4.5 breaking it matters so much.)
- **"Never a bare spinner."** `Spinner` takes a *required* label. Enforcing a UX rule in a
  type signature is the right way to make a principle survive contact with a deadline.
- **Dimmed-with-a-reason over hidden.** "Needs at least three reports" teaches; a hidden
  link teaches nothing.
- **The refusal to show a readiness score.** *"A single number like '62% ready' is the most
  memorable thing on a page and the least defensible."* Correct.
- **The docblocks.** Every non-obvious decision carries its reasoning. This is the most
  maintainable frontend I have read in a student project, and it is why this critique could
  be this specific.

The problem is not the thinking. The problem is that the thinking stopped at the CSS token
boundary, and the last 15% — the font file, four hex values, one `order-first`, one prop
name — is the entire difference between "well-argued prototype" and "product."

---

*Every ratio in this document was computed from the oklch values in `theme.css` and
`@ai/core/src/styles.css` via oklch→sRGB→WCAG 2.1 relative luminance. Every "does not
exist" was verified with `find` / `grep` against the working tree at commit `13611fe`.*
