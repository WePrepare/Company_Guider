/**
 * The home page.
 *
 * ── There wasn't one ────────────────────────────────────────────────────────
 * `/` did not render anything. It matched `path="*"` and redirected to
 * `/companies`, so a student who opened the root of the app landed in a search
 * box for one feature out of nineteen with no explanation of what the product
 * is, no sense of what else exists, and no way to discover any of it. So did
 * `/dashboard`, `/profile`, `/settings`, `/m01`…`/m19` and every typo — an
 * unknown route silently rewriting the address bar to a feature page is worse
 * than a 404, because the URL changes under the student and they never learn
 * they mistyped.
 *
 * Meanwhile `@ai/core` shipped a complete 19-row `MODULES` registry, with
 * `live` flags and a written blurb for each, and a finished `ModulePlaceholder`
 * component. Both were imported by nothing. The honest home page — *here is the
 * platform, this one works, these eighteen are coming* — was already 90%
 * written and never mounted, which made it the cheapest high-impact screen in
 * the repository.
 *
 * ── What it is for ─────────────────────────────────────────────────────────
 * Three jobs, in this order:
 *
 *   1. **Get a returning student back where they were.** Most visits are "the
 *      Zoho drive is on Thursday". Recently-opened companies sit at the top,
 *      above the explanation, because a student who knows what they want should
 *      never have to read a value proposition to get to it.
 *   2. **Say what is true about the product.** One module is built. Claiming
 *      otherwise on the front page and then rendering an empty screen is the
 *      failure every §8 spec in this project is written to avoid, and the
 *      registry already carries the honest answer.
 *   3. **State the trust model once.** "Every fact shows its source" is the
 *      whole reason to use this instead of a WhatsApp forward, and the company
 *      pages assume the student already knows it. This is where they learn it.
 */

import { Link } from "react-router-dom";

import { MODULES, type ModuleInfo } from "@ai/core";
import { globalSections } from "../nav";
import { useRecentCompanies } from "../lib/recent";
import { AppShell } from "../ui/AppShell";
import { readable } from "../lib/labels";
import { Icon, type IconName } from "../ui/Icon";
import { moduleIcon } from "../ui/moduleIcons";
import { Btn, BtnLink, Panel, Section, Skeleton } from "../ui/primitives";

/** The three rules, in the words a student would use. */
const PROMISES: { icon: IconName; title: string; body: string }[] = [
  {
    icon: "document",
    title: "Every fact carries its source",
    body: "Round formats, cutoffs and questions come from named report counts and dated sources you can open. Anything we cannot source, we do not show.",
  },
  {
    icon: "scales",
    title: "Disagreement is shown, not smoothed",
    body: "When two students remember a drive differently you see both versions with their counts. A single-source claim stays in the community tray and never looks like an established fact.",
  },
  {
    icon: "listChecks",
    title: "Counts, never percentages",
    body: "At eleven reports a percentage invents precision nobody has. You get “asked in 7 of 8 reports”, and never a readiness score we could not defend.",
  },
];

function ModuleCard({ module }: { module: ModuleInfo }) {
  const live = module.live;
  return (
    <Link
      to={module.path}
      className={[
        "group flex gap-3 rounded-panel border p-3.5 transition-colors",
        live
          ? "border-line bg-surface hover:border-brand-line hover:bg-brand-soft/40"
          : "border-dashed border-line bg-surface-sunken/50 hover:border-line-strong",
      ].join(" ")}
    >
      <Icon
        name={moduleIcon(module.id)}
        size={18}
        className={`mt-0.5 ${live ? "text-brand" : "text-ink-faint"}`}
      />
      <span className="min-w-0 flex-1">
        <span className="flex flex-wrap items-baseline gap-x-2">
          <span className="text-sm font-medium text-ink">{module.name}</span>
          {live ? (
            <span className="provenance text-confirmed">built</span>
          ) : (
            <span className="provenance">phase {module.phase}</span>
          )}
        </span>
        <span className="mt-0.5 block text-xs text-pretty text-ink-soft">{module.blurb}</span>
      </span>
      {live && (
        <Icon
          name="arrowRight"
          size={15}
          className="mt-0.5 text-ink-faint transition-transform duration-150 group-hover:translate-x-0.5 group-hover:text-brand"
        />
      )}
    </Link>
  );
}

export function HomePage() {
  const { companies, isLoading } = useRecentCompanies();
  const live = MODULES.filter((module) => module.live);
  const planned = MODULES.filter((module) => !module.live);

  return (
    <AppShell sections={globalSections()}>
      <header className="max-w-2xl">
        <p className="rule-label">Placement preparation · your campus</p>
        <h1 className="mt-2 text-display font-semibold text-balance text-ink">
          Know what the drive actually looks like before you sit it.
        </h1>
        <p className="measure mt-4 text-read text-pretty text-ink-soft">
          Round structure, real questions, cutoffs and what surprised people — assembled from your
          seniors' post-drive reports.{" "}
          <strong className="font-medium text-ink">
            Every fact shows its source and its date.
          </strong>
        </p>
        <div className="mt-6 flex flex-wrap gap-2">
          <BtnLink to="/companies" size="lg" icon="search">
            Find a company
          </BtnLink>
          {/*
            The palette is the fastest path for anyone who has used the app
            twice, and it was discoverable only by pressing a key combination
            nothing on screen mentioned. `Ctrl+K` is dispatched rather than
            wired to shell state so this button cannot go out of step with the
            handler that actually owns the shortcut.
          */}
          <Btn
            variant="secondary"
            size="lg"
            icon="command"
            onClick={() =>
              window.dispatchEvent(
                new KeyboardEvent("keydown", { key: "k", ctrlKey: true, bubbles: true }),
              )
            }
          >
            Quick find
          </Btn>
        </div>
      </header>

      {/* Above the explanation on purpose — see job 1 in the docblock. */}
      {(isLoading || companies.length > 0) && (
        <div className="mt-12">
          <Section label="Pick up where you left off" title="Recently opened" icon="clock">
            {isLoading ? (
              <div className="grid gap-2.5 sm:grid-cols-2">
                <Skeleton className="h-14 rounded-panel" />
                <Skeleton className="h-14 rounded-panel" />
              </div>
            ) : (
              <ul className="grid gap-2.5 sm:grid-cols-2">
                {companies.map((company) => (
                  <li key={company.id}>
                    <Link
                      to={`/companies/${company.id}`}
                      className="group flex items-center gap-3 rounded-panel border border-line bg-surface p-3 transition-colors hover:border-brand-line hover:bg-brand-soft/40"
                    >
                      <span
                        aria-hidden
                        className="grid h-9 w-9 shrink-0 place-items-center rounded-md border border-line bg-surface-sunken text-xs font-semibold text-ink-soft transition-colors group-hover:border-brand-line group-hover:text-brand"
                      >
                        {company.canonical_name.slice(0, 2).toUpperCase()}
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-sm font-medium text-ink">
                          {company.canonical_name}
                        </span>
                        <span className="provenance block truncate">
                          {[readable(company.sector), company.hq].filter(Boolean).join(" · ") ||
                            "no sector on record"}
                        </span>
                      </span>
                      <Icon
                        name="arrowRight"
                        size={15}
                        className="text-ink-faint transition-transform duration-150 group-hover:translate-x-0.5 group-hover:text-brand"
                      />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </Section>
        </div>
      )}

      <div className="mt-12">
        <Section label="Why you can trust the numbers" title="How this works" icon="info">
          <div className="grid gap-3 sm:grid-cols-3">
            {PROMISES.map((promise) => (
              <Panel key={promise.title} className="p-4">
                <Icon name={promise.icon} size={18} className="text-brand" />
                <h3 className="mt-2.5 text-sm font-semibold text-ink">{promise.title}</h3>
                <p className="mt-1 text-xs text-pretty text-ink-soft">{promise.body}</p>
              </Panel>
            ))}
          </div>
        </Section>
      </div>

      <div className="mt-12">
        <Section
          label="The platform"
          title="Nineteen modules, one at a time"
          icon="layers"
          meta={`${live.length} of ${MODULES.length} built`}
        >
          <p className="measure text-sm text-pretty text-ink-soft">
            This is a final-year project, built module by module, and the front page says which
            ones are real. A module marked <em>phase 2</em> has a written specification, a reserved
            port and a repository waiting for it — and no screen yet. Opening one tells you exactly
            that instead of a blank page.
          </p>

          <h3 className="rule-label mt-6">Working now</h3>
          <div className="mt-2 grid gap-2.5 sm:grid-cols-2">
            {live.map((module) => (
              <ModuleCard key={module.id} module={module} />
            ))}
          </div>

          <h3 className="rule-label mt-8">Specified, not built</h3>
          <div className="mt-2 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {planned.map((module) => (
              <ModuleCard key={module.id} module={module} />
            ))}
          </div>
        </Section>
      </div>
    </AppShell>
  );
}
