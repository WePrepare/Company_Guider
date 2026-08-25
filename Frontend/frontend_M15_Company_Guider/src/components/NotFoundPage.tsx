/**
 * A real 404, and a real module placeholder.
 *
 * ── What these replace ──────────────────────────────────────────────────────
 * `<Route path="*" element={<Navigate to="/companies" replace />} />`.
 *
 * Every unmatched route — `/m01` through `/m19`, `/dashboard`, `/settings`, a
 * mistyped company id, a stale link a senior sent last year — silently
 * rewrote the address bar and dropped the student into the company search. Two
 * separate harms in one line. A student who mistypes never finds out, because
 * the URL they were looking at is gone; and eighteen modules that exist in the
 * registry, have reserved ports and have written specifications appeared to be
 * the search page.
 *
 * A 404 is not a failure state to hide. On a platform that is 1/19th built it
 * is a normal, frequent, informative screen, and it should say which of the two
 * things happened: *this address is wrong* or *this part is not built yet*.
 */

import { useLocation } from "react-router-dom";

import { MODULES } from "@ai/core";
import { globalSections } from "../nav";
import { AppShell } from "../ui/AppShell";
import { Icon } from "../ui/Icon";
import { moduleIcon } from "../ui/moduleIcons";
import { BtnLink, Callout, Panel } from "../ui/primitives";

/**
 * `/m07` — a module with a spec, a port and no UI.
 *
 * `@ai/core`'s `ModulePlaceholder` says "not built yet" inside core's own
 * `Layout`, which would draw a SECOND set of chrome inside this module's shell.
 * So the placeholder is rebuilt here on `AppShell`, and it says more than "not
 * built": it names the phase, the owner and the plan file, because the audience
 * for this screen is a student wondering whether the product is broken and an
 * examiner checking whether the plan is real.
 */
export function ModuleStubPage({ id }: { id: string }) {
  const module = MODULES.find((entry) => entry.id === id);

  // Unreachable through the generated routes, which only ever pass an id that
  // came out of the registry. Kept because the component is exported, and a
  // placeholder that renders `undefined.name` is a worse failure than a 404.
  if (!module) return <NotFoundPage />;

  /*
    Two different truths, and conflating them is a lie in one direction or the
    other. `live` means the module has a real UI; this app simply is not the
    place it is mounted. Telling a student "not built yet" about a module they
    could be using right now is the same class of error as the registry that
    used to say it.
  */
  const built = module.live;
  // PORTS.txt: frontend is 5200 + module number.
  const port = 5200 + module.num;

  return (
    <AppShell sections={globalSections()}>
      <header>
        <p className="rule-label">
          {module.id} · {built ? "built" : `phase ${module.phase}`}
        </p>
        <h1 className="mt-2 flex items-center gap-3 text-title font-semibold text-ink">
          <Icon name={moduleIcon(module.id)} size={26} className="text-ink-faint" />
          {module.name}
        </h1>
        <p className="measure mt-3 text-read text-pretty text-ink-soft">{module.blurb}</p>
      </header>

      <div className="mt-8">
        {built ? (
          <Callout
            tone="positive"
            icon="checkCircle"
            title="This module is built — it just is not mounted here."
          >
            <p className="mt-1">
              You are running <strong className="font-medium text-ink">M15 on its own</strong>,
              and a module only mounts its own routes. {module.id} runs inside the platform shell
              on <strong className="font-medium text-ink">:5173</strong>, where every built module
              is one origin, or standalone on{" "}
              <strong className="font-medium text-ink">:{port}</strong>.
            </p>
            <p className="provenance mt-2">
              this is the same handoff the practice CTAs make — naming the module rather than
              rendering a dead end
            </p>
          </Callout>
        ) : (
          <Callout tone="note" icon="layers" title="This module is specified, not built.">
            <p className="mt-1">
              It has a written specification, a reserved port and a repository waiting for it.
              What it does not have is a screen. An honest placeholder beats a broken one — you
              now know the product is incomplete rather than failing.
            </p>
          </Callout>
        )}
      </div>

      <Panel className="mt-6 divide-y divide-hairline">
        {(
          [
            ["Module", `${module.id} — ${module.name}`],
            ["Build phase", module.phase],
            ["Owner", module.owner],
            [built ? "Runs on" : "Reserved port", built ? `:${port} · in the shell at ${module.path}` : `:${port}`],
            ["Specification", `plan_in_depth/${module.id}_*.md`],
          ] as const
        ).map(([label, value]) => (
          <div key={label} className="flex flex-wrap gap-x-4 gap-y-0.5 px-4 py-2.5">
            <span className="w-32 shrink-0 text-sm text-ink-soft">{label}</span>
            <span className="provenance min-w-0 flex-1 text-ink">{value}</span>
          </div>
        ))}
      </Panel>

      <div className="mt-8 flex flex-wrap gap-2">
        <BtnLink to="/companies" icon="building">
          Go to what is built
        </BtnLink>
        <BtnLink to="/" variant="secondary" icon="compass">
          See the whole platform
        </BtnLink>
      </div>
    </AppShell>
  );
}

export function NotFoundPage() {
  const { pathname } = useLocation();

  return (
    <AppShell sections={globalSections()}>
      <header>
        <p className="rule-label">404</p>
        <h1 className="mt-2 text-title font-semibold text-ink">
          There is nothing at this address.
        </h1>
        <p className="measure mt-3 text-read text-pretty text-ink-soft">
          Not a server problem, and nothing you did wrong — this URL just does not name a page.
          The address bar has been left exactly as you typed it so you can see the typo, which is
          the whole reason this screen exists instead of a silent redirect.
        </p>
      </header>

      <p className="provenance mt-5 rounded-md border border-line bg-surface-sunken px-3 py-2 break-all">
        {pathname}
      </p>

      <div className="mt-8 flex flex-wrap gap-2">
        <BtnLink to="/companies" icon="search">
          Find a company
        </BtnLink>
        <BtnLink to="/" variant="secondary" icon="compass">
          Home
        </BtnLink>
      </div>
    </AppShell>
  );
}
