/**
 * A recipe description as one quiet line of plain text, for cards and previews.
 *
 * Only markdown markup goes: images, links (kept as their text), heading, quote and list markers
 * at the start of a line, and paired emphasis or code marks. A "~30 min", ">200°C" or "#2 pan"
 * in the middle of a sentence stays as written.
 */
export function plainDescription(markdown?: string | null): string {
  if (!markdown) {
    return "";
  }

  return markdown
    // images, then links to their text
    .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    // quote, heading and list markers at the start of a line
    .replace(/^[ \t]*(?:>[ \t]?)*(?:#{1,6}[ \t]+|[-*+][ \t]+|\d+[.)][ \t]+)?/gm, "")
    // code spans
    .replace(/`([^`\n]+)`/g, "$1")
    // No lookbehind anywhere: older Safari can't parse it. The character before a mark is
    // captured and put back instead.
    // **bold**
    .replace(/\*\*(?!\s)([^\n]*?\S)\*\*/g, "$1")
    // __bold__, ~~struck~~ (not inside a word, so snake__case__name survives)
    .replace(/(^|\W)(__|~~)(?!\s)([^\n]*?\S)\2(?!\w)/g, "$1$3")
    // *italic*, _italic_ (not inside a word, so snake_case and 2*3*4 survive)
    .replace(/(^|\W)([*_])(?![\s*_])([^\n]*?[^\s*_])\2(?!\w)/g, "$1$3")
    .replace(/\s+/g, " ")
    .trim();
}
