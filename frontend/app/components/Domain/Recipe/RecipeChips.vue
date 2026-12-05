<template>
  <div
    v-if="items.length > 0"
    ref="root"
    class="sp-chips"
    :class="{ 'sp-chips--small': small, 'sp-chips--nowrap': nowrap }"
  >
    <h2
      v-if="title"
      class="mt-4"
    >
      {{ title }}
    </h2>
    <v-chip
      v-for="item in shown"
      :key="item.id || item.name"
      class="sp-sticker sp-chips__chip"
      :class="tintClass(item.name)"
      :size="small ? 'small' : 'default'"
      :style="maxWidth ? { maxWidth } : undefined"
      @click.prevent.stop="() => $emit('item-selected', item, urlPrefix)"
    >
      <span class="sp-chips__label">{{ truncateText(item.name) }}</span>
    </v-chip>
    <span
      v-if="hiddenCount > 0"
      class="sp-sticker sp-sticker--foam sp-chips__more"
      role="img"
      :aria-label="$t('recipe.more-tags-count', { count: hiddenCount }, hiddenCount)"
    >+{{ hiddenCount }}</span>

    <!-- On one line, the stickers are measured here first so only the ones that fit are shown -->
    <div
      v-if="nowrap"
      ref="measure"
      class="sp-chips__measure"
      aria-hidden="true"
    >
      <span
        v-for="item in limited"
        :key="item.id || item.name"
        class="sp-sticker sp-chips__ghost"
      >{{ truncateText(item.name) }}</span>
      <span class="sp-sticker sp-chips__ghost">+{{ Math.max(items.length, 9) }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useResizeObserver } from "@vueuse/core";
import type { CategoryOut, TagOut, ToolOut } from "~/lib/api/types/recipe";
import { truncateText as truncatePlainText } from "~/lib/sanitize/text";
import { stickerTint } from "~/lib/recipe/sticker-tint";

export type UrlPrefixParam = "tags" | "categories" | "tools";

interface Props {
  truncate?: boolean;
  items?: CategoryOut[] | TagOut[] | ToolOut[];
  title?: boolean;
  urlPrefix?: UrlPrefixParam;
  limit?: number;
  small?: boolean;
  maxWidth?: string | null;
  /**
   * Keep the stickers on one line: as many as fit are shown (at least one, cut short if it must be),
   * and the rest are counted in a "+N" sticker.
   */
  nowrap?: boolean;
}
const props = withDefaults(defineProps<Props>(), {
  truncate: false,
  items: () => [],
  title: false,
  urlPrefix: "categories",
  limit: 999,
  small: false,
  maxWidth: null,
  nowrap: false,
});

defineEmits(["item-selected"]);

const root = ref<HTMLElement | null>(null);
const measure = ref<HTMLElement | null>(null);

const limited = computed(() => props.items.slice(0, props.limit));
// How many of the limited stickers fit on the line (only used with nowrap)
const fitCount = ref<number | null>(null);

const shown = computed(() => {
  const count = props.nowrap && fitCount.value !== null ? fitCount.value : limited.value.length;
  return limited.value.slice(0, count);
});
const hiddenCount = computed(() => Math.max(0, props.items.length - shown.value.length));

const GAP = 6;

function fit() {
  if (!props.nowrap || !root.value || !measure.value) {
    return;
  }
  const available = root.value.clientWidth - 4;
  const ghosts = Array.from(measure.value.children) as HTMLElement[];
  const plusWidth = ghosts.at(-1)?.offsetWidth ?? 40;
  const widths = ghosts.slice(0, -1).map(el => el.offsetWidth);
  if (!available || !widths.length) {
    return;
  }

  let count = 0;
  let used = 0;
  for (let i = 0; i < widths.length; i++) {
    const next = used + (i ? GAP : 0) + widths[i]!;
    const remaining = props.items.length - (i + 1);
    const needed = next + (remaining > 0 ? GAP + plusWidth : 0);
    if (needed > available) {
      break;
    }
    used = next;
    count = i + 1;
  }
  fitCount.value = Math.max(1, count);
}

if (import.meta.client) {
  useResizeObserver(root, () => fit());
}
watch(() => props.items, () => nextTick(fit));
onMounted(() => nextTick(fit));

/** The same tag always gets the same pastel, so it is recognisable across cards */
function tintClass(name: string) {
  const tint = stickerTint(name);
  return tint === "blush" ? "" : `sp-sticker--${tint}`;
}

function truncateText(text: string, length = 20, clamp = "...") {
  if (!props.truncate) return text;
  return truncatePlainText(text, length, clamp);
}
</script>

<style scoped>
.sp-chips {
  position: relative;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 6px;
  min-width: 0;
  /* Room for the sticker outline and tilt, so neither is clipped by a parent */
  padding: 3px 2px;
}

.sp-chips--nowrap {
  flex-wrap: nowrap;
  overflow: hidden;
}

.sp-chips__chip.v-chip {
  max-width: 100%;
  min-width: 0;
  flex: 0 1 auto;
  cursor: pointer;
}

.sp-chips--small .sp-chips__chip.v-chip,
.sp-chips--small .sp-chips__ghost {
  padding: 0.22em 0.75em;
  min-height: 26px;
}

/* A bigger hit area than the sticker itself, for fingers */
.sp-chips__chip.v-chip::after {
  content: "";
  position: absolute;
  inset: -8px -2px;
}

.sp-chips__chip :deep(.v-chip__content) {
  min-width: 0;
  max-width: 100%;
}

.sp-chips__label {
  display: block;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sp-chips__more {
  flex: none;
  font-variant-numeric: tabular-nums;
}

.sp-chips--small .sp-chips__more {
  padding: 0.22em 0.65em;
}

.sp-chips__measure {
  position: absolute;
  top: 0;
  left: 0;
  display: flex;
  visibility: hidden;
  pointer-events: none;
  white-space: nowrap;
}

.sp-chips__ghost {
  flex: none;
  transform: none;
}
</style>
