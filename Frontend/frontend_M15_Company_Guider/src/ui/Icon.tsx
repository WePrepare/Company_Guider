/**
 * The icon set — re-exported from `@ai/core`.
 *
 * The set was written here first, then moved to core in 0.7.0, because core's
 * own components needed it: `Provenance`, `DependencyAlert` and `Shell` used
 * emoji inside the components five modules are supposed to render identically.
 * Two copies of an icon set is how a check mark comes to mean two things.
 *
 * This file stays as a one-line re-export rather than being deleted, for two
 * reasons. Roughly forty call sites across this module import from `../ui/Icon`,
 * and rewriting all of them to `@ai/core` would put a large mechanical diff on
 * top of a large real one. More usefully, it keeps a seam: if M15 ever needs an
 * icon the platform has no business owning — something specific to placement
 * drives — it is added here and merged into the re-export, and nothing else in
 * the module has to know where any given glyph comes from.
 */

export { Icon, ICON_NAMES, IS_APPLE, MOD_KEY } from "@ai/core";
export type { IconName } from "@ai/core";
