import type { DoodleName } from "~/lib/doodles";

/** The pastel tints a sticker (sp-sticker--<tint>) or a placeholder panel can take. */
export type StickerTint = "matcha" | "caramel" | "lavender" | "blush";

const STICKER_TINTS: StickerTint[] = ["matcha", "caramel", "lavender", "blush"];

/** Small, stable string hash (FNV-1a), so the same text always lands on the same colour. */
export function stableHash(text: string): number {
  let hash = 0x811C9DC5;
  for (let i = 0; i < text.length; i++) {
    hash ^= text.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193);
  }
  // Final mix, so short names that differ by a letter or two still spread over the colours
  hash ^= hash >>> 16;
  hash = Math.imul(hash, 0x85EBCA6B);
  hash ^= hash >>> 13;
  hash = Math.imul(hash, 0xC2B2AE35);
  hash ^= hash >>> 16;
  return hash >>> 0;
}

/** A sticker tint for a tag, category or tool: the same name always gets the same colour. */
export function stickerTint(key: string | null | undefined): StickerTint {
  return STICKER_TINTS[stableHash((key || "").trim().toLowerCase()) % STICKER_TINTS.length]!;
}

/** Soft background colour token for a tint */
export function tintSoftColor(tint: StickerTint): string {
  switch (tint) {
    case "matcha": return "var(--sp-secondary-soft)";
    case "caramel": return "var(--sp-caramel-soft)";
    case "lavender": return "var(--sp-info-soft)";
    default: return "var(--sp-primary-soft)";
  }
}

const PLACEHOLDER_DOODLES: DoodleName[] = ["plate", "pot", "croissant", "cookie", "cup", "whisk"];

/** A doodle and a tint for a recipe without a photo, picked from its id so it never changes. */
export function placeholderArt(key: string | null | undefined): { doodle: DoodleName; tint: StickerTint } {
  const hash = stableHash(key || "");
  return {
    doodle: PLACEHOLDER_DOODLES[hash % PLACEHOLDER_DOODLES.length]!,
    tint: STICKER_TINTS[Math.floor(hash / PLACEHOLDER_DOODLES.length) % STICKER_TINTS.length]!,
  };
}
