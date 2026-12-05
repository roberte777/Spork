<template>
  <div
    class="sl-item"
    :class="{
      'sl-item--checked': shownChecked,
      'sl-item--ticking': ticking,
      'sl-item--editing': edit,
    }"
  >
    <div
      v-if="!edit"
      ref="swipeRowRef"
      v-touch="{ move: onSwipeMove, start: onSwipeStart, end: onSwipeEnd }"
      class="sl-item__row"
      :style="{
        transform: swiping ? `translateX(${isRtl ? -swiping : swiping}px)` : undefined,
        transition: swiping === 0 ? undefined : 'none',
        opacity: swiping >= SWIPE_THRESHOLD ? 0.6 : undefined,
      }"
    >
      <label class="sl-item__main">
        <input
          type="checkbox"
          class="sl-item__input"
          :checked="shownChecked"
          :aria-label="label"
          @change="toggleChecked"
        >
        <span
          class="sl-item__box"
          aria-hidden="true"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
          >
            <path
              class="sl-item__tick"
              d="M5.5 12.8 L9.8 16.9 L18.6 7.4"
              pathLength="1"
            />
          </svg>
        </span>
        <span
          ref="textRef"
          class="sl-item__text"
        >
          <span
            ref="lineRef"
            class="sl-item__line"
          >
            <SafeInlineHtml
              v-if="parts.quantity"
              class="sl-item__qty"
              :html="parts.quantity"
            />
            <span
              v-if="parts.unit"
              class="sl-item__unit"
            >{{ parts.unit }}</span>
            <span class="sl-item__name">{{ parts.main }}</span>
          </span>
          <span
            v-if="parts.note"
            class="sl-item__note"
          >{{ parts.note }}</span>
          <span
            v-if="listItem.checked && listItem.updatedAt"
            class="sl-item__done"
          >{{ $t("shopping-list.completed-on", { date: $d(new Date(listItem.updatedAt)) }) }}</span>
          <svg
            v-if="strikes.length"
            class="sl-item__strike"
            :class="{ 'sl-item__strike--draw': ticking }"
            aria-hidden="true"
          >
            <path
              v-for="(d, i) in strikes"
              :key="i"
              :d="d"
              pathLength="1"
              :style="{ '--i': i }"
            />
          </svg>
        </span>
      </label>

      <div class="sl-item__actions">
        <v-menu location="bottom end">
          <template #activator="{ props: menuProps }">
            <v-btn
              class="sl-item__more"
              :icon="$globals.icons.dotsHorizontal"
              variant="text"
              size="small"
              :aria-label="$t('shopping-list.item-options', { item: label })"
              v-bind="menuProps"
            />
          </template>
          <v-list density="compact">
            <v-list-item
              v-if="!listItem.checked"
              :prepend-icon="$globals.icons.edit"
              @click="$emit('edit')"
            >
              <v-list-item-title>{{ $t("general.edit") }}</v-list-item-title>
            </v-list-item>
            <v-list-item
              v-if="!listItem.checked && recipeList.length"
              :prepend-icon="$globals.icons.silverwareForkKnife"
              @click="displayRecipeRefs = !displayRecipeRefs"
            >
              <v-list-item-title>
                {{ displayRecipeRefs ? $t("shopping-list.hide-recipes") : $t("shopping-list.show-recipes") }}
                ({{ recipeList.length }})
              </v-list-item-title>
            </v-list-item>
            <v-list-item
              :prepend-icon="$globals.icons.delete"
              class="text-error"
              @click="$emit('delete')"
            >
              <v-list-item-title>{{ $t("general.delete") }}</v-list-item-title>
            </v-list-item>
          </v-list>
        </v-menu>
        <span
          v-if="draggable && !listItem.checked"
          class="sl-item__handle handle"
          :title="$t('shopping-list.drag-to-reorder', { item: label })"
          aria-hidden="true"
        >
          <v-icon
            :icon="$globals.icons.arrowUpDown"
            size="20"
          />
        </span>
      </div>
    </div>

    <v-expand-transition>
      <div
        v-if="!edit && !listItem.checked && recipeList.length && displayRecipeRefs"
        class="sl-item__recipes"
      >
        <RecipeList
          :recipes="recipeList"
          :list-item="listItem"
          :disabled="isOffline"
          :tile="true"
        />
      </div>
    </v-expand-transition>

    <div
      v-if="edit"
      class="sl-item__editor"
    >
      <ShoppingListItemEditor
        v-model="localListItem"
        :labels="labels"
        :units="units"
        :foods="foods"
        @save="save"
        @cancel="$emit('view')"
        @delete="$emit('delete')"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useOnline, useResizeObserver } from "@vueuse/core";
import ShoppingListItemEditor from "./ShoppingListItemEditor.vue";
import RecipeList from "~/components/Domain/Recipe/RecipeList.vue";
import { stripLeadingBoxes, useShoppingListItemText } from "~/composables/shopping-list-page/use-shopping-list-item-text";
import type { ShoppingListItemOut } from "~/lib/api/types/household";
import type { MultiPurposeLabelOut } from "~/lib/api/types/labels";
import type { IngredientUnitOut, IngredientFoodOut, RecipeSummary } from "~/lib/api/types/recipe";

const model = defineModel<ShoppingListItemOut>({ type: Object as () => ShoppingListItemOut, required: true });

const props = defineProps({
  labels: {
    type: Array as () => MultiPurposeLabelOut[],
    required: true,
  },
  units: {
    type: Array as () => IngredientUnitOut[],
    required: true,
  },
  foods: {
    type: Array as () => IngredientFoodOut[],
    required: true,
  },
  recipes: {
    type: Map as unknown as () => Map<string, RecipeSummary>,
    default: undefined,
  },
  edit: {
    type: Boolean,
    default: false,
  },
  /** Show the drag handle (off while the list is being searched, when it can't be reordered) */
  draggable: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits<{
  (e: "checked" | "save", item: ShoppingListItemOut): void;
  (e: "delete" | "edit" | "view"): void;
}>();

const SWIPE_THRESHOLD = 50;

const { isRtl } = useRtl();
const swipeRowRef = ref<HTMLElement | null>(null);
const textRef = ref<HTMLElement | null>(null);
const lineRef = ref<HTMLElement | null>(null);

onMounted(() => {
  const el = swipeRowRef.value;
  if (!el) return;
  el.addEventListener(
    "touchmove",
    (e: TouchEvent) => {
      if (swipeInfo.value.gesture === "swipe") {
        e.preventDefault();
      }
    },
    { passive: false },
  );
});

const displayRecipeRefs = ref(false);
const online = useOnline();
const isOffline = computed(() => online.value === false);

// copy prop value so a refresh doesn't interrupt the user; the editor starts without the scraped
// checkbox glyph, so saving the item drops it for good
const localListItem = ref({ ...model.value, note: stripLeadingBoxes(model.value.note) });

// ...but start each edit from the item as it is now, not as it was when the row first appeared
watch(() => props.edit, (editing) => {
  if (editing) {
    localListItem.value = { ...model.value, note: stripLeadingBoxes(model.value.note) };
  }
});

const listItem = computed<ShoppingListItemOut>({
  get: () => model.value,
  set: (val: ShoppingListItemOut) => {
    localListItem.value = val;
    model.value = val;
  },
});

const { parts, label } = useShoppingListItemText(() => model.value);

// ---------------------------------------------------------------------------------------------
// Ticking off: the box fills and the strike-through draws across the text, and only then does the
// item move down to the "in the bag" group. Tapping again before it moves takes it back.

const TICK_DELAY = 620;
const TICK_DELAY_REDUCED = 220;
const ticking = ref(false);
let tickTimer: ReturnType<typeof setTimeout> | null = null;

const shownChecked = computed(() => listItem.value.checked || ticking.value);

function commitChecked(checked: boolean) {
  const updated = { ...model.value, checked } as ShoppingListItemOut;
  model.value = updated;
  emit("checked", updated);
}

function toggleChecked() {
  if (ticking.value) {
    if (tickTimer) clearTimeout(tickTimer);
    tickTimer = null;
    ticking.value = false;
    return;
  }

  if (model.value.checked) {
    commitChecked(false);
    return;
  }

  ticking.value = true;
  nextTick(measureStrikes);
  const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  tickTimer = setTimeout(() => {
    tickTimer = null;
    ticking.value = false;
    commitChecked(true);
  }, reduce ? TICK_DELAY_REDUCED : TICK_DELAY);
}

onBeforeUnmount(() => {
  // don't lose a tick that was still animating when the row went away
  if (tickTimer) {
    clearTimeout(tickTimer);
    tickTimer = null;
    commitChecked(true);
  }
});

// ---------------------------------------------------------------------------------------------
// The hand-drawn strike-through: one slightly wobbly line per line of wrapped text

const strikes = ref<string[]>([]);

function wobblyLine(x1: number, x2: number, y: number, seed: number) {
  const width = x2 - x1;
  const steps = Math.max(2, Math.round(width / 26));
  const step = width / steps;
  let d = `M${x1.toFixed(1)} ${(y + 0.6).toFixed(1)}`;
  for (let i = 0; i < steps; i++) {
    const amp = (((i + seed) % 3) - 1) * 1.1 + (i % 2 ? 0.8 : -0.8);
    const cx = x1 + step * (i + 0.5);
    const ex = x1 + step * (i + 1);
    const ey = y + (i === steps - 1 ? -1.2 : (i % 2 ? 0.4 : -0.4));
    d += ` Q${cx.toFixed(1)} ${(y + amp).toFixed(1)} ${ex.toFixed(1)} ${ey.toFixed(1)}`;
  }
  return d;
}

function measureStrikes() {
  const text = textRef.value;
  const line = lineRef.value;
  if (!text || !line || !shownChecked.value) {
    strikes.value = [];
    return;
  }
  const box = text.getBoundingClientRect();
  const rects = Array.from(line.getClientRects()).filter(r => r.width > 2);
  strikes.value = rects.map((r, i) => wobblyLine(
    r.left - box.left - 3,
    r.right - box.left + 3,
    r.top - box.top + r.height * 0.56,
    i,
  ));
}

watch(shownChecked, (checked) => {
  if (checked) nextTick(measureStrikes);
  else strikes.value = [];
});

onMounted(() => {
  if (shownChecked.value) measureStrikes();
});

useResizeObserver(textRef, () => {
  if (shownChecked.value) measureStrikes();
});

function save() {
  emit("save", localListItem.value);
}

// ---------------------------------------------------------------------------------------------
// Swipe right to tick an item off

type SwipeGesture = null | "scroll" | "swipe";

const swipeInfo = ref({
  touchstartX: 0,
  touchstartY: 0,
  touchendX: 0,
  touchendY: 0,
  gesture: null as SwipeGesture,
});

function getSwipePoint(e: any) {
  const touch = e?.touches?.[0] ?? e?.changedTouches?.[0] ?? e;
  return { x: touch?.clientX ?? 0, y: touch?.clientY ?? 0 };
}

function resetSwipe() {
  swipeInfo.value = { touchstartX: 0, touchstartY: 0, touchendX: 0, touchendY: 0, gesture: null };
}

function onSwipeStart(payload: any) {
  const { x, y } = getSwipePoint(payload.originalEvent);
  swipeInfo.value = { touchstartX: x, touchstartY: y, touchendX: x, touchendY: y, gesture: null };
}

function onSwipeMove(payload: any) {
  const { x, y } = getSwipePoint(payload.originalEvent);
  swipeInfo.value.touchendX = x;
  swipeInfo.value.touchendY = y;

  if (!swipeInfo.value.gesture) {
    const deltaX = Math.abs(x - swipeInfo.value.touchstartX);
    const deltaY = Math.abs(y - swipeInfo.value.touchstartY);
    if (deltaY > 8 && deltaY > deltaX) {
      swipeInfo.value.gesture = "scroll";
    }
    else if (deltaX > 8 && deltaX > deltaY) {
      swipeInfo.value.gesture = "swipe";
    }
    else if (deltaX > 8 || deltaY > 8) {
      // Diagonal / ambiguous — default to scroll
      swipeInfo.value.gesture = "scroll";
    }
  }
}

function onSwipeEnd() {
  if (swipeInfo.value.gesture === "swipe" && swiping.value >= SWIPE_THRESHOLD) {
    toggleChecked();
  }
  resetSwipe();
}

const swiping = computed(() => {
  if (swipeInfo.value.gesture !== "swipe") {
    return 0;
  }
  const deltaX = isRtl.value
    ? swipeInfo.value.touchstartX - swipeInfo.value.touchendX
    : swipeInfo.value.touchendX - swipeInfo.value.touchstartX;
  return Math.max(0, Math.min(deltaX, 100));
});

const recipeList = computed<RecipeSummary[]>(() => {
  const ret: RecipeSummary[] = [];
  if (!listItem.value.recipeReferences) return ret;
  listItem.value.recipeReferences.forEach((ref) => {
    const recipe = props.recipes?.get(ref.recipeId);
    if (recipe) ret.push(recipe);
  });
  return ret;
});
</script>

<style scoped>
.sl-item {
  border-radius: var(--sp-radius-md);
}

.sl-item__row {
  display: flex;
  align-items: flex-start;
  gap: 2px;
  min-height: 52px;
  border-radius: var(--sp-radius-md);
  transition:
    transform var(--sp-dur) var(--sp-ease-out),
    background-color var(--sp-dur-fast) var(--sp-ease-out),
    opacity var(--sp-dur) var(--sp-ease-out);
  touch-action: pan-y;
}

@media (hover: hover) {
  .sl-item__row:hover {
    background: color-mix(in srgb, var(--sp-foam) 70%, transparent);
  }
}

.sl-item__main {
  position: relative;
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 10px 4px 10px 8px;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

/* the real checkbox covers the drawn one, so it gets the clicks and the focus */
.sl-item__input {
  position: absolute;
  top: 6px;
  left: 4px;
  width: 36px;
  height: 36px;
  margin: 0;
  opacity: 0;
  cursor: pointer;
}

.sl-item__box {
  flex: none;
  display: grid;
  place-items: center;
  width: 28px;
  height: 28px;
  margin-top: -1px;
  border-radius: 9px;
  border: 2px solid var(--sp-line-strong);
  background: var(--sp-surface);
  color: rgb(var(--v-theme-on-primary));
  transition:
    background-color var(--sp-dur-fast) var(--sp-ease-out),
    border-color var(--sp-dur-fast) var(--sp-ease-out),
    transform var(--sp-dur) var(--sp-ease-pop);
}

.sl-item__box svg {
  width: 20px;
  height: 20px;
  overflow: visible;
}

.sl-item__tick {
  stroke: currentColor;
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-dasharray: 1;
  stroke-dashoffset: 1;
}

.sl-item__main:active .sl-item__box {
  transform: scale(0.88);
}

.sl-item__input:focus-visible + .sl-item__box {
  box-shadow: var(--sp-focus-ring);
}

.sl-item--checked .sl-item__box {
  background: var(--sp-primary);
  border-color: var(--sp-primary);
  transform: rotate(-4deg);
}

.sl-item--checked .sl-item__tick {
  stroke-dashoffset: 0;
}

/* the moment of ticking: the box pops and the tick draws itself in */
.sl-item--ticking .sl-item__box {
  animation: sl-box-pop var(--sp-dur-slow) var(--sp-ease-pop);
}

.sl-item--ticking .sl-item__tick {
  animation: sp-draw 300ms var(--sp-ease-out) 60ms both;
}

/* block, not flex: the main line must stay inline so the strike-through can follow its wrapped lines */
.sl-item__text {
  position: relative;
  flex: 1 1 auto;
  min-width: 0;
  display: block;
  padding-top: 1px;
  font-size: 1.0625rem;
  line-height: 1.45;
  color: var(--sp-ink);
  overflow-wrap: anywhere;
}

.sl-item__line {
  font-weight: 600;
}

.sl-item__qty {
  font-weight: 800;
  margin-inline-end: 0.3em;
}

.sl-item__unit {
  font-weight: 700;
  margin-inline-end: 0.3em;
}

.sl-item__note {
  display: block;
  margin-top: 1px;
  font-size: 0.9375rem;
  line-height: 1.4;
  color: var(--sp-ink-muted);
}

.sl-item__done {
  display: block;
  font-size: 0.8125rem;
  color: var(--sp-ink-muted);
}

.sl-item--checked .sl-item__line,
.sl-item--checked .sl-item__note {
  color: var(--sp-ink-muted);
  transition: color var(--sp-dur) var(--sp-ease-out) 120ms;
}

.sl-item__strike {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  overflow: visible;
  pointer-events: none;
  fill: none;
  stroke: var(--sp-primary);
  stroke-width: 2.2;
  stroke-linecap: round;
  opacity: 0.85;
}

.sl-item__strike--draw path {
  stroke-dasharray: 1;
  animation: sp-draw 360ms var(--sp-ease-out) both;
  animation-delay: calc(120ms + var(--i) * 140ms);
}

.sl-item__actions {
  flex: none;
  display: flex;
  align-items: center;
  min-height: 52px;
  padding-inline-end: 2px;
}

.sl-item__more.v-btn {
  width: 40px;
  height: 40px;
  color: var(--sp-ink-muted);
}

.sl-item__handle {
  display: grid;
  place-items: center;
  width: 28px;
  height: 40px;
  color: var(--sp-ink-faint);
  cursor: grab;
  touch-action: none;
}

@media (hover: hover) {
  .sl-item__handle:hover {
    color: var(--sp-ink-muted);
  }
}

.sl-item__recipes {
  padding: 0 8px 8px 48px;
}

.sl-item__editor {
  padding: 6px 0 10px;
}

@keyframes sl-box-pop {
  0% {
    transform: scale(1);
  }
  40% {
    transform: scale(1.22) rotate(-8deg);
  }
  100% {
    transform: rotate(-4deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .sl-item--ticking .sl-item__box {
    animation: none;
  }
}
</style>
