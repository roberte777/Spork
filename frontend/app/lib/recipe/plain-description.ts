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
    // **bold**, __bold__, ~~struck~~
    .replace(/(\*\*|__|~~)(?!\s)([^\n]+?)(?<!\s)\1/g, "$2")
    // *italic*, _italic_ (not inside a word, so snake_case and 2*3*4 survive)
    .replace(/(?<!\w)([*_])(?![\s*_])([^\n]+?)(?<![\s*_])\1(?!\w)/g, "$2")
    .replace(/\s+/g, " ")
    .trim();
}
