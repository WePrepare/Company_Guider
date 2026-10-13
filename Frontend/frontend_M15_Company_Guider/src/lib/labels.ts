/**
 * A stored value as a person reads it.
 *
 * Companies arrive from more than one door: some sectors were typed
 * ("IT services"), some came from an enum ("it_services"), and the list put
 * the two side by side (2026-10-13). A value that is one snake_case token is
 * the enum's spelling; words of two letters are initialisms ("IT", "HR").
 * Anything with a space or a capital is already how someone wrote it, and is
 * left exactly alone.
 */
export function readable(value: string | null | undefined): string {
  if (!value) return "";
  if (!/^[a-z0-9]+(?:_[a-z0-9]+)+$|^[a-z]{2}$/.test(value)) return value;
  const words = value.split("_").map((w) => (w.length <= 2 ? w.toUpperCase() : w));
  const text = words.join(" ");
  return text[0]!.toUpperCase() + text.slice(1);
}
