<template>
  <v-container
    v-if="shoppingListChoices && ready"
    class="sl-index"
  >
    <BaseDialog
      v-model="state.createDialog"
      bottom-sheet
      :title="$t('shopping-list.create-shopping-list')"
      :icon="$globals.icons.formatListCheck"
      can-submit
      :submit-disabled="!isCreateNameValid"
      @submit="createOne"
    >
      <v-card-text>
        <v-text-field
          v-model.trim="state.createName"
          autofocus
          :label="$t('shopping-list.new-list')"
        />
      </v-card-text>
    </BaseDialog>

    <!-- Settings -->
    <BaseDialog
      v-model="state.ownerDialog"
      bottom-sheet
      :icon="$globals.icons.admin"
      :title="$t('user.edit-user')"
      can-confirm
      @confirm="updateOwner"
    >
      <v-container>
        <v-form>
          <v-select
            v-model="updateUserId"
            :items="allUsers"
            item-title="fullName"
            item-value="id"
            :label="$t('general.owner')"
            :prepend-icon="$globals.icons.user"
          />
        </v-form>
      </v-container>
    </BaseDialog>

    <BaseDialog
      v-model="state.deleteDialog"
      bottom-sheet
      :title="$t('general.confirm')"
      :icon="$globals.icons.alertCircle"
      color="error"
      can-confirm
      @confirm="deleteOne"
    >
      <v-card-text>{{ $t('shopping-list.are-you-sure-you-want-to-delete-this-item') }}</v-card-text>
    </BaseDialog>
    <header class="sl-index__head">
      <div class="sl-index__heading">
        <BasePageTitle
          align="start"
          class="mt-0"
          :eyebrow="$t('shopping-list.eyebrow-lists')"
          :title="$t('shopping-list.shopping-lists')"
          :squiggle-width="96"
        />
        <BaseDoodle
          name="tote"
          :size="$vuetify.display.xs ? 52 : 72"
          animation="bob"
          class="sl-index__doodle"
        />
      </div>
      <v-btn
        class="sl-index__new"
        color="primary"
        :size="$vuetify.display.xs ? 'large' : 'default'"
        :prepend-icon="$globals.icons.createAlt"
        @click="state.createDialog = true"
      >
        {{ $t("shopping-list.new-list") }}
      </v-btn>
    </header>

    <div class="sl-index__bar">
      <v-switch
        v-model="preferences.viewAllLists"
        color="primary"
        density="compact"
        hide-details
        :label="$t('shopping-list.show-everyones-lists')"
      />
    </div>

    <BaseEmptyState
      v-if="!shoppingListChoices.length"
      doodle="tote"
      :title="$t('shopping-list.no-lists-title')"
      :message="$t('shopping-list.no-lists-message')"
    >
      <template #actions>
        <v-btn
          color="primary"
          :prepend-icon="$globals.icons.createAlt"
          @click="state.createDialog = true"
        >
          {{ $t("shopping-list.new-list") }}
        </v-btn>
      </template>
    </BaseEmptyState>

    <section class="sl-index__grid">
      <article
        v-for="(list, i) in shoppingListChoices"
        :key="list.id"
        class="sl-card sp-stagger-item"
        :style="{ '--i': i }"
      >
        <span
          class="sp-icon-tile sl-card__tile"
          :class="TILE_TINTS[i % TILE_TINTS.length]"
          aria-hidden="true"
        >
          <BaseDoodle
            :name="i % 2 ? 'list' : 'tote'"
            :size="34"
            tint="none"
          />
        </span>
        <div class="sl-card__body">
          <NuxtLink
            :to="`/shopping-lists/${list.id}`"
            class="sl-card__name"
          >
            {{ list.name }}
          </NuxtLink>
          <Transition name="sl-count">
            <div
              v-if="hasCount(list.id)"
              class="sl-card__progress"
            >
              <p class="sl-card__status">
                <template v-if="countFor(list.id).total">
                  {{ $t("shopping-list.progress-picked-up", countFor(list.id)) }}
                </template>
                <template v-else>
                  {{ $t("shopping-list.empty-for-now") }}
                </template>
              </p>
              <div
                v-if="countFor(list.id).total"
                class="sl-card__bar"
                aria-hidden="true"
              >
                <span :style="{ transform: `scaleX(${countFor(list.id).checked / countFor(list.id).total})` }" />
              </div>
            </div>
          </Transition>
        </div>
        <v-menu location="bottom end">
          <template #activator="{ props: menuProps }">
            <v-btn
              class="sl-card__menu"
              :icon="$globals.icons.dotsVertical"
              variant="text"
              :aria-label="$t('shopping-list.list-options', { name: list.name })"
              v-bind="menuProps"
            />
          </template>
          <v-list density="compact">
            <v-list-item
              :prepend-icon="$globals.icons.user"
              @click="toggleOwnerDialog(list)"
            >
              <v-list-item-title>{{ $t("shopping-list.change-owner") }}</v-list-item-title>
            </v-list-item>
            <v-list-item
              :prepend-icon="$globals.icons.delete"
              class="text-error"
              @click="openDelete(list.id)"
            >
              <v-list-item-title>{{ $t("general.delete") }}</v-list-item-title>
            </v-list-item>
          </v-list>
        </v-menu>
      </article>
    </section>
  </v-container>
</template>

<script setup lang="ts">
import type { ShoppingListOut } from "~/lib/api/types/household";
import { useUserApi } from "~/composables/api";
import { useAsyncKey } from "~/composables/use-utils";
import { useShoppingListPreferences } from "~/composables/use-users/preferences";
import type { UserOut } from "~/lib/api/types/user";

definePageMeta({
  middleware: ["auth"],
});

const auth = useSporkAuth();
const i18n = useI18n();
const ready = ref(false);
const userApi = useUserApi();
const route = useRoute();

useSeoMeta({
  title: i18n.t("shopping-list.shopping-list"),
});

const overrideDisableRedirect = ref(false);
const disableRedirect = computed(() => route.query.disableRedirect === "true" || overrideDisableRedirect.value);
const preferences = useShoppingListPreferences();

const state = reactive({
  createName: "",
  createDialog: false,
  deleteDialog: false,
  deleteTarget: "",
  ownerDialog: false,
  ownerTarget: ref<ShoppingListOut | null>(null),
});
const isCreateNameValid = computed(() => state.createName.trim().length > 0);

const { data: shoppingLists } = useAsyncData(useAsyncKey(), async () => {
  return await fetchShoppingLists();
});

const TILE_TINTS = ["", "sp-icon-tile--matcha", "sp-icon-tile--caramel", "sp-icon-tile--lavender"];

// How far along each list is. The list payload has no items or counts, so ask the items endpoint for
// each list's total and ticked count with one-row pages (only the totals are read), a few lists at a time.
// The cards show straight away; each one's progress appears when its counts arrive.
const COUNT_CONCURRENCY = 4;
const counts = ref(new Map<string, { checked: number; total: number }>());

async function countItems(listId: string, onlyChecked: boolean) {
  const filter = `shopping_list_id="${listId}"${onlyChecked ? " AND checked=true" : ""}`;
  const { data } = await userApi.shopping.items.getAll(1, 1, { queryFilter: filter });
  return data?.total ?? null;
}

// lists whose counts have been asked for and not arrived yet, so a refresh meanwhile doesn't ask again
const counting = new Set<string>();

/** Counts the given lists that have no counts yet and aren't being counted */
async function fetchCounts(listIds: string[]) {
  const ids = listIds.filter(id => !counts.value.has(id) && !counting.has(id));
  ids.forEach(id => counting.add(id));
  let next = 0;
  async function worker() {
    while (next < ids.length) {
      const id = ids[next++]!;
      try {
        const [total, checked] = await Promise.all([countItems(id, false), countItems(id, true)]);
        if (total !== null && checked !== null) {
          counts.value = new Map(counts.value).set(id, { checked, total });
        }
      }
      finally {
        counting.delete(id);
      }
    }
  }
  await Promise.all(Array.from({ length: Math.min(COUNT_CONCURRENCY, ids.length) }, worker));
}

function hasCount(id: string) {
  return counts.value.has(id);
}

function countFor(id: string) {
  return counts.value.get(id) ?? { checked: 0, total: 0 };
}

const shoppingListChoices = computed(() => {
  if (!shoppingLists.value) {
    return [];
  }

  return shoppingLists.value.filter(list => preferences.value.viewAllLists || list.userId === auth.user.value?.id);
});

// This has to appear before the shoppingListChoices watcher, otherwise that runs first and the redirect is not disabled
watch(
  () => preferences.value.viewAllLists,
  () => {
    overrideDisableRedirect.value = true;
  },
);

// Once the lists are in, either open the only list or show the page and count the lists on it
function showPage() {
  ready.value = true;
  fetchCounts(shoppingListChoices.value.map(list => list.id));
}

watch(
  shoppingListChoices,
  async (choices) => {
    if (!shoppingLists.value) return;
    if (!disableRedirect.value && choices.length === 1) {
      // a failed or cancelled navigation leaves us here, so show the page after all
      const failure = await navigateTo(`/shopping-lists/${choices[0]!.id}`);
      if (failure) showPage();
    }
    else {
      showPage();
    }
  },
  {
    deep: true,
    immediate: true,
  },
);

async function fetchShoppingLists() {
  const { data } = await userApi.shopping.lists.getAll(1, -1, { orderBy: "name", orderDirection: "asc" });

  if (!data) {
    return [];
  }

  return data.items;
}

async function refresh() {
  shoppingLists.value = await fetchShoppingLists();
}

async function createOne() {
  if (!isCreateNameValid.value) return;
  const { data } = await userApi.shopping.lists.createOne({ name: state.createName.trim() });

  if (data) {
    refresh();
    state.createName = "";
  }
}

async function toggleOwnerDialog(list: ShoppingListOut) {
  if (!state.ownerDialog) {
    state.ownerTarget = list;
    await fetchAllUsers();
  }
  state.ownerDialog = !state.ownerDialog;
}

// ===============================================================
// Shopping List Edit User/Owner

const allUsers = ref<UserOut[]>([]);
const updateUserId = ref<string | undefined>();
async function fetchAllUsers() {
  const { data } = await userApi.households.fetchMembers();
  if (!data) {
    return;
  }

  // update current user
  allUsers.value = data.items.sort((a, b) => ((a.fullName || "") < (b.fullName || "") ? -1 : 1));
  updateUserId.value = state.ownerTarget?.userId;
}

async function updateOwner() {
  if (!state.ownerTarget || !updateUserId.value) {
    return;
  }
  // user has not changed, so we should not update
  if (state.ownerTarget.userId === updateUserId.value) {
    return;
  }
  // get full list, so the move does not delete shopping list items
  const { data: fullList } = await userApi.shopping.lists.getOne(state.ownerTarget.id);
  if (!fullList) {
    return;
  }
  const { data } = await userApi.shopping.lists.updateOne(
    state.ownerTarget.id,
    { ...fullList, userId: updateUserId.value },
  );

  if (data) {
    refresh();
  }
}

function openDelete(id: string) {
  state.deleteDialog = true;
  state.deleteTarget = id;
}

async function deleteOne() {
  const { data } = await userApi.shopping.lists.deleteOne(state.deleteTarget);
  if (data) {
    refresh();
  }
}
</script>

<style scoped>
.sl-index {
  max-width: 860px;
  padding-bottom: 48px;
}

.sl-index__head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 16px 24px;
  margin-top: 16px;
}

.sl-index__heading {
  display: flex;
  align-items: flex-end;
  gap: 18px;
  min-width: 0;
}

.sl-index__doodle {
  flex: none;
  margin-bottom: 6px;
  color: var(--sp-ink);
}

.sl-index__new {
  margin-inline-start: auto;
  margin-bottom: 10px;
}

.sl-index__bar {
  display: flex;
  align-items: center;
  margin: 14px 0 14px;
}

/* phones: the title and its doodle share a row, "New list" goes full width underneath */
@media (max-width: 599.98px) {
  .sl-index__heading {
    flex: 1 1 100%;
    justify-content: space-between;
  }

  .sl-index__new {
    flex: 1 1 100%;
    margin: 0;
  }
}

.sl-index__bar .v-switch {
  flex: 0 1 auto;
}

.sl-index__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 340px), 1fr));
  gap: 14px;
}

.sl-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 16px;
  min-height: 96px;
  padding: 16px 8px 16px 18px;
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-lg);
  box-shadow: var(--sp-shadow-sm);
  transition:
    transform var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .sl-card:hover {
    transform: translateY(var(--sp-lift)) rotate(var(--sp-tilt));
    box-shadow: var(--sp-shadow-lg);
  }

  .sl-card:hover .sl-card__tile {
    transform: rotate(4deg) scale(1.06);
  }
}

.sl-card:has(.sl-card__name:active) {
  transform: scale(0.98);
}

.sl-card:has(.sl-card__name:focus-visible) {
  box-shadow: var(--sp-focus-ring);
}

.sl-card__tile {
  width: 56px;
  height: 56px;
  border-radius: 18px;
}

.sl-card__body {
  flex: 1 1 auto;
  min-width: 0;
}

.sl-card__name {
  display: block;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.25rem;
  line-height: 1.25;
  letter-spacing: -0.01em;
  color: var(--sp-ink);
  text-decoration: none;
  overflow-wrap: anywhere;
  outline: none;
}

/* the whole card opens the list */
.sl-card__name::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
}

.sl-card__status {
  margin-top: 4px;
  font-size: 0.9375rem;
  color: var(--sp-ink-muted);
}

.sl-card__bar {
  position: relative;
  height: 6px;
  margin-top: 8px;
  max-width: 220px;
  overflow: hidden;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
}

.sl-card__bar > span {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background: var(--sp-secondary);
  transform-origin: left center;
  transition: transform var(--sp-dur-slow) var(--sp-ease-out);
}

.sl-count-enter-active {
  animation: sp-fade-in var(--sp-dur-slow) var(--sp-ease-out);
}

.sl-card__menu {
  position: relative;
  z-index: 1;
  align-self: flex-start;
  color: var(--sp-ink-muted);
}
</style>
