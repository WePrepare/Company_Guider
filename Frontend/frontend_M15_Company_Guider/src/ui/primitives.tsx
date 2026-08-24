/**
 * M15 primitives.
 *
 * Module-local on purpose. `@ai/core` owns the PROVENANCE components — what a
 * sourced fact looks like — because those are a platform contract and a
 * nineteenth copy is how they drift. Layout and chrome are not a contract;
 * they are this module's job, and keeping them here means the design can move
 * without a version bump in another repo.
 *
 * ── One rule this file now enforces ─────────────────────────────────────────
 * There is exactly ONE way to draw each thing. Before this, the app had two
 * button systems, three "small text" sizes (`text-[11px]`, `text-[10px]`,
 * `text-2xs`), two topic-frequency charts, two "go to the submission form"
 * affordances styled differently on the same page, and one whole screen — the
 * submission form, the module's declared moat — that imported none of these
 * primitives and hand-rolled four buttons instead. Every one of those is a
 * place where a later fix lands in one copy and not the other.
 *
 * So: if a screen needs something that is not here, the answer is to add it
 * here, not to write it inline. `Callout`, `Pill`, `Toggle` and the field set
 * in `fields.tsx` exist because they were already in the codebase four times
 * each with four different paddings.
 */

import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { Icon, type IconName } from "./Icon";

/* ------------------------------------------------------------------ */
/*  Structure                                                          */
/* ------------------------------------------------------------------ */

/**
 * A section of the page.
 *
 * Space between sections is generous; space inside them is tight. That is the
 * opposite of the evenly-padded card grid, and it is what makes a long page
 * scannable: the eye finds the gaps, not the borders.
 *
 * `level` exists because the outline was noise. The page heading is `h1`, this
 * was always `h2`, and one screen jumped straight to `h4` for a sub-block
 * inside it while core's trays used `h3` and `DependencyAlert` used a second
 * `h2` inside this one. A screen-reader user navigating by heading got a
 * structure that did not match the page. Anything nested inside a `Section`
 * passes `level={3}`.
 */
export function Section({
  id,
  label,
  icon,
  title,
  meta,
  action,
  level = 2,
  children,
}: {
  id?: string;
  label?: string;
  icon?: IconName;
  title: string;
  meta?: ReactNode;
  action?: ReactNode;
  level?: 2 | 3;
  children: ReactNode;
}) {
  const Heading = level === 2 ? "h2" : "h3";
  return (
    <section id={id} className="scroll-mt-24">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 border-b border-line pb-2">
        <div className="min-w-0">
          {label && <p className="rule-label">{label}</p>}
          <Heading className="flex items-center gap-2 text-section font-semibold text-ink">
            {icon && <Icon name={icon} size={17} className="text-ink-faint" />}
            {title}
          </Heading>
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
  tone?: "default" | "sunken" | "brand" | "raised";
}) {
  const tones = {
    default: "panel",
    sunken: "rounded-panel border border-line bg-surface-sunken",
    brand: "rounded-panel border border-brand-line bg-brand-soft",
    raised: "rounded-panel border border-line bg-surface-raised shadow-raised",
  };
  return <div className={`${tones[tone]} ${className}`}>{children}</div>;
}

/**
 * One number, with the thing that makes it mean something underneath.
 *
 * `sub` is not decoration: a bare `11` is a number a student cannot calibrate.
 * `11 reports · Aug 24 – Jan 25` is evidence.
 *
 * The divider rules live on `StatRail`, not here — see why there.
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
    <div className="min-w-0">
      <p
        className={`text-title font-semibold ${tones[tone]}`}
        data-numeric
        // Long words (a topic name used as a stat value, e.g. "recursion") must
        // break rather than push the grid column wider than its track.
        style={{ overflowWrap: "anywhere" }}
      >
        {value}
      </p>
      <p className="mt-0.5 text-xs font-medium text-ink">{label}</p>
      {sub && <p className="provenance mt-0.5">{sub}</p>}
    </div>
  );
}

/**
 * Four stats in a row, two on a phone.
 *
 * The dividers are drawn from HERE with `nth-child`, and that is the whole
 * point of the rewrite. They used to live on `Stat` as `first:border-l-0`,
 * which is correct in one column and wrong in two: `first:` only clears item 1,
 * so at the 2-column mobile breakpoint item 3 kept a left border and rendered a
 * divider hanging in space at the start of the second row.
 *
 * A child cannot know its own row. The container can.
 */
export function StatRail({ children }: { children: ReactNode }) {
  return (
    <div
      className={[
        "grid grid-cols-2 gap-x-5 gap-y-6 sm:grid-cols-4 lg:gap-x-6",
        "[&>*]:border-l [&>*]:border-line [&>*]:pl-4",
        // two columns: clear the border at the start of every row
        "[&>*:nth-child(2n+1)]:border-l-0 [&>*:nth-child(2n+1)]:pl-0",
        // four columns: put it back, and clear only the true first item
        "sm:[&>*:nth-child(2n+1)]:border-l sm:[&>*:nth-child(2n+1)]:pl-4",
        "sm:[&>*:first-child]:border-l-0 sm:[&>*:first-child]:pl-0",
      ].join(" ")}
    >
      {children}
    </div>
  );
}

/**
 * Two-column reading layout: content, and a rail that stays put.
 *
 * `order-first lg:order-none` on the aside is a two-word fix for the module's
 * loudest broken promise. §8 says, verbatim: *"⚡ What you need to know — START
 * HERE, above everything"* and *"Mobile: START HERE fills the first screen."*
 * Below `lg` this collapses to one column in DOM order, which put START HERE
 * after process, eligibility, compensation, tips, culture, growth,
 * about-the-company and your-preparation. The one element the specification
 * puts above everything was below everything, on the device the specification
 * names, on a placement-prep tool for students whose only computer is a phone.
 *
 * The DOM order stays content-first because that is the right reading order for
 * a screen reader on a wide screen; `order` moves the visual box only, and at
 * one column the two agree anyway.
 */
export function WithRail({ children, rail }: { children: ReactNode; rail: ReactNode }) {
  return (
    <div className="grid gap-x-10 gap-y-8 lg:grid-cols-[minmax(0,1fr)_17rem]">
      <div className="min-w-0 space-y-10">{children}</div>
      <aside className="order-first lg:order-none lg:sticky lg:top-8 lg:self-start">
        <div className="space-y-5">{rail}</div>
      </aside>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Labels and notices                                                 */
/* ------------------------------------------------------------------ */

/**
 * A small bordered label: an outcome, a stance, a status.
 *
 * Replaces six inline copies of `rounded border px-1.5 py-0.5 text-[11px]`,
 * which is the kind of duplication that produces a design system with four
 * competing definitions of "small".
 *
 * `neutral` and `outcome-*` are deliberately NOT the verification palette.
 * "Selected" rendering in `confirmed` green and "rejected in round 2" in
 * `reported` amber reuses the trust palette to mean success and failure — which
 * is exactly the collision core's own mastery comment warns about: *"'Confirmed'
 * and 'strong' are different claims… sharing a token is how a later change to
 * one silently restyles the other."* An outcome is a fact about one student's
 * drive, not a statement about how well sourced anything is.
 */
export function Pill({
  children,
  tone = "neutral",
  icon,
}: {
  children: ReactNode;
  tone?:
    | "neutral"
    | "strong"
    | "confirmed"
    | "reported"
    | "contested"
    | "company"
    | "brand";
  icon?: IconName;
}) {
  const tones = {
    neutral: "border-line bg-surface-sunken text-ink-soft",
    strong: "border-line-strong bg-surface text-ink",
    confirmed: "border-confirmed-line bg-confirmed-soft text-confirmed",
    reported: "border-reported-line bg-reported-soft text-reported",
    contested: "border-contested-line bg-contested-soft text-contested",
    company: "border-company-line bg-company-soft text-company",
    brand: "border-brand-line bg-brand-soft text-brand",
  };
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-2xs font-medium ${tones[tone]}`}
    >
      {icon && <Icon name={icon} size={12} />}
      {children}
    </span>
  );
}

/**
 * An inline notice, with an icon and a reason.
 *
 * There were five of these written inline with five different paddings — the
 * thin-data warning, the blocked-by-M04 note, the submit error, the "nothing
 * confirmed here yet" line, the staff banner. Same shape, same job.
 *
 * Every tone carries an icon as well as a hue, because §8's colour rule is not
 * "use amber for warnings", it is *colour is never the only signal*.
 */
export function Callout({
  tone = "note",
  title,
  icon,
  children,
  action,
}: {
  tone?: "note" | "warn" | "positive" | "brand" | "contested";
  title?: ReactNode;
  icon?: IconName;
  children?: ReactNode;
  action?: ReactNode;
}) {
  const tones = {
    note: { box: "border-line bg-surface-sunken", mark: "text-ink-faint", icon: "info" },
    warn: {
      box: "border-reported-line bg-reported-soft",
      mark: "text-reported",
      icon: "alert",
    },
    positive: {
      box: "border-confirmed-line bg-confirmed-soft",
      mark: "text-confirmed",
      icon: "checkCircle",
    },
    brand: { box: "border-brand-line bg-brand-soft", mark: "text-brand", icon: "zap" },
    contested: {
      box: "border-contested-line bg-contested-soft",
      mark: "text-contested",
      icon: "scales",
    },
  } as const;
  const t = tones[tone];

  return (
    <div className={`flex gap-3 rounded-panel border px-3.5 py-3 ${t.box}`}>
      <Icon name={icon ?? (t.icon as IconName)} size={17} className={`mt-0.5 ${t.mark}`} />
      <div className="min-w-0 flex-1 text-sm text-ink-soft">
        {title && <p className="font-medium text-ink">{title}</p>}
        {children}
        {action && <div className="mt-2.5 flex flex-wrap gap-2">{action}</div>}
      </div>
    </div>
  );
}

/** A keyboard key. Mono, boxed, and never a lie about which key it is. */
export function Kbd({ children }: { children: ReactNode }) {
  return (
    <kbd className="rounded border border-line bg-surface px-1.5 py-px font-mono text-[0.6875rem] leading-relaxed text-ink-faint">
      {children}
    </kbd>
  );
}

/* ------------------------------------------------------------------ */
/*  Controls                                                           */
/* ------------------------------------------------------------------ */

type BtnVariant = "primary" | "secondary" | "ghost" | "danger";
type BtnSize = "sm" | "md" | "lg";

/**
 * `text-on-brand`, not `text-white`.
 *
 * This is the one-token fix for the worst measured defect in the module. Dark
 * mode lightens `--color-brand` to `oklch(0.72 …)` because that is right for a
 * link on a dark canvas — and every primary button hardcoded `text-white`, so
 * white sat on `#77a2fc` at **2.51:1**. Every call to action in the module was
 * illegible in the theme a student uses at 11 p.m.
 */
function btnClasses(variant: BtnVariant, size: BtnSize, className: string): string {
  const base =
    "inline-flex items-center justify-center gap-1.5 rounded-md font-medium " +
    "transition-[background-color,border-color,color,box-shadow] duration-150 " +
    "disabled:cursor-not-allowed disabled:opacity-55 tap-target";
  const variants = {
    primary: "bg-brand text-on-brand hover:bg-brand-hover",
    secondary: "border border-line-strong bg-surface text-ink hover:bg-surface-sunken",
    ghost: "text-ink-soft hover:bg-surface-sunken hover:text-ink",
    danger:
      "border border-contested-line bg-contested-soft text-contested hover:border-contested",
  };
  // `min-h` rather than padding alone: a button whose label wraps must not
  // collapse below the target height, and 36/40px plus the `.tap-target`
  // pseudo-element gets every control to 44px on a touch screen.
  const sizes = {
    sm: "min-h-7 px-2.5 py-1 text-xs",
    md: "min-h-9 px-3.5 py-1.5 text-sm",
    lg: "min-h-11 px-5 py-2.5 text-sm",
  };
  return `${base} ${variants[variant]} ${sizes[size]} ${className}`;
}

export function Btn({
  children,
  variant = "primary",
  size = "md",
  icon,
  iconAfter,
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: BtnVariant;
  size?: BtnSize;
  icon?: IconName;
  iconAfter?: IconName;
}) {
  return (
    <button {...props} className={btnClasses(variant, size, className)}>
      {icon && <Icon name={icon} size={15} />}
      {children}
      {iconAfter && <Icon name={iconAfter} size={15} />}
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
  icon,
  iconAfter,
  className = "",
}: {
  children: ReactNode;
  to: string;
  variant?: BtnVariant;
  size?: BtnSize;
  icon?: IconName;
  iconAfter?: IconName;
  className?: string;
}) {
  return (
    <Link to={to} className={btnClasses(variant, size, className)}>
      {icon && <Icon name={icon} size={15} />}
      {children}
      {iconAfter && <Icon name={iconAfter} size={15} />}
    </Link>
  );
}

/**
 * A real toggle: pressed state in the accessible name, not just in the styling.
 *
 * "Helpful" shipped as a plain `<Btn>` — no `aria-pressed`, no indication you
 * had already pressed it, and nothing stopping a second click. §8 asks for "a
 * real toggle button with an accessible name and pressed state" in so many
 * words. `aria-pressed` is the entire difference between a button that reports
 * its state to a screen reader and one that does not.
 */
export function Toggle({
  pressed,
  children,
  icon,
  size = "sm",
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  pressed: boolean;
  icon?: IconName;
  size?: BtnSize;
}) {
  const sizes = {
    sm: "min-h-7 px-2.5 py-1 text-xs",
    md: "min-h-9 px-3.5 py-1.5 text-sm",
    lg: "min-h-11 px-5 py-2.5 text-sm",
  };
  return (
    <button
      {...props}
      type="button"
      aria-pressed={pressed}
      className={[
        "tap-target inline-flex items-center justify-center gap-1.5 rounded-md border font-medium",
        "transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-55",
        sizes[size],
        pressed
          ? "border-brand-line bg-brand-soft text-brand"
          : "border-line-strong bg-surface text-ink hover:bg-surface-sunken",
        className,
      ].join(" ")}
    >
      {icon && <Icon name={icon} size={14} />}
      {children}
    </button>
  );
}

/* ------------------------------------------------------------------ */
/*  Loading and empty                                                 */
/* ------------------------------------------------------------------ */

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

/** The shape of a search result: avatar, name, one line of context. */
export function SkeletonRows({ rows = 3 }: { rows?: number }) {
  return (
    <div role="status" aria-label="Loading" className="space-y-2.5">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="panel flex items-center gap-3.5 p-3.5">
          <Skeleton className="h-10 w-10 shrink-0 rounded-md" />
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
 * The shape of a COMPANY PAGE, which is not the shape of a list.
 *
 * The docblock above promises a skeleton matches what is coming; the company
 * shell then rendered `SkeletonRows` — three avatar-and-two-lines rows — while
 * waiting for a 44px display heading, a four-column stat rail and a two-column
 * reading layout. The page visibly jumped on arrival, which is the exact
 * failure the skeleton was written to prevent. So: a heading block, a stat
 * rail, a rail column.
 */
export function SkeletonCompanyPage() {
  return (
    <div role="status" aria-label="Loading this company" className="space-y-10">
      <div className="space-y-3">
        <Skeleton className="h-10 w-2/3 max-w-md rounded-md" />
        <Skeleton className="h-3 w-40" />
      </div>
      <div className="grid grid-cols-2 gap-x-4 gap-y-6 sm:grid-cols-4">
        {Array.from({ length: 4 }, (_, i) => (
          <div key={i} className="space-y-2">
            <Skeleton className="h-7 w-14 rounded-md" />
            <Skeleton className="h-2.5 w-20" />
            <Skeleton className="h-2.5 w-16" />
          </div>
        ))}
      </div>
      <div className="grid gap-x-10 gap-y-8 lg:grid-cols-[minmax(0,1fr)_17rem]">
        <div className="min-w-0 space-y-6">
          <Skeleton className="h-3 w-32" />
          <div className="space-y-2.5">
            {Array.from({ length: 4 }, (_, i) => (
              <Skeleton key={i} className="h-11 rounded-md" />
            ))}
          </div>
          <Skeleton className="h-3 w-40" />
          <div className="space-y-2.5">
            {Array.from({ length: 3 }, (_, i) => (
              <Skeleton key={i} className="h-11 rounded-md" />
            ))}
          </div>
        </div>
        <div className="order-first space-y-4 lg:order-none">
          <Skeleton className="h-32 rounded-panel" />
          <Skeleton className="h-24 rounded-panel" />
        </div>
      </div>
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
  icon = "document",
  children,
  action,
}: {
  title: string;
  icon?: IconName;
  children?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <div className="rounded-panel border border-dashed border-line-strong px-6 py-10 text-center">
      <Icon name={icon} size={22} className="mx-auto text-ink-faint" />
      <h3 className="mt-3 text-section font-semibold text-ink">{title}</h3>
      {children && (
        <div className="mx-auto mt-1.5 max-w-md text-sm text-ink-soft">{children}</div>
      )}
      {action && <div className="mt-5 flex flex-wrap justify-center gap-2">{action}</div>}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Bars                                                              */
/* ------------------------------------------------------------------ */

/**
 * Counts, never percentages: at n = 11 a percentage fabricates precision.
 *
 * ── The `unit` prop, and why it is a tuple ──────────────────────────────────
 * This component used to hardcode its own suffix — `{count} report(s)` — and the
 * preparation screen passed it a MASTERY SCORE in [0, 1] scaled by 100. A
 * mastery of 0.62 rendered as:
 *
 *     arrays  ▓▓▓▓▓▓░░░░  62 reports
 *
 * There were three reports. The page then captioned itself *"Coverage bars, not
 * a readiness score. A single number like '62% ready' is the most memorable
 * thing on a page and the least defensible"* — while displaying exactly that
 * number, mislabelled as evidence, in the module whose identity is "counts,
 * never percentages" and "if you cannot show the evidence, do not show the
 * number." The product's central promise, inverted by a prop mismatch.
 *
 * Two changes stop it recurring. `unit` is explicit here, and mastery no longer
 * comes near this component: it renders through core's `MasteryBar`, which
 * cannot show a bare number because it renders a WORD.
 *
 * A tuple rather than a single string plus an `s`: "company/companies" and
 * "person/people" are already in this codebase, and a pluraliser that guesses
 * is a bug waiting for its first irregular noun.
 */
export function CountBar({
  label,
  count,
  max,
  unit = ["report", "reports"],
  href,
}: {
  label: string;
  count: number;
  max: number;
  unit?: readonly [singular: string, plural: string];
  href?: string;
}) {
  const width = max > 0 ? Math.max(4, Math.round((count / max) * 100)) : 0;
  const body = (
    <>
      {/*
        Label above the bar on a phone, beside it from `sm`. At 375px a fixed
        `w-28` label and a `w-16` count left ~90px of track, so every topic's
        bar was within a few pixels of every other topic's — the chart said
        nothing at exactly the width most students read it at.
      */}
      <span className="min-w-0 flex-1 sm:flex sm:items-center sm:gap-3">
        <span className="block truncate text-sm capitalize sm:w-28 sm:shrink-0">{label}</span>
        <span className="mt-1 flex items-center gap-3 sm:mt-0 sm:min-w-0 sm:flex-1">
          <span className="h-1.5 min-w-0 flex-1 overflow-hidden rounded-full bg-surface-sunken">
            <span
              /*
                `ink-soft`, not `bg-confirmed`.

                Green means CONFIRMED in this design system — a fact with two
                or more independent sources. Here it meant "came up often",
                which is a frequency, not a verification state, and rendering
                it in the trust palette was a direct violation of the colour
                contract in the module that wrote the contract.
              */
              className="block h-full rounded-full bg-ink-soft/70 transition-[width] duration-500"
              style={{ width: `${width}%` }}
            />
          </span>
          <span className="provenance shrink-0 text-right tabular-nums" data-numeric>
            {count} {count === 1 ? unit[0] : unit[1]}
          </span>
        </span>
      </span>
    </>
  );
  return (
    <li className="flex items-center gap-3 py-1.5">
      {href ? (
        <a href={href} className="flex min-w-0 flex-1 items-center gap-3 hover:text-brand">
          {body}
        </a>
      ) : (
        body
      )}
    </li>
  );
}
