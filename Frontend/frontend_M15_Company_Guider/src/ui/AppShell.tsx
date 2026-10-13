/**
 * The app shell: a rail, a reading column, and ⌘K.
 *
 * Why a rail rather than the top bar it replaces. This module is used one
 * company at a time, and every screen except search is *about* that company —
 * its process, its questions, your gaps against it. A top bar has nowhere to
 * put that context, so it ends up repeated as a heading on every page and the
 * student loses track of which company they are reading. The rail holds the
 * company and its sections, permanently, and the content column holds one
 * thing at a time.
 *
 * The rail is dark so the reading column is the only bright surface on screen.
 *
 * ── What changed, and why it was not a style question ───────────────────────
 * The rail was `hidden md:flex`. Below 768px it did not exist — and neither did
 * any replacement, because the mobile bar held a wordmark, a search button and
 * the theme toggle and no navigation at all. From a company overview on a
 * phone there was no route to *What they ask*, *Student experiences*, *I gave
 * this drive* or *Official sources*: four of six sections unreachable, on a
 * placement-prep tool for Indian engineering students, whose device is a phone.
 *
 * So the rail's contents are now written once, in `RailNav`, and rendered in
 * two places: the sticky desktop rail, and a real navigation sheet behind a
 * menu button on mobile. One source, so a section added to one cannot go
 * missing from the other.
 */

import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";

import { CORE_VERSION } from "@ai/core";
import { useCompanySearch } from "../api";
import { useHostShell, type RailSection } from "./embed";
import { readable } from "../lib/labels";
import { Icon, MOD_KEY, type IconName } from "./Icon";
import { Modal, useFocusTrap } from "./Overlay";
import { Kbd, Skeleton } from "./primitives";

// Declared in embed.ts so the platform shell can name the same shape without
// importing this file's React tree. Re-exported here because four call sites
// and the module's public surface already import it from AppShell.
export type { RailSection } from "./embed";

/* ------------------------------------------------------------------ */
/*  Theme                                                             */
/* ------------------------------------------------------------------ */

type ThemeChoice = "system" | "light" | "dark";

/**
 * Three states, not two.
 *
 * Dark mode used to exist only under `[data-theme="dark"]`, with no
 * `prefers-color-scheme` fallback — so a student whose entire OS is dark got a
 * full-brightness app until they found a moon glyph in a sidebar that is
 * hidden on their phone. `theme.css` now honours the OS preference when
 * nothing is stamped, which means "follow my system" is a real, reachable state
 * and it is the DEFAULT.
 *
 * The attribute is applied by a blocking inline script in `index.html`, before
 * first paint. This component only writes it: reading `localStorage` in a
 * `useState` initialiser and applying it in a `useEffect` — the previous
 * arrangement — runs after the browser has already painted, so every single
 * load flashed white at a dark-mode user.
 */
function readTheme(): ThemeChoice {
  try {
    const saved = localStorage.getItem("m15.theme");
    if (saved === "dark" || saved === "light") return saved;
  } catch {
    /* private mode — "system" is the right answer anyway */
  }
  return "system";
}

const NEXT_THEME: Record<ThemeChoice, ThemeChoice> = {
  system: "light",
  light: "dark",
  dark: "system",
};

const THEME_ICON: Record<ThemeChoice, IconName> = {
  system: "monitor",
  light: "sun",
  dark: "moon",
};

const THEME_LABEL: Record<ThemeChoice, string> = {
  system: "Theme: following your system",
  light: "Theme: light",
  dark: "Theme: dark",
};

function ThemeToggle({ onRail = true }: { onRail?: boolean }) {
  const [theme, setTheme] = useState<ThemeChoice>(readTheme);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === "system") {
      delete root.dataset.theme;
      try {
        localStorage.removeItem("m15.theme");
      } catch {
        /* nothing to clean up if it was never written */
      }
      return;
    }
    root.dataset.theme = theme;
    try {
      localStorage.setItem("m15.theme", theme);
    } catch {
      /* the choice holds for this page load, which is better than an error */
    }
  }, [theme]);

  const next = NEXT_THEME[theme];
  return (
    <button
      type="button"
      onClick={() => setTheme(next)}
      className={`tap-target grid h-8 w-8 place-items-center rounded-md transition-colors ${
        onRail
          ? "text-rail-ink-soft hover:bg-rail-raised hover:text-rail-ink"
          : "text-ink-soft hover:bg-surface-sunken hover:text-ink"
      }`}
      // The current state AND the next one: a single-button cycle whose label
      // says only where it is going teaches the user nothing about where it is.
      aria-label={`${THEME_LABEL[theme]}. Switch to ${next === "system" ? "your system setting" : next}.`}
      title={THEME_LABEL[theme]}
    >
      <Icon name={THEME_ICON[theme]} size={16} />
    </button>
  );
}

/* ------------------------------------------------------------------ */
/*  Command palette                                                   */
/* ------------------------------------------------------------------ */

/**
 * ⌘K over the company list, plus the places you can go.
 *
 * Uses the same `/v1/companies?q=` the search page uses — one endpoint, one
 * alias-resolution behaviour, so "NQT" finds TCS here exactly as it does
 * there.
 *
 * ── The accessibility rebuild ──────────────────────────────────────────────
 * This was `role="dialog"` on a div containing a plain `<input>` and a list of
 * `<button>`s, with arrow keys moving a `cursor` index that changed a
 * background colour. To a screen reader that is a text box next to some
 * buttons: pressing ↓ announced nothing, because nothing about the active item
 * was exposed. It is now the real pattern — a `combobox` owning a `listbox`,
 * with `aria-activedescendant` naming the highlighted option — which is what
 * makes ↑↓ audible instead of merely visible. Focus trapping, Escape and focus
 * restoration come from `Modal`.
 */
interface PaletteAction {
  id: string;
  label: string;
  hint?: string;
  icon: IconName;
  to: string;
}

function CommandPalette({
  open,
  onClose,
  sections,
  context,
}: {
  open: boolean;
  onClose: () => void;
  sections?: RailSection[];
  context?: { title: string; sub?: string };
}) {
  const [q, setQ] = useState("");
  const [cursor, setCursor] = useState(0);
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const listId = useId();
  const { data, isLoading } = useCompanySearch(q);

  const companies = useMemo(() => (data ?? []).slice(0, 6), [data]);

  /*
    The sections of the company you are already looking at, offered as
    destinations. A palette that can only jump between companies is half a
    palette — the commonest keyboard move in this module is "same company,
    different section", and it was the one thing ⌘K could not do.
  */
  const actions = useMemo<PaletteAction[]>(() => {
    const here: PaletteAction[] = (sections ?? [])
      .filter((section) => !section.disabledReason)
      .map((section) => ({
        id: `section:${section.to}`,
        label: section.label,
        // No `hint`: the group heading above already names the company, and
        // repeating it on every row is noise in a list you scan by first word.
        icon: section.icon ?? "chevronRight",
        to: section.to,
      }));
    const global: PaletteAction[] = [
      { id: "go:home", label: "Home", hint: "the platform", icon: "compass", to: "/" },
      {
        id: "go:companies",
        label: "All companies",
        hint: "search",
        icon: "search",
        to: "/companies",
      },
    ];
    const needle = q.trim().toLowerCase();
    const all = [...here, ...global];
    if (!needle) return all.slice(0, 8);
    return all
      .filter((action) => action.label.toLowerCase().includes(needle))
      .slice(0, 4);
  }, [sections, context?.title, q]);

  // One flat list, because one cursor moves through it. Building the visual
  // groups from a flat array — rather than tracking a group index and an item
  // index — is what keeps ↑↓ from ever landing on a heading.
  const items = useMemo(
    () => [
      ...companies.map((company) => ({ kind: "company" as const, company })),
      ...actions.map((action) => ({ kind: "action" as const, action })),
    ],
    [companies, actions],
  );

  useEffect(() => {
    if (open) {
      setQ("");
      setCursor(0);
    }
  }, [open]);

  // Clamp when the result set shrinks under the cursor, or Enter fires on
  // whatever happens to be at a stale index.
  useEffect(() => {
    setCursor((c) => (c >= items.length ? Math.max(0, items.length - 1) : c));
  }, [items.length]);

  const go = useCallback(
    (to: string) => {
      onClose();
      navigate(to);
    },
    [navigate, onClose],
  );

  const optionId = (index: number) => `${listId}-option-${index}`;

  const onKeyDown = (event: React.KeyboardEvent) => {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setCursor((c) => (items.length === 0 ? 0 : (c + 1) % items.length));
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      setCursor((c) => (items.length === 0 ? 0 : (c - 1 + items.length) % items.length));
    }
    if (event.key === "Enter") {
      const item = items[cursor];
      if (!item) return;
      event.preventDefault();
      go(item.kind === "company" ? `/companies/${item.company.id}` : item.action.to);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      label="Find a company or a section"
      align="top"
      className="max-w-xl overflow-hidden"
    >
      <div className="flex items-center gap-2.5 border-b border-line px-4">
        <Icon name="search" size={17} className="text-ink-faint" />
        <input
          ref={inputRef}
          value={q}
          onChange={(event) => {
            setQ(event.target.value);
            setCursor(0);
          }}
          onKeyDown={onKeyDown}
          placeholder="Find a company, or jump to a section…"
          className="w-full bg-transparent py-3.5 text-section text-ink outline-none placeholder:text-ink-faint"
          role="combobox"
          aria-expanded
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={items[cursor] ? optionId(cursor) : undefined}
          aria-label="Find a company or a section"
          autoComplete="off"
          spellCheck={false}
        />
      </div>

      <div id={listId} role="listbox" aria-label="Results" className="max-h-80 overflow-y-auto p-1.5">
        {isLoading && <Skeleton className="m-2 h-10" />}

        {!isLoading && items.length === 0 && (
          <p className="px-3 py-6 text-center text-sm text-ink-faint">
            {q ? `Nothing matches “${q}”.` : "Type a name, or any alias."}
          </p>
        )}

        {items.map((item, index) => {
          const active = index === cursor;
          // The first row of each kind gets a heading above it. Two ungrouped
          // lists of similar-looking rows — six companies then five section
          // links — read as one list of eleven arbitrary things.
          const startsGroup = index === 0 || items[index - 1].kind !== item.kind;
          const common = [
            "flex w-full cursor-pointer items-center gap-3 rounded-md px-3 py-2 text-left",
            active ? "bg-brand-soft text-brand" : "text-ink",
          ].join(" ");

          // `role="option"` on a div, not a <button>: a button inside a listbox
          // is invalid ARIA, and the keyboard already works through the
          // combobox, so the element needs to be clickable and nothing more.
          // `onMouseDown` rather than `onClick` — the input must not blur first.
          return (
            <div key={item.kind === "company" ? item.company.id : item.action.id}>
              {startsGroup && (
                /*
                  `role="presentation"`, because a listbox may only contain
                  options and groups — a stray div with an implicit role makes
                  the whole widget invalid, and a screen reader stops reporting
                  "3 of 11". The heading is a visual aid only; the options
                  themselves already say what they are.
                */
                <p
                  role="presentation"
                  className="rule-label px-3 pt-2.5 pb-1 first:pt-1"
                >
                  {item.kind === "company"
                    ? "Companies"
                    : context
                      ? `Go to · ${context.title}`
                      : "Go to"}
                </p>
              )}
              <div
                id={optionId(index)}
                role="option"
                aria-selected={active}
                onMouseEnter={() => setCursor(index)}
                onMouseDown={(event) => {
                  event.preventDefault();
                  go(item.kind === "company" ? `/companies/${item.company.id}` : item.action.to);
                }}
                className={common}
              >
                {item.kind === "company" ? (
                  <>
                    <Icon name="building" size={15} className="text-ink-faint" />
                    <span className="min-w-0 flex-1 truncate text-sm font-medium">
                      {item.company.canonical_name}
                    </span>
                    <span className="provenance hidden truncate sm:block">
                      {[readable(item.company.sector), item.company.hq].filter(Boolean).join(" · ")}
                    </span>
                  </>
                ) : (
                  <>
                    <Icon name={item.action.icon} size={15} className="text-ink-faint" />
                    <span className="min-w-0 flex-1 truncate text-sm">{item.action.label}</span>
                    {item.action.hint && (
                      <span className="provenance hidden truncate sm:block">
                        {item.action.hint}
                      </span>
                    )}
                  </>
                )}
              </div>
            </div>
          );
        })}
      </div>

      <p className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-line px-4 py-2 text-xs text-ink-faint">
        <span className="flex items-center gap-1.5">
          <Kbd>↑</Kbd>
          <Kbd>↓</Kbd> move
        </span>
        <span className="flex items-center gap-1.5">
          <Kbd>↵</Kbd> open
        </span>
        <span className="flex items-center gap-1.5">
          <Kbd>esc</Kbd> close
        </span>
      </p>
    </Modal>
  );
}

/* ------------------------------------------------------------------ */
/*  Rail contents — written once, rendered on desktop and on mobile    */
/* ------------------------------------------------------------------ */

function RailNav({
  sections,
  context,
  onNavigate,
}: {
  sections?: RailSection[];
  context?: { title: string; sub?: string };
  /** Closes the mobile sheet. Absent on the desktop rail. */
  onNavigate?: () => void;
}) {
  if (!context && (!sections || sections.length === 0)) return null;

  return (
    <>
      {context && (
        <div className="border-t border-rail-line px-4 pt-4">
          <p className="text-sm font-semibold text-rail-ink">{context.title}</p>
          {context.sub && (
            <p className="provenance mt-0.5 text-rail-ink-soft">{context.sub}</p>
          )}
        </div>
      )}

      {sections && sections.length > 0 && (
        <nav aria-label="Sections" className="mt-3 flex-1 space-y-0.5 px-2">
          {sections.map((item) =>
            item.disabledReason ? (
              /*
                Dimmed WITH A REASON, not hidden. A hidden link teaches nothing;
                "needs at least three reports" teaches the student what the
                product is waiting for — which is why the dim can never be so
                deep that the teaching becomes unreadable. It was 2.45:1;
                `rail-ink-dim` is 4.01:1, and the reason is now visible text on
                mobile rather than a `title` attribute a touch screen cannot
                show at all.
              */
              <div
                key={item.to}
                className="rounded-md px-2.5 py-1.5 text-rail-ink-dim"
                aria-disabled="true"
              >
                <span className="flex items-center gap-2 text-sm">
                  <Icon name={item.icon ?? "slash"} size={15} />
                  <span className="flex-1 truncate">{item.label}</span>
                  <Icon name="slash" size={13} title={`${item.label}: not available yet`} />
                </span>
                <span className="provenance mt-0.5 block text-rail-ink-dim md:hidden">
                  {item.disabledReason}
                </span>
              </div>
            ) : (
              <NavLink
                key={item.to}
                to={item.to}
                end
                onClick={onNavigate}
                className={({ isActive }) =>
                  [
                    "relative flex items-center gap-2 rounded-md px-2.5 py-1.5 text-sm transition-colors",
                    isActive
                      ? "bg-rail-raised font-medium text-rail-ink"
                      : "text-rail-ink-soft hover:bg-rail-raised/60 hover:text-rail-ink",
                  ].join(" ")
                }
              >
                {({ isActive }) => (
                  <>
                    {/* A 2px brand bar, so "where am I" survives greyscale and
                        does not depend on telling two dark greys apart. */}
                    {isActive && (
                      <span
                        aria-hidden
                        className="absolute top-1.5 bottom-1.5 -left-0.5 w-0.5 rounded-full bg-brand"
                      />
                    )}
                    <Icon name={item.icon ?? "chevronRight"} size={15} />
                    <span className="flex-1 truncate">{item.label}</span>
                    {item.badge !== undefined && (
                      <span className="provenance text-rail-ink-soft" data-numeric>
                        {item.badge}
                      </span>
                    )}
                  </>
                )}
              </NavLink>
            ),
          )}
        </nav>
      )}
    </>
  );
}

function Wordmark({ onRail = true }: { onRail?: boolean }) {
  return (
    <span className="flex min-w-0 items-center gap-2.5">
      <span
        aria-hidden
        className="grid h-7 w-7 shrink-0 place-items-center rounded-md bg-brand text-on-brand"
      >
        <Icon name="listChecks" size={15} strokeWidth={2} />
      </span>
      <span
        className={`truncate text-sm font-semibold ${onRail ? "text-rail-ink" : "text-ink"}`}
      >
        AI Interviewer
      </span>
    </span>
  );
}

function SearchTrigger({ onOpen }: { onOpen: () => void }) {
  return (
    <button
      type="button"
      onClick={onOpen}
      className="mx-3 flex min-h-9 items-center gap-2 rounded-md border border-rail-line px-2.5 py-1.5 text-left text-xs text-rail-ink-soft transition-colors hover:border-rail-ink-dim hover:text-rail-ink"
    >
      <Icon name="search" size={14} />
      <span className="flex-1">Find a company</span>
      {/* `Ctrl` on Windows, `⌘` on a Mac. The handler always accepted both; the
          label used to say ⌘ everywhere, which taught the wrong shortcut to
          every student on a laptop. */}
      <kbd className="rounded border border-rail-line px-1 py-px font-mono text-[10px]">
        {MOD_KEY}K
      </kbd>
    </button>
  );
}

/* ------------------------------------------------------------------ */
/*  The mobile navigation sheet                                        */
/* ------------------------------------------------------------------ */

function NavSheet({
  open,
  onClose,
  sections,
  context,
  onOpenPalette,
}: {
  open: boolean;
  onClose: () => void;
  sections?: RailSection[];
  context?: { title: string; sub?: string };
  onOpenPalette: () => void;
}) {
  const panelRef = useRef<HTMLDivElement>(null);
  useFocusTrap(panelRef, open, onClose);

  if (!open) return null;

  return createPortal(
    <div
      className="fixed inset-0 z-40 bg-scrim backdrop-blur-[2px] md:hidden"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-label="Navigation"
        className="flex h-full w-[19rem] max-w-[85vw] flex-col overflow-y-auto border-r border-rail-line bg-rail shadow-raised"
      >
        <div className="flex items-center gap-2 px-4 py-4">
          <Link to="/" onClick={onClose}>
            <Wordmark />
          </Link>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation"
            className="tap-target ml-auto grid h-8 w-8 place-items-center rounded-md text-rail-ink-soft hover:bg-rail-raised hover:text-rail-ink"
          >
            <Icon name="close" size={17} />
          </button>
        </div>

        <SearchTrigger
          onOpen={() => {
            onClose();
            onOpenPalette();
          }}
        />

        <div className="mt-5">
          <RailNav sections={sections} context={context} onNavigate={onClose} />
        </div>

        <div className="mt-auto flex items-center gap-2 border-t border-rail-line px-4 py-3">
          <p className="provenance flex-1 text-rail-ink-soft">M15 · Company Guider</p>
          <ThemeToggle />
        </div>
      </div>
    </div>,
    document.body,
  );
}

/* ------------------------------------------------------------------ */
/*  The shell                                                         */
/* ------------------------------------------------------------------ */

export function AppShell({
  children,
  sections,
  context,
}: {
  children: React.ReactNode;
  /** Section links for the current company, or the global ones on search. */
  sections?: RailSection[];
  /** Company name + one line of context, shown above the sections. */
  context?: { title: string; sub?: string };
}) {
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [navOpen, setNavOpen] = useState(false);
  const location = useLocation();
  const host = useHostShell();

  // Serialised, because `sections` is rebuilt on every render by every caller
  // and an object identity in the dependency list would publish in a loop.
  const railKey = JSON.stringify({ context, sections });
  useEffect(() => {
    host?.publish({ context, sections });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [host, railKey]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPaletteOpen((open) => !open);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    setPaletteOpen(false);
    setNavOpen(false);
  }, [location.pathname]);

  const closePalette = useCallback(() => setPaletteOpen(false), []);

  /*
    Inside the platform shell: the host owns the frame and has just been handed
    this route's rail contents. The palette stays, because it is a keyboard
    affordance rather than chrome and losing Cmd+K inside the shell would make
    the shell the worse place to use this module.
  */
  if (host) {
    return (
      <>
        {children}
        <CommandPalette
          open={paletteOpen}
          onClose={closePalette}
          sections={sections}
          context={context}
        />
      </>
    );
  }

  return (
    <div className="flex min-h-screen bg-canvas">
      {/* The rail is the first thing in the DOM, so a keyboard user would
          otherwise tab through nine links to reach the page they asked for. */}
      <a href="#main" className="skip-link">
        Skip to content
      </a>

      {/* ---------- rail (md and up) ---------- */}
      <div className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-rail-line bg-rail md:flex">
        <div className="flex items-center gap-2 px-4 py-4">
          <Link to="/" className="min-w-0">
            <Wordmark />
          </Link>
          <span className="ml-auto">
            <ThemeToggle />
          </span>
        </div>

        <SearchTrigger onOpen={() => setPaletteOpen(true)} />

        <div className="mt-6 flex min-h-0 flex-1 flex-col">
          <RailNav sections={sections} context={context} />
        </div>

        {/* The module code lives HERE — small, at the bottom, where it helps
            somebody building the platform orient themselves — and not in the
            browser tab, where it was the only thing a student could see. */}
        <p className="provenance mt-auto flex items-baseline gap-1.5 border-t border-rail-line px-4 py-3 text-rail-ink-soft">
          <span>M15 · Company Guider</span>
          <span className="ml-auto opacity-70">core {CORE_VERSION}</span>
        </p>
      </div>

      {/* ---------- content ---------- */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Mobile chrome. The menu button is the whole point: it opens the same
            navigation the desktop rail draws, from the same array. */}
        <div className="sticky top-0 z-20 flex items-center gap-2 border-b border-line bg-canvas/90 px-3 py-2 backdrop-blur md:hidden">
          <button
            type="button"
            onClick={() => setNavOpen(true)}
            aria-label="Open navigation"
            aria-expanded={navOpen}
            className="tap-target grid h-9 w-9 place-items-center rounded-md text-ink-soft hover:bg-surface-sunken hover:text-ink"
          >
            <Icon name="menu" size={19} />
          </button>
          <Link to="/" className="min-w-0">
            <Wordmark onRail={false} />
          </Link>
          <button
            type="button"
            onClick={() => setPaletteOpen(true)}
            aria-label="Find a company"
            className="tap-target ml-auto grid h-9 w-9 place-items-center rounded-md text-ink-soft hover:bg-surface-sunken hover:text-ink"
          >
            <Icon name="search" size={18} />
          </button>
          <ThemeToggle onRail={false} />
        </div>

        {/*
          `key` on the route path so the entrance animation replays per
          navigation. 140ms and 4px — enough to register that the page changed,
          short enough that clicking through six sections never waits for it,
          and disabled wholesale by core's prefers-reduced-motion block.
        */}
        <main
          id="main"
          key={location.pathname}
          className="rise-in mx-auto w-full max-w-4xl flex-1 px-5 py-8 md:px-10 md:py-12"
        >
          {children}
        </main>

        <footer className="border-t border-line px-5 py-5 md:px-10">
          <p className="provenance mx-auto flex max-w-4xl items-start gap-2">
            <Icon name="info" size={14} className="mt-0.5" />
            <span>
              Every fact here shows where it came from and when. If something looks wrong, tell
              us — that is how it gets fixed.
            </span>
          </p>
        </footer>
      </div>

      <NavSheet
        open={navOpen}
        onClose={() => setNavOpen(false)}
        sections={sections}
        context={context}
        onOpenPalette={() => setPaletteOpen(true)}
      />
      <CommandPalette
        open={paletteOpen}
        onClose={closePalette}
        sections={sections}
        context={context}
      />
    </div>
  );
}
