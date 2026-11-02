/**
 * "What they're working on" — short swipeable cards, one story each.
 *
 * Built for being read, not audited: a topic tag, a headline, one plain
 * sentence, and where it came from. The sentence is still a claim with a
 * source — the card shows the publisher and links to the page, so the
 * short format never costs the student the "where did this come from".
 *
 * Headline and tag come from the claim's `structured` field. A claim without
 * them still renders: its own text becomes the headline.
 */

import { useCallback, useRef, useState } from "react";

import { relativeDays } from "@ai/core";
import type { RenderedClaim } from "../types";
import { Icon } from "../ui/Icon";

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

function Card({ claim, index, total }: { claim: RenderedClaim; index: number; total: number }) {
  const headline = (claim.structured?.headline as string | undefined) ?? claim.text;
  const tag = claim.structured?.tag as string | undefined;
  const { host, url } = publisher(claim);
  const hasHeadline = headline !== claim.text;
  // The company's own words, as opposed to what a publisher wrote about it.
  const official = claim.sources.some((src) => String(src.source_type) === "official");
  // A Reddit post is someone's opinion, not a reported fact: say so on the card.
  const community = claim.structured?.community === true;

  return (
    <li
      className="flex w-[85%] shrink-0 snap-center flex-col justify-between rounded-2xl border border-hairline bg-surface p-5 shadow-sm sm:w-[22rem]"
      aria-roledescription="slide"
      aria-label={`${index + 1} of ${total}`}
    >
      <div>
        <div className="flex items-center justify-between gap-2">
          <span className="flex items-center gap-1.5">
            {tag && (
              <span className="rounded-full bg-brand-soft px-2.5 py-0.5 text-xs font-medium text-brand">
                {tag}
              </span>
            )}
            {community && (
              <span className="rounded-full border border-line px-2 py-0.5 text-xs text-ink-soft">
                Community post · unverified
              </span>
            )}
            {official && (
              <span className="rounded-full border border-line px-2 py-0.5 text-xs text-ink-soft">
                From the company
              </span>
            )}
          </span>
          <span className="text-xs text-ink-faint">{relativeDays(claim.freshest_source_at)}</span>
        </div>
        <h3 className="mt-3 text-lg font-semibold leading-snug text-ink">{headline}</h3>
        {hasHeadline && <p className="mt-2 text-sm leading-relaxed text-ink-soft">{claim.text}</p>}
      </div>
      <div className="mt-4 flex items-center justify-between border-t border-hairline pt-3 text-xs text-ink-faint">
        <span>
          {index + 1} / {total}
        </span>
        {url ? (
          <a
            href={url}
            target="_blank"
            rel="noreferrer noopener"
            className="inline-flex items-center gap-1 font-medium text-brand hover:underline"
          >
            {host}
            <Icon name="arrowRight" size={12} />
          </a>
        ) : (
          <span>{host}</span>
        )}
      </div>
    </li>
  );
}

export function NewsCards({ claims }: { claims: RenderedClaim[] }) {
  const track = useRef<HTMLUListElement>(null);
  const [active, setActive] = useState(0);

  const go = useCallback((to: number) => {
    const el = track.current;
    if (!el) return;
    const next = Math.max(0, Math.min(el.children.length - 1, to));
    (el.children[next] as HTMLElement).scrollIntoView({
      behavior: "smooth",
      inline: "center",
      block: "nearest",
    });
  }, []);

  const onScroll = useCallback(() => {
    const el = track.current;
    if (!el) return;
    const mid = el.scrollLeft + el.clientWidth / 2;
    let best = 0;
    let bestDist = Infinity;
    Array.from(el.children).forEach((child, i) => {
      const c = child as HTMLElement;
      const d = Math.abs(c.offsetLeft + c.offsetWidth / 2 - mid);
      if (d < bestDist) {
        best = i;
        bestDist = d;
      }
    });
    setActive(best);
  }, []);

  if (claims.length === 0) return null;
  const fresh = [...claims].sort((a, b) => a.age_days - b.age_days);

  return (
    <div
      role="region"
      aria-roledescription="carousel"
      aria-label="Recent work"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "ArrowRight") go(active + 1);
        if (e.key === "ArrowLeft") go(active - 1);
      }}
      className="outline-none focus-visible:ring-2 focus-visible:ring-brand rounded-xl"
    >
      <ul
        ref={track}
        onScroll={onScroll}
        className="-mx-1 flex snap-x snap-mandatory gap-3 overflow-x-auto px-1 pb-3 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
      >
        {fresh.map((claim, i) => (
          <Card key={claim.claim_id} claim={claim} index={i} total={fresh.length} />
        ))}
      </ul>
      <div className="flex items-center justify-between">
        <div className="flex gap-1.5" aria-hidden>
          {fresh.map((c, i) => (
            <button
              key={c.claim_id}
              type="button"
              tabIndex={-1}
              onClick={() => go(i)}
              className={`h-1.5 rounded-full transition-all ${
                i === active ? "w-5 bg-brand" : "w-1.5 bg-line"
              }`}
            />
          ))}
        </div>
        <div className="flex gap-1">
          <button
            type="button"
            onClick={() => go(active - 1)}
            disabled={active === 0}
            aria-label="Previous"
            className="rounded-full border border-hairline p-1.5 text-ink-soft disabled:opacity-30"
          >
            <span className="inline-block rotate-180">
              <Icon name="arrowRight" size={14} />
            </span>
          </button>
          <button
            type="button"
            onClick={() => go(active + 1)}
            disabled={active === fresh.length - 1}
            aria-label="Next"
            className="rounded-full border border-hairline p-1.5 text-ink-soft disabled:opacity-30"
          >
            <Icon name="arrowRight" size={14} />
          </button>
        </div>
      </div>
    </div>
  );
}
