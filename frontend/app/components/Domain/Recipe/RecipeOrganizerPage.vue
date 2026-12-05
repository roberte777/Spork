<template>
  <div v-if="items">
    <RecipeOrganizerDialog
      v-model="dialogs.organizer"
      :item-type="itemType"
    />

    <BaseDialog
      v-if="deleteTarget"
      v-model="dialogs.delete"
      bottom-sheet
      :title="$t('general.delete-with-name', { name: $t(translationKey) })"
      color="error"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="deleteOne()"
    >
      <v-card-text>
        <p>{{ $t("general.confirm-delete-generic-with-name", { name: $t(translationKey) }) }}</p>
        <p class="mt-4 mb-0 ml-4">
          {{ deleteTarget.name }}
        </p>
      </v-card-text>
    </BaseDialog>

    <BaseDialog
      v-if="updateTarget"
      v-model="dialogs.update"
      :title="$t('general.update')"
      :icon="$globals.icons.edit"
      can-confirm
      @confirm="updateOne()"
    >
      <v-card-text>
        <v-text-field
          v-model="updateTarget.name"
          :label="$t('general.name')"
        />
        <v-switch
          v-if="itemType === Organizer.Tool"
          v-model="updateTarget.onHand"
          color="primary"
          inset
          hide-details
          :label="$t('tool.on-hand')"
        />
      </v-card-text>
    </BaseDialog>

    <div class="sp-org-page">
      <div class="sp-org-page__head">
        <BasePageTitle
          align="start"
          class="mt-0"
          :eyebrow="eyebrow"
        >
          <template #title>
            <slot name="title" />
          </template>
        </BasePageTitle>
        <BaseButton
          create
          class="sp-org-page__create"
          @click="dialogs.organizer = true"
        >
          {{ $t(createKey) }}
        </BaseButton>
      </div>

      <div class="sp-org-page__search">
        <v-text-field
          v-model="searchString"
          variant="solo"
          rounded
          hide-details
          single-line
          autofocus
          clearable
          :placeholder="$t('search.search-placeholder')"
          :aria-label="$t('search.search')"
          :prepend-inner-icon="$globals.icons.search"
        />
        <p
          v-if="items.length"
          class="sp-org-page__count"
        >
          {{ $t(countKey, { count: fuzzyItems.length }, fuzzyItems.length) }}
        </p>
      </div>

      <div class="sp-org-groups">
        <section
          v-for="(itms, key) in itemsSorted"
          :key="'header' + key"
          class="sp-org-group"
        >
          <h2
            v-if="isTitle(key)"
            class="sp-org-group__letter"
          >
            <span>{{ key }}</span>
          </h2>
          <ul class="sp-org-wall">
            <li
              v-for="(item, index) in itms"
              :key="item.id"
              class="sp-org"
              :class="`sp-org--${tintOf(item.name)}`"
              :style="{ '--i': index }"
            >
              <span
                class="sp-org__icon"
                aria-hidden="true"
              >
                <v-icon
                  :icon="icon"
                  size="18"
                />
              </span>
              <span class="sp-org__text">
                <NuxtLink
                  :to="`/g/${groupSlug}?${itemType}=${item.id}`"
                  class="sp-org__link"
                >
                  {{ item.name }}
                </NuxtLink>
                <span class="sp-org__meta">
                  <template v-if="typeof item.recipeCount === 'number'">
                    {{ $t("recipe.recipe-count", { count: item.recipeCount }, item.recipeCount) }}
                  </template>
                  <span
                    v-if="item.onHand"
                    class="sp-org__onhand"
                  >
                    <v-icon
                      :icon="$globals.icons.check"
                      size="14"
                    />
                    {{ $t("tool.on-hand") }}
                  </span>
                </span>
              </span>
              <v-menu location="bottom end">
                <template #activator="{ props: menuProps }">
                  <v-btn
                    v-bind="menuProps"
                    icon
                    variant="text"
                    class="sp-org__menu"
                    :aria-label="$t('recipe.options-for-recipe', { name: item.name })"
                  >
                    <v-icon :icon="$globals.icons.dotsVertical" />
                  </v-btn>
                </template>
                <v-list>
                  <v-list-item
                    :prepend-icon="presets.edit.icon"
                    :title="presets.edit.title"
                    @click="openUpdateDialog(item)"
                  />
                  <v-list-item
                    :prepend-icon="presets.delete.icon"
                    :title="presets.delete.title"
                    @click="confirmDelete(item)"
                  />
                </v-list>
              </v-menu>
            </li>
          </ul>
        </section>
      </div>

      <BaseEmptyState
        v-if="!fuzzyItems.length"
        :doodle="items.length ? 'search' : 'list'"
        :tint="items.length ? 'lavender' : 'matcha'"
        :title="items.length ? $t('search.no-results') : $t('recipe.organizers-empty')"
        :message="items.length ? $t('search.try-another-word') : $t('recipe.organizers-empty-message')"
      >
        <template
          v-if="!items.length"
          #actions
        >
          <BaseButton
            create
            @click="dialogs.organizer = true"
          >
            {{ $t(createKey) }}
          </BaseButton>
        </template>
      </BaseEmptyState>
    </div>
  </div>
</template>

<script setup lang="ts" generic="T extends { id: string; name: string; slug: string; onHand?: boolean; recipeCount?: number }">
import Fuse from "fuse.js";
import { useContextPresets } from "~/composables/use-context-presents";
import RecipeOrganizerDialog from "~/components/Domain/Recipe/RecipeOrganizerDialog.vue";
import { Organizer, type RecipeOrganizer } from "~/lib/api/types/non-generated";
import { useRouteQuery } from "~/composables/use-router";
import { deepCopy } from "~/composables/use-utils";
import { stickerTint } from "~/lib/recipe/sticker-tint";

const props = defineProps<{
  items: T[];
  icon: string;
  itemType: RecipeOrganizer;
}>();

const emit = defineEmits<{
  update: [item: T];
  delete: [id: string];
}>();

const state = reactive({
  // Search Options
  options: {
    ignoreLocation: true,
    shouldSort: true,
    threshold: 0.2,
    location: 0,
    distance: 20,
    findAllMatches: true,
    maxPatternLength: 32,
    minMatchCharLength: 1,
    keys: ["name"],
  },
});

const auth = useSporkAuth();
const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user?.value?.groupSlug || "");

// =================================================================
// Context Menu

const dialogs = ref({
  organizer: false,
  update: false,
  delete: false,
});

const presets = useContextPresets();
const i18n = useI18n();

const eyebrow = computed(() => {
  switch (props.itemType) {
    case Organizer.Tag: return i18n.t("recipe.organizer-tags-eyebrow");
    case Organizer.Tool: return i18n.t("recipe.organizer-tools-eyebrow");
    default: return i18n.t("recipe.organizer-categories-eyebrow");
  }
});

const createKey = computed(() => {
  switch (props.itemType) {
    case Organizer.Tag: return "tag.create-a-tag";
    case Organizer.Tool: return "tool.create-a-tool";
    default: return "category.create-a-category";
  }
});

const countKey = computed(() => {
  switch (props.itemType) {
    case Organizer.Tag: return "tag.tag-count";
    case Organizer.Tool: return "tool.tool-count";
    default: return "category.category-count";
  }
});

/** Each name keeps its pastel everywhere: here, on recipe cards and in filters */
function tintOf(name: string) {
  return stickerTint(name);
}

const translationKey = computed<string>(() => {
  const typeMap = {
    categories: "category.category",
    tags: "tag.tag",
    tools: "tool.tool",
    foods: "shopping-list.food",
    households: "household.household",
  };
  return typeMap[props.itemType] || "";
});

const deleteTarget = shallowRef<T | null>(null);
const updateTarget = ref<T | null>(null) as Ref<T | null>;

function confirmDelete(item: T) {
  deleteTarget.value = item;
  dialogs.value.delete = true;
}

function deleteOne() {
  if (!deleteTarget.value) {
    return;
  }

  emit("delete", deleteTarget.value.id);
}

function openUpdateDialog(item: T) {
  updateTarget.value = deepCopy(item);
  dialogs.value.update = true;
}

function updateOne() {
  if (!updateTarget.value) {
    return;
  }

  emit("update", updateTarget.value);
}

// ================================================================
// Search Functions

const searchString = useRouteQuery("q", "");

const fuse = computed(() => {
  return new Fuse(props.items, state.options);
});

const fuzzyItems = computed<T[]>(() => {
  if (searchString.value.trim() === "") {
    return props.items;
  }
  const result = fuse.value.search(searchString.value.trim() as string);
  return result.map(x => x.item);
});

// =================================================================
// Sorted Items

const itemsSorted = computed(() => {
  const byLetter: { [key: string]: Array<T> } = {};

  if (!fuzzyItems.value) {
    return byLetter;
  }

  [...fuzzyItems.value]
    .sort((a, b) => a.name.localeCompare(b.name))
    .forEach((item) => {
      const letter = item.name[0].toUpperCase();
      if (!byLetter[letter]) {
        byLetter[letter] = [];
      }
      byLetter[letter].push(item);
    });

  return byLetter;
});

function isTitle(str: number | string) {
  return typeof str === "string" && str.length === 1;
}
</script>

<style scoped>
.sp-org-page {
  max-width: 1100px;
  margin: 0 auto;
  padding: 4px 0 48px;
}

.sp-org-page__head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px 24px;
  margin-bottom: 22px;
}

.sp-org-page__create {
  margin-bottom: 6px;
}

@media (max-width: 599.98px) {
  .sp-org-page__create {
    width: 100%;
    height: 48px !important;
  }
}

.sp-org-page__search {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px 18px;
  margin-bottom: 8px;
}

.sp-org-page__search > .v-input {
  flex: 1 1 280px;
  max-width: 560px;
}

.sp-org-page__search :deep(.v-field) {
  min-height: 50px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-sm);
}

.sp-org-page__search :deep(.v-field__input) {
  min-height: 48px;
  padding-top: 0;
  padding-bottom: 0;
}

.sp-org-page__search :deep(.v-field__prepend-inner > .v-icon) {
  opacity: 1;
  color: var(--sp-primary);
}

.sp-org-page__count {
  margin: 0;
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.5rem;
  line-height: 1;
  color: var(--sp-ink-muted);
  transform: rotate(-1.5deg);
}

.sp-org-group {
  margin-top: 26px;
}

/* A big letter with a dashed rule running off to the right */
.sp-org-group__letter {
  display: flex;
  align-items: center;
  gap: 14px;
  margin: 0 0 12px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.6rem;
  line-height: 1;
  color: var(--sp-primary);
}

.sp-org-group__letter::after {
  content: "";
  flex: 1 1 auto;
  border-top: 2px dashed var(--sp-line-strong);
}

/* The sticker wall */
.sp-org-wall {
  display: flex;
  flex-wrap: wrap;
  gap: 14px 12px;
  margin: 0;
  padding: 4px 2px;
  list-style: none;
}

.sp-org {
  --sp-org-bg: var(--sp-primary-soft);
  --sp-org-ink: var(--sp-primary-ink);
  --sp-org-tilt: -1.2deg;
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 168px;
  max-width: 100%;
  min-height: 60px;
  padding: 8px 2px 8px 10px;
  border-radius: 18px;
  background: var(--sp-org-bg);
  color: var(--sp-ink);
  box-shadow:
    0 0 0 2.5px var(--sp-surface),
    var(--sp-shadow-sm);
  transform: rotate(var(--sp-org-tilt));
  transition:
    transform var(--sp-dur) var(--sp-ease-pop),
    box-shadow var(--sp-dur) var(--sp-ease-out);
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) backwards;
  animation-delay: calc(min(var(--i, 0), 12) * 30ms);
}

.sp-org:nth-child(even) {
  --sp-org-tilt: 1deg;
}

.sp-org:nth-child(3n) {
  --sp-org-tilt: -0.4deg;
}

@media (hover: hover) {
  .sp-org:hover {
    transform: rotate(0deg) translateY(-2px) scale(1.03);
    box-shadow:
      0 0 0 2.5px var(--sp-surface),
      var(--sp-shadow-md);
  }
}

.sp-org:active:not(:has(.v-btn:active)) {
  transform: rotate(0deg) scale(var(--sp-press-scale));
}

.sp-org:has(.sp-org__link:focus-visible) {
  outline: 2.5px solid var(--sp-primary);
  outline-offset: 4px;
}

.sp-org--matcha {
  --sp-org-bg: var(--sp-secondary-soft);
  --sp-org-ink: var(--sp-secondary-ink);
}

.sp-org--caramel {
  --sp-org-bg: var(--sp-caramel-soft);
  --sp-org-ink: color-mix(in srgb, var(--sp-accent) var(--sp-ink-mix), var(--sp-ink));
}

.sp-org--lavender {
  --sp-org-bg: var(--sp-info-soft);
  --sp-org-ink: color-mix(in srgb, var(--sp-info) var(--sp-ink-mix), var(--sp-ink));
}

.sp-org__icon {
  display: grid;
  place-items: center;
  flex: none;
  width: 34px;
  height: 34px;
  border-radius: 12px;
  background: color-mix(in srgb, var(--sp-surface) 70%, transparent);
  color: var(--sp-org-ink);
}

.sp-org__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1 1 auto;
}

.sp-org__link {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.0625rem;
  line-height: 1.2;
  color: var(--sp-ink);
  text-decoration: none;
  outline: none;
  overflow-wrap: anywhere;
}

/* The whole sticker opens the filtered recipe list; the menu sits above the link */
.sp-org__link::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
}

.sp-org__meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0 8px;
  font-size: 0.8125rem;
  font-weight: 700;
  color: var(--sp-org-ink);
}

.sp-org__onhand {
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.sp-org__menu.v-btn {
  position: relative;
  z-index: 1;
  flex: none;
  width: 44px;
  height: 44px;
  color: var(--sp-org-ink);
}

/*
 * Phones: one continuous wall. The letter groups dissolve into the flow, each letter a small marker
 * in front of its stickers, so a long list doesn't take screen after screen.
 */
@media (max-width: 599.98px) {
  .sp-org-groups {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px 8px;
    margin-top: 18px;
  }

  .sp-org-group,
  .sp-org-wall {
    display: contents;
  }

  .sp-org-group__letter {
    display: inline-grid;
    place-items: center;
    width: 28px;
    height: 28px;
    margin: 0 2px 0 4px;
    border-radius: 50%;
    background: var(--sp-primary-soft);
    color: var(--sp-primary-ink);
    font-size: 0.9375rem;
  }

  .sp-org-group__letter::after {
    content: none;
  }

  .sp-org {
    min-width: 0;
    min-height: 44px;
    gap: 2px;
    padding: 2px 0 2px 14px;
    border-radius: var(--sp-radius-pill);
  }

  .sp-org__icon {
    display: none;
  }

  /* One line per sticker: the name, then the count, then the menu */
  .sp-org__text {
    flex-direction: row;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 0 8px;
  }

  .sp-org__link {
    font-size: 0.975rem;
  }

  .sp-org__menu.v-btn {
    width: 40px;
    height: 40px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sp-org,
  .sp-org:hover {
    transform: none;
  }
}
</style>
