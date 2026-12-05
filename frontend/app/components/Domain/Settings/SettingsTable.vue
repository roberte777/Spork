<template>
  <div
    ref="root"
    class="sp-table"
    :class="{ 'sp-table--cards': compact }"
  >
    <!-- Wide: a table with a sticky header, hairline rows and visible sort arrows -->
    <v-data-table
      v-if="!compact"
      v-model="selected"
      v-model:sort-by="sortModel"
      v-model:page="page"
      class="sp-table__table"
      :class="{ 'sp-table__table--clickable': rowClickable }"
      :headers="tableHeaders"
      :items="items"
      :item-value="itemValue"
      return-object
      :show-select="showSelect"
      :search="search"
      :items-per-page="itemsPerPage"
      :hide-default-footer="hideFooter || itemsPerPage === -1 || items.length <= itemsPerPage"
      :loading="loading"
      :fixed-header="isLong"
      :height="isLong ? tableHeight : undefined"
      :hover="rowClickable"
      :must-sort="false"
      @click:row="onRowClick"
    >
      <template
        v-for="header in normalizedHeaders"
        :key="header.key"
        #[`item.${header.key}`]="{ item }"
      >
        <slot
          :name="`item.${header.key}`"
          :item="item"
        >
          {{ displayValue(item, header.key) }}
        </slot>
      </template>
      <template
        v-for="name in headerSlotNames"
        :key="name"
        #[name]="slotProps"
      >
        <slot
          :name="name"
          v-bind="slotProps"
        />
      </template>
      <template
        v-if="$slots.actions"
        #[`item.${ACTIONS_KEY}`]="{ item }"
      >
        <div
          class="sp-table__row-actions"
          @click.stop
        >
          <slot
            name="actions"
            :item="item"
          />
        </div>
      </template>
      <template #no-data>
        <slot
          v-if="!search"
          name="empty"
        >
          <BaseEmptyState
            compact
            :doodle="emptyDoodle"
            :title="emptyTitle"
            :message="emptyMessage"
          />
        </slot>
        <BaseEmptyState
          v-else
          compact
          doodle="search"
          :message="$t('search.no-results')"
        />
      </template>
    </v-data-table>

    <!-- Narrow: every row becomes a small stacked card -->
    <div
      v-else
      class="sp-cards"
    >
      <div
        v-if="items.length > 0 && (showSelect || sortableHeaders.length > 0)"
        class="sp-cards__bar"
      >
        <v-checkbox-btn
          v-if="showSelect"
          class="sp-cards__select-all"
          :model-value="allShownSelected"
          :indeterminate="someShownSelected && !allShownSelected"
          :aria-label="$t('data-pages.select-all-shown')"
          @update:model-value="toggleAllShown"
        />
        <span
          v-if="showSelect"
          class="sp-cards__count"
        >{{ $t('data-pages.select-all') }}</span>
        <v-spacer />
        <template v-if="sortableHeaders.length > 0">
          <v-select
            v-model="cardSortKey"
            class="sp-cards__sort"
            :items="sortableHeaders"
            item-title="title"
            item-value="key"
            :label="$t('general.sort')"
            density="compact"
            variant="solo-filled"
            flat
            hide-details
            rounded
          />
          <v-btn
            variant="tonal"
            class="sp-cards__dir"
            :icon="cardSortDesc ? $globals.icons.sortDescending : $globals.icons.sortAscending"
            :aria-label="cardSortDesc ? $t('general.sort-descending') : $t('general.sort-ascending')"
            :disabled="!cardSortKey"
            @click="cardSortDesc = !cardSortDesc"
          />
        </template>
      </div>

      <ul
        v-if="shown.length > 0"
        class="sp-cards__list"
      >
        <li
          v-for="(item, i) in shown"
          :key="rowKey(item, i)"
          class="sp-card sp-stagger-item"
          :class="{ 'sp-card--selected': isSelected(item), 'sp-card--clickable': rowClickable }"
          :style="{ '--i': i }"
        >
          <div class="sp-card__top">
            <v-checkbox-btn
              v-if="showSelect"
              class="sp-card__check"
              :model-value="isSelected(item)"
              :aria-label="$t('data-pages.select-item', { name: plainValue(item, titleKey) })"
              @update:model-value="toggleSelect(item)"
            />
            <div class="sp-card__heading">
              <div class="sp-card__title-row">
                <component
                  :is="rowClickable ? 'button' : 'div'"
                  :type="rowClickable ? 'button' : undefined"
                  class="sp-card__title"
                  @click="rowClickable ? onRowClick(undefined, { item }) : undefined"
                >
                  <slot
                    :name="`item.${titleKey}`"
                    :item="item"
                  >
                    {{ displayValue(item, titleKey) }}
                  </slot>
                </component>
                <span
                  v-if="$slots['card-badge']"
                  class="sp-card__badge"
                >
                  <slot
                    name="card-badge"
                    :item="item"
                  />
                </span>
              </div>
              <div
                v-if="subtitleKey"
                class="sp-card__subtitle"
              >
                <slot
                  :name="`item.${subtitleKey}`"
                  :item="item"
                >
                  {{ displayValue(item, subtitleKey) }}
                </slot>
              </div>
            </div>
            <div
              v-if="$slots.actions"
              class="sp-card__actions"
            >
              <slot
                name="actions"
                :item="item"
              />
            </div>
          </div>

          <dl
            v-if="faceFields(item).length > 0"
            class="sp-card__fields"
          >
            <div
              v-for="header in faceFields(item)"
              :key="header.key"
              class="sp-card__field"
            >
              <dt>{{ header.title }}</dt>
              <dd>
                <slot
                  :name="`item.${header.key}`"
                  :item="item"
                >
                  {{ displayValue(item, header.key) }}
                </slot>
              </dd>
            </div>
          </dl>

          <template v-if="detailFields(item).length > 0">
            <v-expand-transition>
              <dl
                v-if="isExpanded(item, i)"
                class="sp-card__fields sp-card__fields--more"
              >
                <div
                  v-for="header in detailFields(item)"
                  :key="header.key"
                  class="sp-card__field"
                >
                  <dt>{{ header.title }}</dt>
                  <dd>
                    <slot
                      :name="`item.${header.key}`"
                      :item="item"
                    >
                      {{ displayValue(item, header.key) }}
                    </slot>
                  </dd>
                </div>
              </dl>
            </v-expand-transition>
            <button
              type="button"
              class="sp-card__more"
              :aria-expanded="isExpanded(item, i)"
              @click="toggleExpanded(item, i)"
            >
              {{ isExpanded(item, i) ? $t('data-pages.fewer-details') : $t('data-pages.more-details') }}
              <v-icon
                size="18"
                :icon="$globals.icons.chevronDown"
                class="sp-card__more-icon"
                :class="{ 'sp-card__more-icon--open': isExpanded(item, i) }"
              />
            </button>
          </template>
        </li>
      </ul>

      <template v-else-if="loading">
        <AppLoader small />
      </template>
      <template v-else-if="items.length === 0">
        <slot name="empty">
          <BaseEmptyState
            compact
            :doodle="emptyDoodle"
            :title="emptyTitle"
            :message="emptyMessage"
          />
        </slot>
      </template>
      <BaseEmptyState
        v-else
        compact
        doodle="search"
        :message="$t('search.no-results')"
      />

      <div
        v-if="shown.length < sorted.length"
        class="sp-cards__more"
      >
        <span class="sp-cards__shown">{{ $t('data-pages.showing-count', { shown: shown.length, total: sorted.length }) }}</span>
        <v-btn
          variant="tonal"
          @click="visible += pageSize"
        >
          {{ $t('data-pages.show-more') }}
        </v-btn>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useElementSize } from "@vueuse/core";
import { useDisplay } from "vuetify";
import type { DoodleName } from "~/lib/doodles";

/**
 * A responsive table for the back-office screens. Wide containers get a v-data-table; narrow ones
 * (phones, or a squeezed column) get one small card per row: the title field, a few fields on the
 * card face, the rest behind "More details", and the row's actions in its top corner. Search,
 * sorting, selection and paging work in both forms.
 *
 * Headers take Vuetify's shape ({ title, key, sortable, align, sort }); `value` works in place of
 * `key`. Cells are customised with `item.<key>` slots, row actions with the `actions` slot.
 */
export interface SettingsTableHeader {
  title: string;
  key?: string;
  value?: string;
  sortable?: boolean;
  align?: "start" | "center" | "end";
  sort?: (a: any, b: any) => number;
  width?: string | number;
}

type SortItem = { key: string; order: "asc" | "desc" };

const ACTIONS_KEY = "sp-row-actions";

const props = withDefaults(defineProps<{
  headers: SettingsTableHeader[];
  items: any[];
  itemValue?: string;
  search?: string;
  showSelect?: boolean;
  /** Rows per page; -1 shows every row */
  itemsPerPage?: number;
  hideFooter?: boolean;
  loading?: boolean;
  /** Rows (and the card titles) emit click:row */
  rowClickable?: boolean;
  /** Field used as the card title; defaults to the first header */
  titleKey?: string;
  /** Optional field shown under the card title */
  subtitleKey?: string;
  /** Fields shown on the card face; defaults to the next three headers. The rest go behind "More details". */
  cardKeys?: string[];
  /** Fields left off the cards (shown another way, e.g. through the card-badge slot) */
  cardHiddenKeys?: string[];
  /** Container width below which rows become cards */
  breakpoint?: number;
  /** "auto" picks by width; "table" or "cards" forces one form */
  layout?: "auto" | "table" | "cards";
  tableHeight?: string;
  emptyDoodle?: DoodleName;
  emptyTitle?: string;
  emptyMessage?: string;
}>(), {
  itemValue: "id",
  search: "",
  showSelect: false,
  itemsPerPage: 15,
  hideFooter: false,
  loading: false,
  rowClickable: false,
  titleKey: "",
  subtitleKey: "",
  cardKeys: undefined,
  cardHiddenKeys: () => [],
  breakpoint: 720,
  layout: "auto",
  tableHeight: "min(70vh, 760px)",
  emptyDoodle: "list",
  emptyTitle: "",
  emptyMessage: "",
});

const emit = defineEmits<{
  (e: "click:row", item: any): void;
}>();

const selected = defineModel<any[]>({ default: () => [] });
const sortModel = defineModel<SortItem[]>("sortBy", { default: () => [] });

const slots = useSlots();

// ------------------------------------------------------------------
// Layout: decided by the space the table actually has, not the viewport
const root = ref<HTMLElement | null>(null);
const { width } = useElementSize(root);
const display = useDisplay();
const compact = computed(() => {
  if (props.layout !== "auto") {
    return props.layout === "cards";
  }
  const w = width.value || display.width.value;
  return w > 0 && w < props.breakpoint;
});

// ------------------------------------------------------------------
// Headers
const normalizedHeaders = computed(() =>
  props.headers.map(h => ({ ...h, key: (h.key ?? h.value ?? "") as string })),
);

const tableHeaders = computed(() => {
  const list: Record<string, unknown>[] = normalizedHeaders.value.map(h => ({
    title: h.title,
    key: h.key,
    value: h.key,
    sortable: h.sortable !== false,
    align: h.align,
    sort: h.sort,
    width: h.width,
    // The title column reads as the row's name: never squeezed into a tall, wrapped cell
    ...(h.key === titleKey.value ? { minWidth: "160px", cellProps: { class: "sp-table__title-cell" } } : {}),
  }));
  if (slots.actions) {
    list.push({ title: "", key: ACTIONS_KEY, value: ACTIONS_KEY, sortable: false, align: "end", width: 64 });
  }
  return list;
});

const headerSlotNames = computed(() => Object.keys(slots).filter(name => name.startsWith("header.")));

const titleKey = computed(() => props.titleKey || normalizedHeaders.value[0]?.key || "");

const bodyHeaders = computed(() =>
  normalizedHeaders.value.filter(h =>
    h.key !== titleKey.value
    && h.key !== props.subtitleKey
    && h.title
    && !props.cardHiddenKeys.includes(h.key),
  ),
);

function hasValue(item: any, key: string) {
  const v = rawValue(item, key);
  if (v == null || v === "") return false;
  if (Array.isArray(v)) return v.length > 0;
  return true;
}

// Card face: the chosen fields (or the first three that have a value); empty fields are left out
function faceFields(item: any) {
  const filled = bodyHeaders.value.filter(h => hasValue(item, h.key));
  if (props.cardKeys) {
    return filled.filter(h => props.cardKeys!.includes(h.key));
  }
  return filled.slice(0, 3);
}

function detailFields(item: any) {
  const face = faceFields(item);
  return bodyHeaders.value.filter(h => hasValue(item, h.key) && !face.includes(h));
}

const sortableHeaders = computed(() => normalizedHeaders.value.filter(h => h.sortable !== false && h.title));

// ------------------------------------------------------------------
// Values
function rawValue(item: any, key: string): unknown {
  if (!item || !key) return undefined;
  return key.split(".").reduce<any>((acc, part) => (acc == null ? acc : acc[part]), item);
}

function plainValue(item: any, key: string): string {
  const v = rawValue(item, key);
  if (v == null) return "";
  if (typeof v === "object") {
    const named = v as { name?: string; title?: string };
    return named.name ?? named.title ?? "";
  }
  return String(v);
}

function displayValue(item: any, key: string): string {
  return plainValue(item, key);
}

function rowKey(item: any, i: number) {
  return (rawValue(item, props.itemValue) as string | number | undefined) ?? i;
}

// ------------------------------------------------------------------
// Card mode: search, sort and paging
const page = ref(1);
const pageSize = computed(() => (props.itemsPerPage > 0 ? props.itemsPerPage : Number.POSITIVE_INFINITY));
const visible = ref(pageSize.value);

watch(() => props.search, () => {
  visible.value = pageSize.value;
  page.value = 1;
});

const filtered = computed(() => {
  const q = (props.search || "").trim().toLowerCase();
  if (!q) return props.items;
  return props.items.filter(item =>
    normalizedHeaders.value.some(h => plainValue(item, h.key).toLowerCase().includes(q)),
  );
});

const cardSortKey = computed<string | null>({
  get: () => sortModel.value[0]?.key ?? null,
  set: (key) => {
    sortModel.value = key ? [{ key, order: sortModel.value[0]?.order ?? "asc" }] : [];
  },
});

const cardSortDesc = computed<boolean>({
  get: () => sortModel.value[0]?.order === "desc",
  set: (desc) => {
    const key = sortModel.value[0]?.key;
    if (key) {
      sortModel.value = [{ key, order: desc ? "desc" : "asc" }];
    }
  },
});

const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });

function compareValues(a: unknown, b: unknown): number {
  if (typeof a === "number" && typeof b === "number") return a - b;
  if (typeof a === "boolean" && typeof b === "boolean") return Number(a) - Number(b);
  const sa = a == null ? "" : typeof a === "object" ? ((a as { name?: string }).name ?? "") : String(a);
  const sb = b == null ? "" : typeof b === "object" ? ((b as { name?: string }).name ?? "") : String(b);
  return collator.compare(sa, sb);
}

const sorted = computed(() => {
  const s = sortModel.value[0];
  if (!s) return filtered.value;
  const header = normalizedHeaders.value.find(h => h.key === s.key);
  const dir = s.order === "desc" ? -1 : 1;
  return [...filtered.value].sort((a, b) => {
    const va = rawValue(a, s.key);
    const vb = rawValue(b, s.key);
    return dir * (header?.sort ? header.sort(va, vb) : compareValues(va, vb));
  });
});

const shown = computed(() => sorted.value.slice(0, visible.value));

// ------------------------------------------------------------------
// Selection (by item value, so it survives a refreshed list)
function idOf(item: any) {
  return rawValue(item, props.itemValue);
}

function isSelected(item: any) {
  const id = idOf(item);
  return selected.value.some(s => idOf(s) === id);
}

function toggleSelect(item: any) {
  const id = idOf(item);
  selected.value = isSelected(item)
    ? selected.value.filter(s => idOf(s) !== id)
    : [...selected.value, item];
}

const allShownSelected = computed(() => shown.value.length > 0 && shown.value.every(isSelected));
const someShownSelected = computed(() => shown.value.some(isSelected));

function toggleAllShown(value: boolean | null) {
  const ids = new Set(shown.value.map(idOf));
  const rest = selected.value.filter(s => !ids.has(idOf(s)));
  selected.value = value ? [...rest, ...shown.value] : rest;
}

// ------------------------------------------------------------------
// Expanded cards
const expanded = ref(new Set<unknown>());

function isExpanded(item: any, i: number) {
  return expanded.value.has(rowKey(item, i));
}

function toggleExpanded(item: any, i: number) {
  const key = rowKey(item, i);
  const next = new Set(expanded.value);
  if (next.has(key)) {
    next.delete(key);
  }
  else {
    next.add(key);
  }
  expanded.value = next;
}

// ------------------------------------------------------------------
// Rows
const isLong = computed(() => {
  const perPage = props.itemsPerPage > 0 ? props.itemsPerPage : props.items.length;
  return Math.min(perPage, props.items.length) > 12;
});

function onRowClick(event: Event | undefined, data: { item: any }) {
  if (!props.rowClickable) return;
  // Clicks on a control inside the row (a link, a checkbox, a menu) belong to that control
  const target = event?.target as HTMLElement | null;
  if (target?.closest("a, button, input, label, .v-selection-control")) {
    return;
  }
  emit("click:row", data.item);
}
</script>

<style scoped>
/* ---- Table ---- */
.sp-table__table {
  background: transparent;
  border: 0;
  border-radius: 0;
}

.sp-table__table :deep(.v-table__wrapper > table > thead > tr > th) {
  height: 48px;
  white-space: nowrap;
  background: var(--sp-surface);
  border-bottom: 1px solid var(--sp-line-strong);
}

.sp-table__table :deep(.v-table__wrapper > table > tbody > tr > td) {
  height: 58px;
  padding: 6px 12px;
}

.sp-table__table :deep(.v-table__wrapper > table > thead > tr > th) {
  padding-inline: 12px;
}

.sp-table__table :deep(.v-table__wrapper > table > tbody > tr:last-child > td) {
  border-bottom: 0;
}

/* Sort arrows stay visible (faint until the column is sorted) so it's clear the column can sort */
.sp-table__table :deep(.v-data-table-header__sort-icon) {
  opacity: 0.35;
}

.sp-table__table :deep(.v-data-table__th--sorted .v-data-table-header__sort-icon) {
  opacity: 1;
  color: var(--sp-primary);
}

.sp-table__table :deep(.v-data-table__th--sortable:hover .v-data-table-header__sort-icon) {
  opacity: 0.8;
}

.sp-table__table--clickable :deep(tbody > tr) {
  cursor: pointer;
}

/* Hover tints the row behind its content (the shared hover overlay sits on top of the text) */
.sp-table__table :deep(tbody > tr > td::after) {
  display: none;
}

.sp-table__table--clickable :deep(tbody > tr:hover > td) {
  background: color-mix(in srgb, var(--sp-foam) 70%, transparent);
}

.sp-table__table :deep(.v-data-table__td--select-row),
.sp-table__table :deep(.v-data-table__th--select-row) {
  width: 56px;
  padding-inline-start: 12px !important;
}

.sp-table__table :deep(.sp-table__title-cell) {
  font-weight: 700;
}

/* Links inside cells (counts that open a filtered search, versions, …) */
.sp-table :deep(td a:not(.v-btn)),
.sp-table :deep(dd a:not(.v-btn)) {
  color: var(--sp-primary-ink);
  font-weight: 800;
  text-decoration: underline;
  text-decoration-thickness: 1.5px;
  text-underline-offset: 0.2em;
  text-decoration-color: color-mix(in srgb, currentColor 40%, transparent);
}

.sp-table__row-actions {
  display: flex;
  justify-content: flex-end;
  gap: 2px;
}

.sp-table__table :deep(.v-data-table-footer) {
  border-top: 1px solid var(--sp-line);
  padding-inline: 12px;
}

/* ---- Cards ---- */
.sp-cards__bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 4px 12px;
}

.sp-cards__count {
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--sp-ink-muted);
  white-space: nowrap;
}

.sp-cards__sort {
  flex: 0 1 170px;
  min-width: 120px;
}

.sp-cards__dir {
  flex: none;
}

.sp-cards__list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.sp-card {
  position: relative;
  padding: 12px 12px 12px 14px;
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-md);
  background: var(--sp-surface);
  box-shadow: var(--sp-shadow-xs);
  transition:
    border-color var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur-fast) var(--sp-ease-pop);
}

.sp-card--selected {
  border-color: color-mix(in srgb, var(--sp-primary) 55%, transparent);
  box-shadow:
    0 0 0 1px color-mix(in srgb, var(--sp-primary) 40%, transparent),
    var(--sp-shadow-xs);
}

.sp-card--clickable:active {
  transform: scale(calc((1 + var(--sp-press-scale)) / 2));
}

.sp-card__top {
  display: flex;
  align-items: center;
  gap: 6px;
}

.sp-card__check {
  flex: none;
  margin: -8px 0 -8px -8px;
}

.sp-card__heading {
  flex: 1 1 auto;
  min-width: 0;
}

.sp-card__title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 10px;
}

.sp-card__title-row .sp-card__title {
  width: auto;
  flex: 0 1 auto;
  min-width: 0;
}

.sp-card__badge {
  position: relative;
  z-index: 1;
  display: inline-flex;
}

.sp-card__title,
.sp-card__more {
  appearance: none;
  background: none;
  border: 0;
  margin: 0;
  padding: 0;
  font: inherit;
  cursor: pointer;
}

.sp-card__title {
  display: block;
  width: 100%;
  text-align: start;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.0625rem;
  line-height: 1.3;
  color: var(--sp-ink);
  overflow-wrap: anywhere;
}

/* The title button stretches over the card so the whole card is a tap target */
button.sp-card__title::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
}

button.sp-card__title:focus-visible {
  outline: none;
}

button.sp-card__title:focus-visible::after {
  box-shadow: var(--sp-focus-ring);
}

.sp-card__subtitle {
  margin-top: 2px;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
  overflow-wrap: anywhere;
}

.sp-card__actions,
.sp-card__check,
.sp-card__fields,
.sp-card__more {
  position: relative;
  z-index: 1;
}

.sp-card__actions {
  flex: none;
  display: flex;
  gap: 2px;
  margin: -6px -6px -6px 0;
}

.sp-card__fields {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 8px 14px;
  margin: 10px 0 0;
  padding-top: 10px;
  border-top: 1px dashed var(--sp-line-strong);
}

.sp-card__fields--more {
  border-top-style: solid;
  border-top-color: var(--sp-line);
}

.sp-card__field {
  min-width: 0;
}

.sp-card__field dt {
  font-size: 0.8125rem;
  font-weight: 700;
  color: var(--sp-ink-muted);
}

.sp-card__field dd {
  margin: 2px 0 0;
  font-size: 0.9375rem;
  overflow-wrap: anywhere;
  min-height: 1.4em;
}

.sp-card__more {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  min-height: 40px;
  margin: 4px 0 -8px -4px;
  padding: 0 6px;
  border-radius: var(--sp-radius-pill);
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--sp-primary-ink);
}

.sp-card__more-icon {
  transition: transform var(--sp-dur) var(--sp-ease-out);
}

.sp-card__more-icon--open {
  transform: rotate(180deg);
}

.sp-cards__more {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 16px 0 4px;
}

.sp-cards__shown {
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}
</style>
