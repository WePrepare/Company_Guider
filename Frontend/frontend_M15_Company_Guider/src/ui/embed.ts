/**
 * Running inside the platform shell.
 *
 * This module ships a full app frame - a dark rail, a reading column, a
 * command palette - because standalone on :5215 it IS the app. Inside the
 * platform shell it is one section of a larger app that already has a rail,
 * and drawing a second one produces two rails, two footers and a content
 * column squeezed to a third of the window.
 *
 * The other modules avoid this by rendering their chrome only in
 * `standalone.tsx`. This one cannot: its rail carries the CURRENT COMPANY and
 * that company's sections, which is real navigation rather than decoration, so
 * throwing it away inside the shell would lose the sub-nav entirely.
 *
 * So the rail contents are published instead of drawn. When a host is present
 * `AppShell` sends it the same `context` and `sections` it would have
 * rendered, and returns bare children; the host paints them in the one rail
 * the product has. When no host is present nothing changes and this module
 * still runs alone.
 *
 * The context is declared HERE and exported from this module's public surface
 * rather than living in `@ai/core`, deliberately. Core is pinned by git tag in
 * every module, so putting it there would mean a release, a tag and six
 * reinstalls before the shell could compile - and the dependency it encodes
 * only ever points one way: the shell already imports this module.
 */

import { createContext, useContext } from "react";

import type { IconName } from "./Icon";

/** A link in the rail. Mirrors what the standalone rail renders. */
export interface RailSection {
  to: string;
  label: string;
  /** Small count or state shown right-aligned; omitted when there is nothing. */
  badge?: string | number;
  /** Rendered dimmed, with the reason shown as text rather than a `title`. */
  disabledReason?: string;
  /**
   * A name from this module's icon set.
   *
   * A NAME rather than a component, so the payload stays serialisable: the
   * host publishes this across a context boundary and may one day publish it
   * across a window one, and a React element cannot survive that. A host that
   * does not know the name falls back to a chevron.
   *
   * `import type` only — the union is erased at build time, so declaring it
   * here does not pull this module's React tree into `embed.ts`.
   */
  icon?: IconName;
}

/** The heading above the sections - a company name and one line about it. */
export interface RailContext {
  title: string;
  sub?: string;
}

export interface RailPayload {
  context?: RailContext;
  sections?: RailSection[];
}

export interface HostShell {
  /** Called on mount and whenever the route's rail contents change. */
  publish: (rail: RailPayload) => void;
}

/**
 * Null when this module is running on its own, which is the default and the
 * case every existing test and screenshot assumes.
 */
export const HostShellContext = createContext<HostShell | null>(null);

export function useHostShell(): HostShell | null {
  return useContext(HostShellContext);
}
