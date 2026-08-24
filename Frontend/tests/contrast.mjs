/**
 * The contrast contract.
 *
 *   node tests/contrast.mjs          (or: npm run test:contrast)
 *
 * ── Why this exists ─────────────────────────────────────────────────────────
 * Every accessibility defect in the UI review was arithmetic, and every one of
 * them shipped because the design was ARGUED rather than CHECKED. The
 * stylesheet said "colour reserved almost entirely for verification state" and
 * "hairlines instead of shadows" in confident prose, and meanwhile a dark-mode
 * primary button sat at 2.51:1, the class carrying every date and source count
 * sat at 3.75:1, a stale claim's age sat at 2.20:1, and the hairlines were at
 * 1.20:1 — invisible, which is why the page read as unstyled rather than
 * restrained. Nobody was careless. The numbers were simply never computed.
 *
 * So they are computed here, on every run, from the tokens that actually ship.
 * Core is read out of `node_modules`, deliberately: that is the resolved
 * dependency the browser gets, not the working copy in a sibling checkout.
 *
 * Two checks, and the first matters more:
 *
 *   1. THE CONTRACT — pairs that must hold, in light AND dark, with the reason
 *      each one exists. This is the part that catches a real regression.
 *   2. COMMENT ACCURACY — every inline `/* 5.01 : canvas *​/` recomputed. A
 *      ratio in a comment that is no longer true is worse than no comment,
 *      because the next person trusts it.
 *
 * No dependencies, on purpose: a check that needs an install is a check that
 * gets skipped.
 */

import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));

/* The order is the cascade order: core first, the module's layer on top. */
const SHEETS = [
  join(HERE, "..", "node_modules", "@ai", "core", "src", "styles.css"),
  join(HERE, "..", "frontend_M15_Company_Guider", "src", "ui", "theme.css"),
];

/* ------------------------------------------------------------------ */
/*  oklch -> sRGB -> WCAG 2.1 relative luminance                       */
/* ------------------------------------------------------------------ */

function oklchToRgb(L, C, hDeg) {
  const h = (hDeg * Math.PI) / 180;
  const a = C * Math.cos(h);
  const b = C * Math.sin(h);
  const l_ = L + 0.3963377774 * a + 0.2158037573 * b;
  const m_ = L - 0.1055613458 * a - 0.0638541728 * b;
  const s_ = L - 0.0894841775 * a - 1.291485548 * b;
  const l = l_ ** 3;
  const m = m_ ** 3;
  const s = s_ ** 3;
  const lin = [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
  ];
  return lin.map((v) => {
    const c = v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(Math.max(v, 0), 1 / 2.4) - 0.055;
    return Math.min(1, Math.max(0, c));
  });
}

const luminance = ([r, g, b]) => {
  const f = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
};

function contrast(fg, bg) {
  const [hi, lo] = [luminance(fg), luminance(bg)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

/** Foreground at `alpha` over an opaque background — what `.is-stale` does. */
const composite = (fg, bg, alpha) => fg.map((c, i) => c * alpha + bg[i] * (1 - alpha));

/* ------------------------------------------------------------------ */
/*  Token extraction                                                   */
/* ------------------------------------------------------------------ */

/*
  Comments are MASKED, not deleted: each is replaced by the same number of
  spaces. Every offset in the file therefore still points at the same character,
  which is what lets a claim comment be matched back to the exact declaration it
  annotates — and, below, to the theme that declaration sits in. Deleting
  comments shifts every subsequent offset and makes that impossible.

  It also removes any risk of a brace inside a comment confusing the matcher.
*/
const maskComments = (css) =>
  css.replace(/\/\*[\s\S]*?\*\//g, (m) => " ".repeat(m.length));

/**
 * Every dark rule body, by brace matching.
 *
 * BOTH markers, and the second one is the one that bites. Dark mode is applied
 * from two selectors: `[data-theme="dark"]` for an explicit choice, and
 * `:root:not([data-theme="light"])` inside `@media (prefers-color-scheme: dark)`
 * for the OS preference. Searching only for the literal `dark` attribute misses
 * the media-query copy entirely — and because that copy is NOT recognised as
 * dark, every one of its values leaks into the light map and the whole check
 * silently measures the wrong theme. Which is exactly what happened on the
 * first run of this file.
 */
function darkSpans(masked) {
  const out = [];
  const markers = ['[data-theme="dark"]', "@media (prefers-color-scheme: dark)"];
  for (const marker of markers) collectSpans(masked, marker, out);
  return out;
}

function collectSpans(masked, marker, out) {
  let from = 0;
  for (;;) {
    const at = masked.indexOf(marker, from);
    if (at === -1) break;
    const open = masked.indexOf("{", at);
    if (open === -1) break;
    let depth = 0;
    let i = open;
    for (; i < masked.length; i++) {
      if (masked[i] === "{") depth++;
      else if (masked[i] === "}" && --depth === 0) break;
    }
    out.push([open + 1, i]);
    from = i;
  }
}

const inSpans = (index, spans) => spans.some(([a, b]) => index >= a && index < b);

const DECL = /--([\w-]+)\s*:\s*oklch\(\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*(?:\/\s*([\d.]+)\s*)?\)/g;

const parse = (m) => ({
  rgb: oklchToRgb(parseFloat(m[2]), parseFloat(m[3]), parseFloat(m[4])),
  alpha: m[5] === undefined ? 1 : parseFloat(m[5]),
});

const light = {};
const dark = {};
const rawSheets = [];

/*
  One pass per sheet, in cascade order, routing each declaration by WHERE it is.

  A light declaration lands in both maps — dark inherits everything it does not
  override — and a dark declaration lands only in dark. Doing it in one
  position-aware pass is what makes a token that is declared in BOTH themes
  resolve correctly; the previous version decided by NAME, so any token with a
  dark override was read as dark even in its light declaration.
*/
for (const path of SHEETS) {
  let css;
  try {
    css = readFileSync(path, "utf8");
  } catch {
    console.error(`\n  cannot read ${path}\n  (run npm install first)\n`);
    process.exit(2);
  }
  const masked = maskComments(css);
  const spans = darkSpans(masked);
  rawSheets.push([path, css, spans]);

  for (const m of masked.matchAll(DECL)) {
    const value = parse(m);
    if (inSpans(m.index, spans)) {
      dark[m[1]] = value;
    } else {
      light[m[1]] = value;
      // Only seed dark if a later dark rule has not already claimed it.
      if (!(m[1] in dark)) dark[m[1]] = value;
    }
  }
}

/*
  A light override in a LATER sheet must still reach dark when no dark rule
  covers it — core may set a token in dark that M15 then re-styles in light
  only. Re-walk the light declarations, newest first, filling only gaps that no
  dark span declared.
*/
{
  const darkDeclared = new Set();
  for (const [, css, spans] of rawSheets) {
    const masked = maskComments(css);
    for (const m of masked.matchAll(DECL)) {
      if (inSpans(m.index, spans)) darkDeclared.add(m[1]);
    }
  }
  for (const [, css, spans] of rawSheets) {
    const masked = maskComments(css);
    for (const m of masked.matchAll(DECL)) {
      if (!inSpans(m.index, spans) && !darkDeclared.has(m[1])) dark[m[1]] = parse(m);
    }
  }
}

/* ------------------------------------------------------------------ */
/*  The contract                                                       */
/* ------------------------------------------------------------------ */

/** [foreground, background, minimum, why it exists] */
const CONTRACT = [
  ["ink", "canvas", 7, "body copy"],
  ["ink-soft", "canvas", 4.5, "secondary copy — AA"],
  ["ink-soft", "surface-sunken", 4.5, "secondary copy on a sunken panel"],
  ["ink-faint", "canvas", 4.5, ".provenance — every date, count and source. Was 3.75."],
  ["ink-faint", "surface", 4.5, ".provenance on a panel. Was 3.95."],
  ["ink-faint", "surface-sunken", 4.5, ".provenance on a sunken panel. Was 3.60."],
  ["on-brand", "brand", 4.5, "EVERY primary button. Was 2.51 in dark — the worst defect found."],
  ["brand", "canvas", 4.5, "links"],
  ["line-strong", "surface", 3, "field and button boundaries — WCAG 1.4.11. Was 1.26."],
  ["line-strong", "canvas", 3, "the same boundaries on the page background"],
  ["line", "surface", 1.5, "panel edges must be SEEN. Was 1.20 — the page read as unstyled."],
  ["confirmed", "confirmed-soft", 4.5, "verification badge"],
  ["reported", "reported-soft", 4.5, "verification badge"],
  ["contested", "contested-soft", 4.5, "verification badge"],
  ["company", "company-soft", 4.5, "stance badge"],
  ["agreement", "agreement-soft", 4.5, "M13 rater agreement"],
  ["rail-ink", "rail", 4.5, "rail headings"],
  ["rail-ink-soft", "rail", 4.5, "rail section links"],
  ["rail-ink-dim", "rail", 4, "DISABLED rail items — the ones that teach. Was 2.45."],
  ["cat-1", "canvas", 4.5, "categorical palette must be able to carry a label"],
  ["cat-2", "canvas", 4.5, "categorical"],
  ["cat-3", "canvas", 4.5, "categorical"],
  ["cat-4", "canvas", 4.5, "categorical"],
  ["cat-5", "canvas", 4.5, "categorical"],
  ["cat-6", "canvas", 4.5, "categorical"],
];

/**
 * The stale-claim rule, checked as a composite rather than as a token pair.
 *
 * `.is-stale` multiplies opacity, so the effective colour is the token blended
 * into whatever it sits on. At 0.65 this measured 2.20:1 — which meant the
 * staler a fact was, the harder it became to read HOW stale it was. The design
 * inverted its own priority, and no token-pair check would have caught it.
 */
function declaredStaleOpacity() {
  for (const [, css] of rawSheets) {
    const m = css.match(/\.is-stale\s*\{[^}]*opacity:\s*([\d.]+)/);
    if (m) return parseFloat(m[1]);
  }
  return 1;
}

/*
  Read from the stylesheet, never hardcoded.

  The first version of this check asserted a constant, and the constant was a
  guess — 0.88 was estimated to land "around 4.4" and actually lands at 3.80 on
  a sunken surface. Reading the declared value means the test measures what
  ships, and it is what turned up the finding below.
*/
const STALE_OPACITY = declaredStaleOpacity();
const STALE_MIN = 4.5;

let failures = 0;
let checked = 0;

function report(ok, theme, label, ratio, min, why) {
  checked++;
  if (ok) return;
  failures++;
  console.log(
    `  FAIL  ${theme.padEnd(5)}  ${label.padEnd(34)} ${ratio.toFixed(2)} < ${min}  — ${why}`,
  );
}

console.log("\ncontrast contract\n");

for (const [themeName, tokens] of [
  ["light", light],
  ["dark", dark],
]) {
  for (const [fg, bg, min, why] of CONTRACT) {
    const f = tokens[`color-${fg}`];
    const b = tokens[`color-${bg}`];
    if (!f || !b) {
      failures++;
      checked++;
      console.log(`  MISSING ${themeName}  --color-${!f ? fg : bg} is not defined`);
      continue;
    }
    report(contrast(f.rgb, b.rgb) >= min, themeName, `${fg} on ${bg}`, contrast(f.rgb, b.rgb), min, why);
  }

  for (const surface of ["canvas", "surface", "surface-sunken"]) {
    const f = tokens["color-ink-faint"];
    const b = tokens[`color-${surface}`];
    if (!f || !b) continue;
    const r = contrast(composite(f.rgb, b.rgb, STALE_OPACITY), b.rgb);
    report(
      r >= STALE_MIN,
      themeName,
      `stale .provenance on ${surface}`,
      r,
      STALE_MIN,
      `ink-faint at the declared .is-stale opacity of ${STALE_OPACITY}. Was 2.20 at 0.65.`,
    );
  }
}

/* ------------------------------------------------------------------ */
/*  Comment accuracy                                                   */
/* ------------------------------------------------------------------ */

const SURFACE_ALIAS = { sunken: "surface-sunken" };
/*
  `[ 	]*`, not `\s*`, between the semicolon and the comment. With `\s*` the
  match crosses newlines and happily pairs a token with the section-header
  comment several lines BELOW it — so every claim resolved against prose like
  "── surfaces ──", found no ratios in it, and the check silently verified
  nothing while reporting success. A test that passes by matching the wrong
  thing is worse than no test.
*/
const CLAIM = /--([\w-]+)\s*:\s*oklch\([^)]*\);[ 	]*\/\*([^*]*)\*\//g;
const PAIR = /([\d.]+)\s*:\s*([\w-]+)/g;

console.log("");
let claimsChecked = 0;

for (const [path, css, spans] of rawSheets) {
  const label = path.includes("node_modules") ? "@ai/core" : "M15";
  for (const m of css.matchAll(CLAIM)) {
    const token = m[1];
    // A claim inside a dark rule is about the dark surfaces; the same token's
    // light declaration is about the light ones. Position decides, not name.
    const tokens = inSpans(m.index, spans) ? dark : light;
    for (const p of m[2].matchAll(PAIR)) {
      const claimed = parseFloat(p[1]);
      const against = SURFACE_ALIAS[p[2]] ?? p[2];
      // `token` already includes the `color-` prefix — the regex captures it
      // from `--color-line`. Prefixing again looked right and silently found
      // nothing, so every claim was skipped and the run reported "0 verified"
      // as though that were a pass.
      const f = tokens[token];
      const b = tokens[`color-${against}`];
      if (!f || !b) continue;
      claimsChecked++;
      const actual = contrast(f.rgb, b.rgb);
      if (Math.abs(actual - claimed) > 0.05) {
        failures++;
        console.log(
          `  STALE COMMENT  ${label}  --${token} claims ${claimed} : ${against}, actual ${actual.toFixed(2)}`,
        );
      }
    }
  }
}

console.log(
  `\n${failures === 0 ? "PASS" : "FAIL"} — ${checked} contract checks, ${claimsChecked} inline claims verified, ${failures} problem(s)\n`,
);
process.exit(failures === 0 ? 0 : 1);
