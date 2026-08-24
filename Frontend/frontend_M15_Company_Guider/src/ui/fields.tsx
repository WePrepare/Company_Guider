/**
 * Form controls.
 *
 * ── Why these exist ─────────────────────────────────────────────────────────
 * The submission form is this module's declared moat — the thing no
 * competitor has, the reason the corpus exists at all — and it was the only
 * screen in the app that imported none of the primitives. Four hand-rolled
 * buttons, a 20px `h1` where every other page has 28px, 4px corners where
 * everything else has 6 or 10, and `bg-surface-raised` on every field: a token
 * that was used four times in `@ai/core` and **defined nowhere**, so in Tailwind
 * v4 the utility was never generated and every input, select and textarea on the
 * page rendered with no background at all — distinguishable from the page only
 * by a border measuring 1.26:1. On a laptop at moderate brightness the form was
 * close to invisible as a form.
 *
 * ── The two rules baked in here ─────────────────────────────────────────────
 * 1. **Every boundary is `line-strong` (3.36:1).** A form field is a UI
 *    component under WCAG 1.4.11, which asks for 3:1 — not the decorative
 *    hairline the rest of the page uses.
 * 2. **Every target is 44px on a touch screen.** §8 says "thumb-optimised with
 *    large chips"; the chips shipped at 22px tall and the Likert buttons at 28px,
 *    in the same paragraph of the same spec. The `.tap-target` utility grows the
 *    HIT AREA without growing the glyph, so a 28px chip still looks like a 28px
 *    chip and is still a 44px target.
 */

import { useId, type ReactNode } from "react";

import { Icon } from "./Icon";

/*
  One definition of "what a field looks like", so the six inputs on the
  submission form, the five on the curation screen and the two in the report
  dialog cannot drift apart.
*/
const FIELD_BASE =
  "w-full rounded-md border border-line-strong bg-surface px-3 py-2 text-sm text-ink " +
  "transition-[border-color,box-shadow] outline-none placeholder:text-ink-faint " +
  "hover:border-ink-faint focus:border-brand focus:ring-2 focus:ring-brand/25 " +
  "disabled:cursor-not-allowed disabled:opacity-60 " +
  "aria-invalid:border-contested aria-invalid:ring-contested/25";

/**
 * A labelled field.
 *
 * Owns the id wiring so no caller has to invent a unique string — and so a
 * hint and an error are actually ASSOCIATED with the input rather than merely
 * sitting near it. `aria-describedby` is what makes a screen reader read "this
 * is shown word for word" as part of the field instead of as stray text.
 *
 * `children` is a render prop rather than an element, because the ids have to
 * reach the control and React cannot inject props into arbitrary children
 * without cloning, which breaks as soon as someone wraps their input in a div.
 */
export function Field({
  label,
  hint,
  error,
  optional,
  children,
}: {
  label: ReactNode;
  hint?: ReactNode;
  error?: string | null;
  optional?: boolean;
  children: (ids: { id: string; describedBy: string | undefined; invalid: boolean }) => ReactNode;
}) {
  const id = useId();
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  const describedBy =
    [hint ? hintId : null, error ? errorId : null].filter(Boolean).join(" ") || undefined;

  return (
    <div>
      <label htmlFor={id} className="text-sm font-medium text-ink">
        {label}
        {optional && <span className="ml-1.5 font-normal text-ink-faint">optional</span>}
      </label>
      {hint && (
        <p id={hintId} className="mt-0.5 text-xs text-ink-soft">
          {hint}
        </p>
      )}
      <div className="mt-1.5">
        {children({ id, describedBy, invalid: Boolean(error) })}
      </div>
      {error && (
        <p id={errorId} className="mt-1.5 flex items-center gap-1.5 text-xs text-contested">
          <Icon name="alert" size={13} />
          {error}
        </p>
      )}
    </div>
  );
}

export function TextInput({
  className = "",
  ...props
}: React.InputHTMLAttributes<HTMLInputElement>) {
  return <input {...props} className={`${FIELD_BASE} ${className}`} />;
}

export function TextArea({
  className = "",
  ...props
}: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea {...props} className={`${FIELD_BASE} resize-y ${className}`} />;
}

/**
 * A select.
 *
 * The chevron is drawn rather than left to the platform: a native arrow on
 * Windows is a different size, colour and inset from the one on macOS, and it
 * is the one control that makes a careful form look unstyled on exactly one OS.
 */
export function SelectInput({
  className = "",
  children,
  ...props
}: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <div className="relative">
      <select
        {...props}
        className={`${FIELD_BASE} cursor-pointer appearance-none pr-9 ${className}`}
      >
        {children}
      </select>
      <Icon
        name="chevronDown"
        size={15}
        className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 text-ink-faint"
      />
    </div>
  );
}

/**
 * A tappable chip, for topic selection.
 *
 * Shipped at `px-2 py-0.5 text-xs` ≈ 22px tall, in a form whose specification
 * says "thumb-optimised with large chips" and against a WCAG minimum of 44.
 * Now 32px of visible chip and a 44px hit area, with the check mark carrying
 * the selected state so it is not a colour-only signal.
 */
export function Chip({
  selected,
  children,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { selected: boolean }) {
  return (
    <button
      {...props}
      type="button"
      aria-pressed={selected}
      className={[
        "tap-target inline-flex min-h-8 items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium",
        "transition-colors duration-150",
        selected
          ? "border-brand bg-brand text-on-brand"
          : "border-line-strong bg-surface text-ink-soft hover:border-brand hover:text-ink",
      ].join(" ")}
    >
      {selected && <Icon name="check" size={12} strokeWidth={2.25} />}
      {children}
    </button>
  );
}

/**
 * A 1–5 rating row.
 *
 * A `radiogroup` rather than five `aria-pressed` buttons: the values are
 * mutually exclusive, which is what a radio group means, and it is what gives a
 * screen-reader user arrow-key navigation and a "3 of 5" position announcement
 * for free. Five independent toggles announce nothing about the set.
 *
 * `null` is a first-class value with its own control. "Skip" is not the absence
 * of an answer, it is the answer "I would rather not say", and the aggregate on
 * the experiences screen depends on being able to tell those apart.
 */
export function LikertRow({
  label,
  value,
  onChange,
  low = "poor",
  high = "great",
}: {
  label: string;
  value: number | null;
  onChange: (next: number | null) => void;
  low?: string;
  high?: string;
}) {
  const groupId = useId();
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2 border-b border-hairline py-2.5 last:border-b-0">
      <span id={groupId} className="w-full text-sm text-ink sm:w-44 sm:shrink-0">
        {label}
      </span>
      <div role="radiogroup" aria-labelledby={groupId} className="flex items-center gap-1.5">
        {/*
          Fixed-width anchors, right- and left-aligned into the group.

          "rude"/"respectful" and "worrying"/"reasonable" are different lengths,
          and with auto width every row's five buttons started at a different x —
          four rating rows that do not line up into a column, which is the one
          thing a rating grid has to do. The width is what makes it a grid.
        */}
        <span aria-hidden className="provenance hidden w-16 text-right sm:inline">
          {low}
        </span>
        {[1, 2, 3, 4, 5].map((n) => (
          <button
            key={n}
            type="button"
            role="radio"
            aria-checked={value === n}
            aria-label={`${n} out of 5`}
            // Only the selected radio — or the first, when none is — is a tab
            // stop; the arrow keys move within the group. Five tab stops per
            // row would put twenty of them between the ratings and Submit.
            tabIndex={value === n || (value === null && n === 1) ? 0 : -1}
            onKeyDown={(event) => {
              if (event.key === "ArrowRight" || event.key === "ArrowDown") {
                event.preventDefault();
                onChange(Math.min(5, (value ?? 0) + 1));
              }
              if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
                event.preventDefault();
                onChange(Math.max(1, (value ?? 2) - 1));
              }
            }}
            onClick={() => onChange(n)}
            className={[
              "tap-target grid h-9 w-9 place-items-center rounded-md border text-sm font-medium",
              "transition-colors duration-150",
              value === n
                ? "border-brand bg-brand text-on-brand"
                : "border-line-strong bg-surface text-ink-soft hover:border-brand hover:text-ink",
            ].join(" ")}
          >
            {n}
          </button>
        ))}
        <span aria-hidden className="provenance hidden w-20 sm:inline">
          {high}
        </span>
        <button
          type="button"
          onClick={() => onChange(null)}
          aria-pressed={value === null}
          className={`tap-target ml-1 min-h-9 rounded-md px-2 text-xs ${
            value === null ? "text-ink" : "text-ink-faint hover:text-ink-soft"
          }`}
        >
          skip
        </button>
      </div>
    </div>
  );
}

/** A checkbox with its label as one target. */
export function CheckboxRow({
  checked,
  onChange,
  label,
  hint,
}: {
  checked: boolean;
  onChange: (next: boolean) => void;
  label: ReactNode;
  hint?: ReactNode;
}) {
  const id = useId();
  return (
    <div className="flex gap-3">
      <input
        id={id}
        type="checkbox"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
        className="mt-0.5 h-4.5 w-4.5 shrink-0 accent-brand"
      />
      <div className="min-w-0">
        <label htmlFor={id} className="text-sm text-ink">
          {label}
        </label>
        {hint && <p className="mt-0.5 text-xs text-ink-soft">{hint}</p>}
      </div>
    </div>
  );
}
