/**
 * "What they're working on" — short swipeable cards, one story each.
 *
 * Built for being read, not audited: a topic tag, a headline, one plain
 * sentence, the one figure or date in it set apart, and where it came from. The
 * sentence is still a claim with a source — the card shows the publisher and
 * links to the page, so the short format never costs the student the "where did
 * this come from".
 *
 * Headline and tag come from the claim's `structured` field. A claim without
 * them still renders: its own text becomes the headline. The figure is the
 * claim's own `stat` when it has one; otherwise the first number or date in the
 * sentence, shown as written. Nothing is added that the sentence does not say.
 *
 * The panel follows the page's theme (dark panel on a dark page, a soft light
 * one on a light page), and each card is tinted by its topic.
 */

import { useCallback, useEffect, useRef, useState } from "react";

import { relativeDays } from "@ai/core";
import type { RenderedClaim } from "../types";
import { Icon } from "../ui/Icon";

interface Tone {
  card: string;
  border: string;
  chip: string;
  accent: string;
}

type ToneKey = "ai" | "government" | "green" | "sky" | "amber";

const TONES_DARK: Record<ToneKey, Tone> = {
  ai: { card: "#15131d", border: "#29253f", chip: "#241f3a", accent: "#b9a8ff" },
  government: { card: "#1b1611", border: "#3a2d1d", chip: "#33261a", accent: "#f2b56b" },
  green: { card: "#0f1a14", border: "#1e3a2a", chip: "#173325", accent: "#86efac" },
  sky: { card: "#0f1620", border: "#1d3350", chip: "#16263a", accent: "#8fc3ff" },
  amber: { card: "#1b1611", border: "#3a2d1d", chip: "#33261a", accent: "#f2b56b" },
};

const TONES_LIGHT: Record<ToneKey, Tone> = {
  ai: { card: "#f6f3ff", border: "#e1d9fb", chip: "#ebe4ff", accent: "#6d4fd8" },
  government: { card: "#fff8ee", border: "#f1dfc2", chip: "#fbebd2", accent: "#b45f06" },
  green: { card: "#f1faf3", border: "#cfe8d5", chip: "#dff3e4", accent: "#1f7a43" },
  sky: { card: "#f1f7ff", border: "#d2e3f8", chip: "#e0ecfc", accent: "#1d62b8" },
  amber: { card: "#fff8ee", border: "#f1dfc2", chip: "#fbebd2", accent: "#b45f06" },
};

/** Panel and text colours for each theme. */
const PANEL = {
  dark: {
    // Round 3: the page's own surface, not a near-black slab with a blue cast.
    bg: "var(--color-surface)", text: "var(--color-ink)", muted: "var(--color-ink-soft)", faint: "var(--color-ink-faint)", ghost: "var(--color-ink-faint)",
    well: "rgb(255 255 255 / 0.05)", track: "rgb(255 255 255 / 0.15)", edge: "rgb(255 255 255 / 0.15)",
    hover: "hover:bg-white/10", eyebrow: "var(--color-brand)", fill: "var(--color-brand)", nextBg: "#c9f4c8", nextFg: "#0b0b0f",
    warn: "#f2b56b", chipText: "#ffffff",
  },
  light: {
    bg: "#ffffff", text: "#14201a", muted: "#56635b", faint: "#6b776f", ghost: "#7b867f",
    well: "rgb(20 32 26 / 0.05)", track: "rgb(20 32 26 / 0.12)", edge: "rgb(20 32 26 / 0.18)",
    hover: "hover:bg-black/5", eyebrow: "#1f7a43", fill: "#1f7a43", nextBg: "#1f6f4a", nextFg: "#ffffff",
    warn: "#b45f06", chipText: "#14201a",
  },
};
type Panel = (typeof PANEL)["dark"];

/** True while the page is in dark mode; follows the switch in the top bar. */
function useDark(): boolean {
  const read = () => document.documentElement.dataset.theme === "dark";
  const [dark, setDark] = useState(read);
  useEffect(() => {
    const mo = new MutationObserver(() => setDark(read()));
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => mo.disconnect();
  }, []);
  return dark;
}

function toneOf(tag: string | undefined, dark: boolean): Tone {
  const T = dark ? TONES_DARK : TONES_LIGHT;
  const t = (tag ?? "").toLowerCase();
  if (/\b(ai|ml|data|model|research)\b/.test(t)) return T.ai;
  if (/gov|public|policy|regulat/.test(t)) return T.government;
  if (/fund|revenue|profit|acqui|invest|earning|growth/.test(t)) return T.sky;
  if (/launch|product|award/.test(t)) return T.amber;
  return T.green;
}

const MONTH = "(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\\.?";

/** The one figure or date worth setting apart, and the few words that explain it. */
function statOf(claim: RenderedClaim): { value: string; label: string } | null {
  const s = claim.structured as Record<string, unknown> | undefined;
  const given = typeof s?.stat === "string" ? s.stat : typeof s?.metric === "string" ? s.metric : null;
  if (given) {
    const label = typeof s?.stat_label === "string" ? s.stat_label : "";
    return { value: given, label };
  }
  const text = claim.text;
  const num = /\b\d{1,3}(?:,\d{3})+\+?|\b\d+(?:\.\d+)?\s?(?:%|crore|lakh|billion|million|bn|x)\b/i.exec(text);
  const date = new RegExp(`\\b${MONTH}\\s+\\d{4}\\b`).exec(text);
  const hit = num ?? date;
  if (!hit) return null;
  const value = hit[0].trim();
  const after = text
    .slice(hit.index + hit[0].length)
    .replace(/^[\s,;:.)-]+/, "")
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, num ? 5 : 4)
    .join(" ")
    .replace(/[,;:.]+$/, "");
  return { value, label: after };
}

function publisher(claim: RenderedClaim): { host: string; url: string | null } {
  const source = claim.sources.find((s) => typeof s.url === "string" && s.url);
  const url = (source?.url ?? null) as string | null;
  if (!url) return { host: "source on file", url: null };
  // News links are redirects, so the host would say "news.google.com". The
  // publisher's own name is stored after " | " in the source note.
  const excerpt = typeof source?.excerpt === "string" ? source.excerpt : "";
  const named = excerpt.includes(" | ") ? excerpt.split(" | ").pop()?.trim() : "";
  if (named) return { host: named, url };
  try {
    return { host: new URL(url).hostname.replace(/^www\./, ""), url };
  } catch {
    return { host: "source on file", url };
  }
}

/** What a card calls the company: three long words become their initials (Tata Consultancy Services is TCS), a longer name its first word. */
function short(company: string): string {
  const words = company.replace(/[^A-Za-z0-9 ]/g, " ").trim().split(/\s+/).filter(Boolean);
  if (company.length <= 14 || words.length < 2) return company;
  if (words.length === 3) return words.map((w) => w[0]).join("").toUpperCase();
  return words[0] ?? company;
}

function mark(company: string): string {
  const words = company.replace(/[^A-Za-z0-9 ]/g, " ").trim().split(/\s+/).filter(Boolean);
  const letters = words.length > 1 ? words.map((w) => w[0]).join("") : (words[0] ?? "").slice(0, 3);
  return letters.slice(0, 3).toLowerCase();
}

function Card({
  claim,
  index,
  total,
  company,
  dark,
  c,
}: {
  claim: RenderedClaim;
  index: number;
  total: number;
  company: string;
  dark: boolean;
  c: Panel;
}) {
  const headline = (claim.structured?.headline as string | undefined) ?? claim.text;
  const tag = claim.structured?.tag as string | undefined;
  const { host, url } = publisher(claim);
  const hasHeadline = headline !== claim.text;
  // The company's own words, as opposed to what a publisher wrote about it.
  const official = claim.sources.some((src) => String(src.source_type) === "official");
  // A Reddit post is someone's opinion, not a reported fact: say so on the card.
  const community = claim.structured?.community === true;
  const tone = toneOf(tag, dark);
  const stat = statOf(claim);

  return (
    <li
      // One update: no fixed height and the full width, instead of a tall card that was mostly empty (round 3).
      className={`relative flex min-w-[17rem] shrink-0 snap-start flex-col rounded-[20px] border p-6 ${total > 1 ? "min-h-[18rem] w-[86%] @[46rem]:w-[calc(50%-0.5rem)]" : "w-full"}`}
      style={{ background: tone.card, borderColor: tone.border }}
      aria-roledescription="slide"
      aria-label={`${index + 1} of ${total}`}
    >
      <span aria-hidden className="absolute top-0 left-6 h-[2px] w-10 rounded-full" style={{ background: tone.accent }} />

      <div className="flex items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <span
            aria-hidden
            className="grid size-10 shrink-0 place-items-center rounded-xl text-[11px] font-semibold"
            style={{ background: tone.chip, color: c.chipText }}
          >
            {mark(company)}
          </span>
          <div className="min-w-0">
            <p className="truncate text-[13px] font-semibold" style={{ color: c.text }}>{short(company)}</p>
            <p className="text-[11px]" style={{ color: c.faint }}>{official ? "From the company" : "Company update"}</p>
          </div>
        </div>
        {tag && (
          <span
            className="shrink-0 rounded-full border px-3 py-1 text-[11px] font-medium"
            style={{ background: tone.chip, borderColor: tone.border, color: tone.accent }}
          >
            {tag}
          </span>
        )}
      </div>

      <h3 className="mt-6 text-[1.375rem] leading-snug font-semibold tracking-[-0.02em] text-balance" style={{ color: c.text }}>{headline}</h3>
      {hasHeadline && <p className="mt-3 text-[13px] leading-relaxed" style={{ color: c.muted }}>{claim.text}</p>}
      {community && <p className="mt-3 text-[11px]" style={{ color: c.warn }}>Community post · unverified</p>}

      {stat && (
        <div className="mt-6 flex items-center gap-4 rounded-xl px-4 py-3.5" style={{ background: c.well }}>
          <span aria-hidden className="h-9 w-[3px] shrink-0 rounded-full" style={{ background: tone.accent }} />
          <div className="min-w-0">
            <p className="text-[1.375rem] leading-none font-semibold" style={{ color: c.text }}>{stat.value}</p>
            {stat.label && <p className="mt-1.5 truncate text-[11px]" style={{ color: c.faint }}>{stat.label}</p>}
          </div>
        </div>
      )}

      <div className="mt-auto flex items-end justify-between gap-3 pt-6">
        <div className="min-w-0">
          <p className="text-[10px] font-medium tracking-[0.08em] uppercase" style={{ color: c.ghost }}>Source</p>
          {url ? (
            <a
              href={url}
              target="_blank"
              rel="noreferrer noopener"
              className="mt-1 inline-flex max-w-full items-center gap-1 truncate text-[12px] font-medium hover:underline"
              style={{ color: c.text }}
            >
              <span className="truncate">{host}</span>
              <Icon name="arrowRight" size={11} />
            </a>
          ) : (
            <p className="mt-1 text-[12px]" style={{ color: c.muted }}>{host}</p>
          )}
        </div>
        <span className="inline-flex shrink-0 items-center gap-1.5 text-[11px]" style={{ color: c.faint }}>
          <span aria-hidden className="size-1 rounded-full" style={{ background: c.faint }} />
          {relativeDays(claim.freshest_source_at)}
        </span>
      </div>
    </li>
  );
}

export function NewsCards({ claims, company }: { claims: RenderedClaim[]; company: string }) {
  const track = useRef<HTMLUListElement>(null);
  const [active, setActive] = useState(0);
  const dark = useDark();
  const c = dark ? PANEL.dark : PANEL.light;

  const go = useCallback((to: number) => {
    const el = track.current;
    if (!el) return;
    const next = Math.max(0, Math.min(el.children.length - 1, to));
    (el.children[next] as HTMLElement).scrollIntoView({
      behavior: "smooth",
      inline: "start",
      block: "nearest",
    });
  }, []);

  const onScroll = useCallback(() => {
    const el = track.current;
    if (!el) return;
    // The card at the left edge is the current one.
    const lead = el.scrollLeft + Number.parseFloat(getComputedStyle(el).paddingLeft || "0");
    let best = 0;
    let bestDist = Infinity;
    Array.from(el.children).forEach((child, i) => {
      const c = child as HTMLElement;
      const d = Math.abs(c.offsetLeft - lead);
      if (d < bestDist) {
        best = i;
        bestDist = d;
      }
    });
    setActive(best);
  }, []);

  if (claims.length === 0) return null;
  const fresh = [...claims].sort((a, b) => a.age_days - b.age_days);
  const two = (n: number) => String(n).padStart(2, "0");

  return (
    <section
      role="region"
      aria-roledescription="carousel"
      aria-label={`What ${company} is working on`}
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "ArrowRight") go(active + 1);
        if (e.key === "ArrowLeft") go(active - 1);
      }}
      className="@container rounded-[28px] border p-6 outline-none focus-visible:ring-2 focus-visible:ring-[#86efac] sm:p-8"
      style={{ background: c.bg, borderColor: dark ? "var(--color-line)" : "#e3e8e2" }}
    >
      <header className="flex items-end justify-between gap-4">
        <div>
          <p className="flex items-center gap-2 text-[10px] font-semibold tracking-[0.14em] uppercase" style={{ color: c.eyebrow }}>
            <span aria-hidden className="size-1.5 rounded-full" style={{ background: c.eyebrow }} />
            Latest at {short(company)}
          </p>
          <h2 className="mt-3 text-[1.75rem] leading-tight font-medium tracking-[-0.03em]" style={{ color: c.text }}>What they’re working on</h2>
        </div>
        <p className="shrink-0 pb-1 text-[11px]" style={{ color: c.ghost }}>
          {fresh.length} company update{fresh.length === 1 ? "" : "s"}
        </p>
      </header>

      <ul
        ref={track}
        onScroll={onScroll}
        style={{
          maskImage: `linear-gradient(to right, ${active > 0 ? "transparent 0, #000 2.5rem" : "#000 0"}, #000 calc(100% - 3rem), transparent 100%)`,
          WebkitMaskImage: `linear-gradient(to right, ${active > 0 ? "transparent 0, #000 2.5rem" : "#000 0"}, #000 calc(100% - 3rem), transparent 100%)`,
        }}
        className="mt-6 -mx-6 flex snap-x snap-mandatory scroll-pl-6 gap-4 overflow-x-auto px-6 pb-4 [scrollbar-width:none] sm:-mx-8 sm:scroll-pl-8 sm:px-8 [&::-webkit-scrollbar]:hidden"
      >
        {fresh.map((claim, i) => (
          <Card key={claim.claim_id} claim={claim} index={i} total={fresh.length} company={company} dark={dark} c={c} />
        ))}
      </ul>

      {fresh.length > 1 && (
      <div className="mt-2 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="h-[3px] w-28 overflow-hidden rounded-full" style={{ background: c.track }} aria-hidden>
            <div
              className="h-full rounded-full transition-[width] duration-300"
              style={{ width: `${((active + 1) / fresh.length) * 100}%`, background: c.fill }}
            />
          </div>
          <span className="text-[11px] tabular-nums" style={{ color: c.faint }}>
            {two(active + 1)} / {two(fresh.length)}
          </span>
        </div>
        <div className="flex gap-2.5">
          <button
            type="button"
            onClick={() => go(active - 1)}
            disabled={active === 0}
            aria-label="Previous"
            className={`grid size-10 place-items-center rounded-full border transition-colors ${c.hover} disabled:opacity-30 disabled:hover:bg-transparent`}
            style={{ borderColor: c.edge, color: c.text }}
          >
            <span className="inline-block rotate-180">
              <Icon name="arrowRight" size={15} />
            </span>
          </button>
          <button
            type="button"
            onClick={() => go(active + 1)}
            disabled={active === fresh.length - 1}
            aria-label="Next"
            className="grid size-10 place-items-center rounded-full transition-transform hover:scale-105 disabled:opacity-30 disabled:hover:scale-100"
            style={{ background: c.nextBg, color: c.nextFg }}
          >
            <Icon name="arrowRight" size={15} />
          </button>
        </div>
      </div>
      )}
    </section>
  );
}
