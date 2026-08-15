/**
 * M15 primitives.
 *
 * Module-local on purpose. `@ai/core` owns the PROVENANCE components — what a
 * sourced fact looks like — because those are a platform contract and a
 * nineteenth copy is how they drift. Layout and chrome are not a contract;
 * they are this module's job, and keeping them here means the design can move
 * without a version bump in another repo.
 */

import type { ReactNode } from "react";
import { Link } from "react-router-dom";

/* ------------------------------------------------------------------ */
/*  Structure                                                          */
/* ------------------------------------------------------------------ */

/**
 * A section of the page.
 *
 * Space between sections is generous; space inside them is tight. That is the
 * opposite of the evenly-padded card grid, and it is what makes a long page
 * scannable: the eye finds the gaps, not the borders.
 */
export function Section({
  id,
  label,
  title,
  meta,
  action,
  children,
}: {
  id?: string;
  label?: string;
  title: string;
  meta?: ReactNode;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section id={id} className="scroll-mt-24">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-b border-line pb-2">
        <div className="min-w-0">
          {label && <p className="rule-label">{label}</p>}
          <h2 className="text-section font-semibold text-ink">{title}</h2>
        </div>
        <div className="flex shrink-0 items-center gap-3">
          {meta && <span className="provenance">{meta}</span>}
          {action}
        </div>
      </div>
      <div className="pt-4">{children}</div>
    </section>
  );
}

export function Panel({
  children,
  className = "",
  tone = "default",
}: {
  children: ReactNode;
  className?: string;
  tone?: "default" | "sunken" | "brand";
}) {
  const tones = {
    default: "panel",
    sunken: "rounded-panel border border-line bg-surface-sunken",
    brand: "rounded-panel border border-brand-line bg-brand-soft",
  };
  return <div className={`${tones[tone]} ${className}`}>{children}</div>;
}

/**
 * One number, with the thing that makes it mean something underneath.
 *
 * `sub` is not decoration: a bare `11` is a number a student cannot calibrate.
 * `11 reports · Aug 24 – Jan 25` is evidence.
 */
export function Stat({
  value,
  label,
  sub,
  tone = "default",
}: {
  value: ReactNode;
  label: string;
  sub?: ReactNode;
  tone?: "default" | "confirmed" | "reported" | "muted";
}) {
  const tones = {
    default: "text-ink",
    confirmed: "text-confirmed",
    reported: "text-reported",
    muted: "text-ink-faint",
  };
  return (
    <div className="min-w-0 border-l border-line pl-3.5 first:border-l-0 first:pl-0">
      <p className={`text-title font-semibold ${tones[tone]}`} data-numeric>
        {value}
      </p>
      <p className="mt-0.5 truncate text-xs font-medium text-ink">{label}</p>
      {sub && <p className="provenance mt-0.5 truncate">{sub}</p>}
    </div>
  );
}

export function StatRail({ children }: { children: ReactNode }) {
  return (
    <div className="grid grid-cols-2 gap-x-3.5 gap-y-5 sm:grid-cols-4">{children}</div>
  );
}

/* ------------------------------------------------------------------ */
/*  Controls                                                           */
/* ------------------------------------------------------------------ */

type BtnVariant = "primary" | "secondary" | "ghost" | "danger";
type BtnSize = "sm" | "md";

function btnClasses(variant: BtnVariant, size: BtnSize, className: string): string {
  const base =
    "inline-flex items-center justify-center gap-1.5 rounded-md font-medium " +
    "transition-[background-color,border-color,color] duration-150 " +
    "disabled:cursor-not-allowed disabled:opacity-50";
  const variants = {
    primary: "bg-brand text-white hover:bg-brand-hover",
    secondary: "border border-line-strong bg-surface text-ink hover:bg-surface-sunken",
    ghost: "text-ink-soft hover:bg-surface-sunken hover:text-ink",
    danger: "border border-contested-line bg-contested-soft text-contested hover:border-contested",
  };
  const sizes = { sm: "px-2.5 py-1 text-xs", md: "px-3.5 py-1.5 text-sm" };
  return `${base} ${variants[variant]} ${sizes[size]} ${className}`;
}

export function Btn({
  children,
  variant = "primary",
  size = "md",
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: BtnVariant;
  size?: BtnSize;
}) {
  return (
    <button {...props} className={btnClasses(variant, size, className)}>
      {children}
    </button>
  );
}

/**
 * A button that is a link, because it navigates.
 *
 * The distinction is not cosmetic. Every "practise this" CTA hands off to
 * another module's route (§6.10), and a handoff rendered as a `<button>` with
 * no handler is the exact failure this replaced: it looks live, does nothing,
 * and cannot be middle-clicked, copied or opened in a tab.
 */
export function BtnLink({
  children,
  to,
  variant = "primary",
  size = "md",
  className = "",
}: {
  children: ReactNode;
  to: string;
  variant?: BtnVariant;
  size?: BtnSize;
  className?: string;
}) {
  return (
    <Link to={to} className={btnClasses(variant, size, className)}>
      {children}
    </Link>
  );
}

/**
 * Loading that shows the SHAPE of what is coming.
 *
 * Rule 1 says the user is never confused about what is happening and never
 * gets a bare spinner. A skeleton is the stronger version of the same idea: it
 * says "a list of companies is loading" rather than "something is loading".
 */
export function Skeleton({
  className = "",
  style,
}: {
  className?: string;
  style?: React.CSSProperties;
}) {
  return <div className={`skeleton ${className}`} style={style} aria-hidden />;
}

export function SkeletonRows({ rows = 3 }: { rows?: number }) {
  return (
    <div role="status" aria-label="Loading" className="space-y-2.5">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="panel flex items-center gap-3.5 p-3.5">
          <Skeleton className="h-9 w-9 shrink-0 rounded-md" />
          <div className="min-w-0 flex-1 space-y-1.5">
            <Skeleton className="h-3.5" style={{ width: `${55 - i * 8}%` }} />
            <Skeleton className="h-2.5 w-1/3" />
          </div>
        </div>
      ))}
    </div>
  );
}

/**
 * An honest empty state (§6.11).
 *
 * Names what we would normally show, so the student learns the shape of the
 * missing thing rather than concluding the product is broken.
 */
export function Empty({
  title,
  children,
  action,
}: {
  title: string;
  children?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="rounded-panel border border-dashed border-line-strong px-6 py-10 text-center">
      <h3 className="text-section font-semibold text-ink">{title}</h3>
      {children && (
        <div className="mx-auto mt-1.5 max-w-md text-sm text-ink-soft">{children}</div>
      )}
      {action && <div className="mt-5 flex flex-wrap justify-center gap-2">{action}</div>}
    </div>
  );
}

/** Two-column reading layout: content, and a rail that stays put. */
export function WithRail({ children, rail }: { children: ReactNode; rail: ReactNode }) {
  return (
    <div className="grid gap-x-10 gap-y-8 lg:grid-cols-[minmax(0,1fr)_17rem]">
      <div className="min-w-0 space-y-10">{children}</div>
      <aside className="lg:sticky lg:top-20 lg:self-start">
        <div className="space-y-5">{rail}</div>
      </aside>
    </div>
  );
}

/** Counts, never percentages: at n = 11 a percentage fabricates precision. */
export function CountBar({
  label,
  count,
  max,
  href,
}: {
  label: string;
  count: number;
  max: number;
  href?: string;
}) {
  const width = max > 0 ? Math.max(4, Math.round((count / max) * 100)) : 0;
  const body = (
    <>
      <span className="w-28 shrink-0 truncate text-sm capitalize">{label}</span>
      <span className="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-sunken">
        <span
          className="block h-full rounded-full bg-confirmed transition-[width] duration-500"
          style={{ width: `${width}%` }}
        />
      </span>
      <span className="provenance w-16 shrink-0 text-right">
        {count} {count === 1 ? "report" : "reports"}
      </span>
    </>
  );
  return (
    <li className="flex items-center gap-3 py-1">
      {href ? (
        <a href={href} className="flex flex-1 items-center gap-3 hover:text-brand">
          {body}
        </a>
      ) : (
        body
      )}
    </li>
  );
}
