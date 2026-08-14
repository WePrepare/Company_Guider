/**
 * The app shell: a dark rail, a reading column, and ⌘K.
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
 */

import { useEffect, useMemo, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";

import { useCompanySearch } from "../api";
import { Skeleton } from "./primitives";

export interface RailSection {
  to: string;
  label: string;
  /** Small count or state shown right-aligned; omitted when there is nothing. */
  badge?: string | number;
  /** Rendered dimmed with a title explaining why. */
  disabledReason?: string;
}

function ThemeToggle() {
  const [theme, setTheme] = useState<"light" | "dark">(
    () => (localStorage.getItem("m15.theme") as "light" | "dark") || "light",
  );

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("m15.theme", theme);
  }, [theme]);

  return (
    <button
      type="button"
      onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
      className="rounded-md px-2 py-1 text-rail-ink-soft transition-colors hover:bg-white/5 hover:text-rail-ink"
      aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
    >
      <span aria-hidden className="text-sm">
        {theme === "dark" ? "☀" : "☾"}
      </span>
    </button>
  );
}

/**
 * ⌘K over the company list.
 *
 * Uses the same `/v1/companies?q=` the search page uses — one endpoint, one
 * alias-resolution behaviour, so "NQT" finds TCS here exactly as it does
 * there.
 */
function CommandPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [q, setQ] = useState("");
  const [cursor, setCursor] = useState(0);
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const { data, isLoading } = useCompanySearch(q);

  const results = useMemo(() => (data ?? []).slice(0, 8), [data]);

  useEffect(() => {
    if (open) {
      setQ("");
      setCursor(0);
      requestAnimationFrame(() => inputRef.current?.focus());
    }
  }, [open]);

  if (!open) return null;

  const go = (id: string) => {
    onClose();
    navigate(`/companies/${id}`);
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-ink/40 px-4 pt-[12vh] backdrop-blur-[2px]"
      onClick={onClose}
      role="presentation"
    >
      <div
        className="w-full max-w-xl overflow-hidden rounded-panel border border-line bg-surface shadow-raised"
        onClick={(event) => event.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-label="Find a company"
      >
        <input
          ref={inputRef}
          value={q}
          onChange={(event) => {
            setQ(event.target.value);
            setCursor(0);
          }}
          onKeyDown={(event) => {
            if (event.key === "Escape") onClose();
            if (event.key === "ArrowDown") {
              event.preventDefault();
              setCursor((c) => Math.min(c + 1, results.length - 1));
            }
            if (event.key === "ArrowUp") {
              event.preventDefault();
              setCursor((c) => Math.max(c - 1, 0));
            }
            if (event.key === "Enter" && results[cursor]) go(results[cursor].id);
          }}
          placeholder="Find a company…"
          className="w-full border-b border-line bg-transparent px-4 py-3.5 text-section text-ink outline-none placeholder:text-ink-faint"
        />
        <div className="max-h-80 overflow-y-auto p-1.5">
          {isLoading && <Skeleton className="m-2 h-10" />}
          {!isLoading && results.length === 0 && (
            <p className="px-3 py-6 text-center text-sm text-ink-faint">
              {q ? `Nothing matches “${q}”.` : "Type a name, or any alias."}
            </p>
          )}
          {results.map((company, index) => (
            <button
              key={company.id}
              type="button"
              onMouseEnter={() => setCursor(index)}
              onClick={() => go(company.id)}
              className={`flex w-full items-center gap-3 rounded-md px-3 py-2 text-left transition-colors ${
                index === cursor ? "bg-brand-soft text-brand" : "text-ink hover:bg-surface-sunken"
              }`}
            >
              <span className="min-w-0 flex-1 truncate text-sm font-medium">
                {company.canonical_name}
              </span>
              <span className="provenance truncate">
                {[company.sector, company.hq].filter(Boolean).join(" · ")}
              </span>
            </button>
          ))}
        </div>
        <p className="provenance border-t border-line px-4 py-2">
          ↑↓ move · ↵ open · esc close
        </p>
      </div>
    </div>
  );
}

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
  const location = useLocation();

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

  useEffect(() => setPaletteOpen(false), [location.pathname]);

  return (
    <div className="flex min-h-screen bg-canvas">
      {/* ---------- rail ---------- */}
      <div className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-rail-line bg-rail md:flex">
        <div className="flex items-center gap-2.5 px-4 py-4">
          <Link to="/companies" className="flex min-w-0 items-center gap-2.5">
            <span
              aria-hidden
              className="grid h-7 w-7 shrink-0 place-items-center rounded-md bg-brand text-xs font-bold text-white"
            >
              ai
            </span>
            <span className="truncate text-sm font-semibold text-rail-ink">AI Interviewer</span>
          </Link>
          <span className="ml-auto">
            <ThemeToggle />
          </span>
        </div>

        <button
          type="button"
          onClick={() => setPaletteOpen(true)}
          className="mx-3 flex items-center gap-2 rounded-md border border-rail-line px-2.5 py-1.5 text-left text-xs text-rail-ink-soft transition-colors hover:border-white/25 hover:text-rail-ink"
        >
          <span aria-hidden>⌕</span>
          <span className="flex-1">Find a company</span>
          <kbd className="rounded border border-rail-line px-1 py-px font-mono text-[10px]">⌘K</kbd>
        </button>

        {context && (
          <div className="mt-6 border-t border-rail-line px-4 pt-4">
            <p className="truncate text-sm font-semibold text-rail-ink">{context.title}</p>
            {context.sub && (
              <p className="provenance mt-0.5 truncate text-rail-ink-soft">{context.sub}</p>
            )}
          </div>
        )}

        {sections && sections.length > 0 && (
          <nav aria-label="Sections" className="mt-3 flex-1 space-y-0.5 px-2">
            {sections.map((item) =>
              item.disabledReason ? (
                <span
                  key={item.to}
                  title={item.disabledReason}
                  className="flex cursor-not-allowed items-center gap-2 rounded-md px-2.5 py-1.5 text-sm text-rail-ink-soft/50"
                >
                  <span className="flex-1 truncate">{item.label}</span>
                  <span aria-hidden className="text-[10px]">
                    ⊘
                  </span>
                </span>
              ) : (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end
                  className={({ isActive }) =>
                    [
                      "flex items-center gap-2 rounded-md px-2.5 py-1.5 text-sm transition-colors",
                      isActive
                        ? "bg-white/10 font-medium text-rail-ink"
                        : "text-rail-ink-soft hover:bg-white/5 hover:text-rail-ink",
                    ].join(" ")
                  }
                >
                  <span className="flex-1 truncate">{item.label}</span>
                  {item.badge !== undefined && (
                    <span className="font-mono text-[10px] text-rail-ink-soft" data-numeric>
                      {item.badge}
                    </span>
                  )}
                </NavLink>
              ),
            )}
          </nav>
        )}

        <p className="provenance mt-auto border-t border-rail-line px-4 py-3 text-rail-ink-soft">
          M15 · Company Guider
        </p>
      </div>

      {/* ---------- content ---------- */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Mobile chrome: the rail is hidden, so the palette has to be reachable. */}
        <div className="sticky top-0 z-20 flex items-center gap-3 border-b border-line bg-canvas/85 px-4 py-2.5 backdrop-blur md:hidden">
          <Link to="/companies" className="text-sm font-semibold text-ink">
            AI Interviewer
          </Link>
          <button
            type="button"
            onClick={() => setPaletteOpen(true)}
            className="ml-auto rounded-md border border-line px-2 py-1 text-xs text-ink-soft"
          >
            ⌕ Find
          </button>
          <ThemeToggle />
        </div>

        <main className="mx-auto w-full max-w-4xl flex-1 px-5 py-8 md:px-10 md:py-12">
          {children}
        </main>

        <footer className="border-t border-line px-5 py-5 md:px-10">
          <p className="provenance mx-auto max-w-4xl">
            Every fact here shows where it came from and when. If something looks wrong, tell
            us — that is how it gets fixed.
          </p>
        </footer>
      </div>

      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />
    </div>
  );
}
