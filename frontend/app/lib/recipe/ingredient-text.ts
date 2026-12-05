/**
 * Some recipe sites print a checkbox character in front of every ingredient ("▢ 2 cups flour") so
 * readers can tick them off on paper, and the scraper keeps it as part of the ingredient text. On
 * screen it looks like a second checkbox next to the real one, so the recipe views drop it.
 *
 * The same glyphs as the shopping list strips (use-shopping-list-item-text.ts). Only whole tokens
 * go: a glyph at the start of the text or after a space, so a label like "2 cups ▢ flour" loses the
 * box but nothing glued to a word changes.
 */
const BOX_TOKENS = /(^|\s)[■-◿☐-☒⬚-⬜✓✔✅]+(?=\s|$)\s*/gu;

export function stripCheckboxGlyphs<T extends string | null | undefined>(text: T): T {
  if (!text) {
    return text;
  }
  return text.replace(BOX_TOKENS, "$1").trim() as T;
}
