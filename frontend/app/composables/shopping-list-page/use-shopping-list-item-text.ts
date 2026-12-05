import { useIngredientTextParser } from "~/composables/recipes";
import type { ShoppingListItemOut } from "~/lib/api/types/household";

/**
 * Checkbox glyphs at the start of a line. Recipe sites often print "▢" in front of each ingredient so
 * readers can tick them off on paper; the scraper keeps them in the ingredient note, and they end up
 * on shopping list items, where they look like a second checkbox next to the real one.
 */
const LEADING_BOXES = /^[\s■-◿☐-☒⬚-⬜✓✔✅]+/u;

export function stripLeadingBoxes(text: string | null | undefined): string {
  return (text ?? "").replace(LEADING_BOXES, "");
}

/**
 * The parts of a shopping list item as the list shows them: the quantity (fraction HTML), unit and
 * main text on one line, and a note beneath when the item has a food as well as a note.
 */
export function useShoppingListItemText(item: MaybeRefOrGetter<ShoppingListItemOut>) {
  const { useParsedIngredientText, parseIngredientText } = useIngredientTextParser();

  const cleaned = computed(() => {
    const value = toValue(item);
    return { ...value, note: stripLeadingBoxes(value.note) };
  });

  const parts = computed(() => {
    const parsed = useParsedIngredientText(cleaned.value, 1, true);
    const name = parsed.name || "";
    return {
      quantity: parsed.quantity || "",
      unit: parsed.unit || "",
      main: name || parsed.note || "",
      note: name ? parsed.note || "" : "",
    };
  });

  /** Plain text for the checkbox's accessible name and other labels */
  const label = computed(() => parseIngredientText(cleaned.value, 1, false));

  return { parts, label };
}
