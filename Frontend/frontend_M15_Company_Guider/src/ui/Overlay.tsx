/**
 * The overlay layer: one focus trap, one scroll lock, one Escape handler.
 *
 * ── Why a shared primitive ──────────────────────────────────────────────────
 * There were two modals — the command palette and the "something wrong?"
 * dialog — and each hand-rolled `fixed inset-0` with `role="dialog"` and
 * `aria-modal="true"` on a plain div. Both claims were false. Neither trapped
 * focus, so Tab walked straight out of the dialog and down the page behind it;
 * neither restored focus on close, so a keyboard user landed back at the top of
 * the document with no idea where they were; the palette's Escape key was
 * handled on the input, so pressing it with focus on a result did nothing.
 *
 * `aria-modal="true"` is a promise to a screen reader that the rest of the page
 * is unreachable. Making that promise without keeping it is worse than not
 * making it, because the assistive technology stops offering the user a way out.
 *
 * Four more specs need modal surfaces (M11's overlay indicators, M13's evidence
 * drawer, M04's delete confirmations, M16's evidence playback), so this is the
 * layer they build on rather than the fourth and fifth hand-rolled copy.
 */

import { useCallback, useEffect, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";

/*
  Anything that can hold focus, minus the things that only look like they can.
  `[tabindex="-1"]` is excluded deliberately: it is programmatically focusable
  but must never be a Tab stop, and including it is the usual bug that makes a
  trap cycle through a scroll container.
*/
const FOCUSABLE = [
  "a[href]",
  "button:not([disabled])",
  "input:not([disabled]):not([type='hidden'])",
  "select:not([disabled])",
  "textarea:not([disabled])",
  "[tabindex]:not([tabindex='-1'])",
].join(",");

function focusableWithin(root: HTMLElement): HTMLElement[] {
  return Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
    (element) =>
      !element.hasAttribute("aria-hidden") &&
      // A `display: none` ancestor still matches the selector. `offsetParent`
      // is null for those and cheap to read, and `position: fixed` elements —
      // which also report null — are covered by the rect check.
      (element.offsetParent !== null || element.getBoundingClientRect().height > 0),
  );
}

/**
 * Trap Tab inside `ref`, close on Escape, and put focus back where it was.
 *
 * Returns nothing and owns no state: the caller stays in charge of `open`, so
 * the same hook works for a dialog, a mobile nav sheet and a popover.
 */
export function useFocusTrap(
  ref: React.RefObject<HTMLElement | null>,
  open: boolean,
  onClose: () => void,
) {
  // Captured before the overlay steals focus, restored after it gives it back.
  const returnTo = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const container = ref.current;
    if (!container) return;

    returnTo.current = document.activeElement as HTMLElement | null;

    // Focus the first real control, or the container itself if there is none
    // yet — a dialog whose content is still loading must not leave focus on the
    // page behind it.
    const initial = focusableWithin(container)[0] ?? container;
    // A frame, so the element exists and is laid out. `requestAnimationFrame`
    // rather than a timeout: it is the first moment the browser can measure.
    const raf = requestAnimationFrame(() => initial.focus());

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.stopPropagation();
        onClose();
        return;
      }
      if (event.key !== "Tab") return;

      const items = focusableWithin(container);
      if (items.length === 0) {
        event.preventDefault();
        return;
      }
      const first = items[0];
      const last = items[items.length - 1];
      const active = document.activeElement;

      // Focus outside the container at all (a click on the backdrop, say)
      // brings it back rather than letting the next Tab escape.
      if (!container.contains(active)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
        return;
      }
      if (event.shiftKey && active === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && active === last) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener("keydown", onKeyDown, true);

    /*
      Scroll lock. `overflow: hidden` on <body> alone reflows the page by the
      scrollbar width, which makes the whole layout jump sideways as the dialog
      opens — so the width is compensated. On iOS Safari `overflow: hidden` does
      not hold at all, but the padding trick is harmless there and the phone
      layout has no visible scrollbar to compensate for.
    */
    const { body } = document;
    const previousOverflow = body.style.overflow;
    const previousPadding = body.style.paddingRight;
    const gutter = window.innerWidth - document.documentElement.clientWidth;
    body.style.overflow = "hidden";
    if (gutter > 0) body.style.paddingRight = `${gutter}px`;

    return () => {
      cancelAnimationFrame(raf);
      document.removeEventListener("keydown", onKeyDown, true);
      body.style.overflow = previousOverflow;
      body.style.paddingRight = previousPadding;
      // Restore, but only if the element is still in the document — a dialog
      // that navigated away has nothing to go back to, and focusing a detached
      // node silently sends focus to <body>.
      const target = returnTo.current;
      if (target && document.contains(target)) target.focus({ preventScroll: true });
    };
  }, [open, onClose, ref]);
}

/**
 * A modal surface, in a portal.
 *
 * The portal matters: both previous modals rendered inside the page tree, so
 * they inherited the stacking context of whatever section they were declared
 * in. `z-50` inside a `sticky` rail is not above a `sticky` header — it is
 * above its siblings and nothing else, which is why an overlay that "worked in
 * dev" starts rendering behind the mobile bar as soon as somebody adds a
 * transform to an ancestor.
 */
export function Modal({
  open,
  onClose,
  labelledBy,
  label,
  align = "center",
  className = "",
  children,
}: {
  open: boolean;
  onClose: () => void;
  /** Id of the heading inside the dialog. Preferred over `label`. */
  labelledBy?: string;
  /** Fallback when the dialog has no visible heading, e.g. the palette. */
  label?: string;
  align?: "center" | "top";
  className?: string;
  children: ReactNode;
}) {
  const panelRef = useRef<HTMLDivElement>(null);
  useFocusTrap(panelRef, open, onClose);

  // Stable identity, so the trap's effect does not tear down and rebuild — and
  // steal focus back to the first element — on every parent render.
  const close = useCallback(() => onClose(), [onClose]);

  if (!open) return null;

  return createPortal(
    <div
      className={`scrim-in fixed inset-0 z-50 flex justify-center overflow-y-auto bg-scrim px-4 backdrop-blur-[3px] ${
        align === "top" ? "items-start pt-[10vh] pb-8" : "items-center py-8"
      }`}
      // The backdrop closes on click, but only on its OWN click: without the
      // target check, a mouse-down inside the panel that drifts onto the
      // backdrop before mouse-up closes the dialog mid-text-selection.
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) close();
      }}
    >
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelledBy}
        aria-label={labelledBy ? undefined : label}
        className={`sheet-in relative w-full rounded-panel border border-line bg-surface shadow-raised ${className}`}
      >
        {children}
      </div>
    </div>,
    document.body,
  );
}
