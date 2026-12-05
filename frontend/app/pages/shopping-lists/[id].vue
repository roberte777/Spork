<template>
  <v-container
    v-if="shoppingList"
    class="sl-page"
    :class="{ 'sl-page--docked': !isWide }"
  >
    <BaseDialog
      v-model="state.checkAllDialog"
      bottom-sheet
      :title="$t('general.confirm')"
      :icon="$globals.icons.checkboxMultipleMarkedOutline"
      can-confirm
      @confirm="checkAll"
    >
      <v-card-text>
        {{ $t('shopping-list.are-you-sure-you-want-to-check-all-items') }}
      </v-card-text>
    </BaseDialog>

    <BaseDialog
      v-model="state.uncheckAllDialog"
      bottom-sheet
      :title="$t('general.confirm')"
      :icon="$globals.icons.checkboxMultipleBlankOutline"
      can-confirm
      @confirm="uncheckAll"
    >
      <v-card-text>
        {{ $t('shopping-list.are-you-sure-you-want-to-uncheck-all-items') }}
      </v-card-text>
    </BaseDialog>

    <BaseDialog
      v-model="state.deleteCheckedDialog"
      bottom-sheet
      :title="$t('general.confirm')"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="deleteChecked"
    >
      <v-card-text>
        {{ $t('shopping-list.are-you-sure-you-want-to-delete-checked-items') }}
      </v-card-text>
    </BaseDialog>

    <!-- Reorder Labels -->
    <BaseDialog
      v-model="reorderLabelsDialog"
      :icon="$globals.icons.tagArrowUp"
      :title="$t('shopping-list.reorder-labels')"
      :submit-icon="$globals.icons.save"
      :submit-text="$t('general.save')"
      can-submit
      @submit="saveLabelOrder"
      @close="cancelLabelOrder"
    >
      <v-card height="fit-content" max-height="70vh" style="overflow-y: auto;">
        <VueDraggable
          v-if="localLabels"
          v-model="localLabels"
          handle=".handle"
          :delay="250"
          :delay-on-touch-only="true"
          class="my-2"
          @update:model-value="updateLabelOrder"
        >
          <div v-for="(labelSetting, index) in localLabels" :key="labelSetting.id">
            <MultiPurposeLabelSection v-model="localLabels[index]" use-color />
          </div>
        </VueDraggable>
      </v-card>
    </BaseDialog>

    <header class="sl-head">
      <v-btn
        class="sl-head__back"
        variant="text"
        :prepend-icon="$globals.icons.chevronLeft"
        to="/shopping-lists?disableRedirect=true"
      >
        {{ $t("shopping-list.all-lists") }}
      </v-btn>

      <div class="sl-head__row">
        <div class="sl-head__title">
          <h1 class="sl-head__name">
            {{ shoppingList.name }}
          </h1>
          <BaseSquiggle
            :width="104"
            class="sl-head__squiggle"
          />
        </div>

        <!-- The search toggle stays while the field is open, so a list that shrinks to the
             threshold mid-search can still close it. "Check all" would also check items the
             search is hiding, so it is disabled while searching. -->
        <div class="sl-head__tools">
          <template v-if="canSearch || isSearchOpen">
            <v-btn
              v-if="isWide"
              :variant="isSearchOpen ? 'tonal' : 'text'"
              :color="isSearchOpen ? 'primary' : undefined"
              :prepend-icon="$globals.icons.search"
              :aria-pressed="isSearchOpen"
              @click="toggleSearch"
            >
              {{ $t("search.search") }}
            </v-btn>
            <v-btn
              v-else
              :variant="isSearchOpen ? 'tonal' : 'text'"
              :color="isSearchOpen ? 'primary' : undefined"
              :icon="$globals.icons.search"
              :aria-label="$t('search.search')"
              :aria-pressed="isSearchOpen"
              @click="toggleSearch"
            />
          </template>
          <template v-if="isWide">
            <v-menu location="bottom end">
              <template #activator="{ props: copyProps }">
                <v-btn
                  variant="text"
                  :prepend-icon="$globals.icons.contentCopy"
                  :append-icon="$globals.icons.chevronDown"
                  v-bind="copyProps"
                >
                  {{ $t("general.copy") }}
                </v-btn>
              </template>
              <v-list density="compact">
                <v-list-item
                  :prepend-icon="$globals.icons.contentCopy"
                  @click="copyListItems('plain')"
                >
                  <v-list-item-title>{{ $t("shopping-list.copy-as-text") }}</v-list-item-title>
                </v-list-item>
                <v-list-item
                  :prepend-icon="$globals.icons.contentCopy"
                  @click="copyListItems('markdown')"
                >
                  <v-list-item-title>{{ $t("shopping-list.copy-as-markdown") }}</v-list-item-title>
                </v-list-item>
              </v-list>
            </v-menu>
            <v-btn
              variant="text"
              :prepend-icon="$globals.icons.checkboxMultipleMarkedOutline"
              :disabled="isSearching || !listItems.unchecked.length"
              @click="openCheckAll"
            >
              {{ $t("shopping-list.check-all-items") }}
            </v-btn>
          </template>
          <v-menu location="bottom end">
            <template #activator="{ props: moreProps }">
              <v-btn
                :icon="$globals.icons.dotsVertical"
                variant="text"
                :aria-label="$t('shopping-list.list-actions')"
                v-bind="moreProps"
              />
            </template>
            <v-list density="compact">
              <template v-if="!isWide">
                <v-list-item
                  :prepend-icon="$globals.icons.contentCopy"
                  @click="copyListItems('plain')"
                >
                  <v-list-item-title>{{ $t("shopping-list.copy-as-text") }}</v-list-item-title>
                </v-list-item>
                <v-list-item
                  :prepend-icon="$globals.icons.contentCopy"
                  @click="copyListItems('markdown')"
                >
                  <v-list-item-title>{{ $t("shopping-list.copy-as-markdown") }}</v-list-item-title>
                </v-list-item>
                <v-list-item
                  :prepend-icon="$globals.icons.checkboxMultipleMarkedOutline"
                  :disabled="isSearching || !listItems.unchecked.length"
                  @click="openCheckAll"
                >
                  <v-list-item-title>{{ $t("shopping-list.check-all-items") }}</v-list-item-title>
                </v-list-item>
              </template>
              <v-list-item
                :prepend-icon="$globals.icons.checkboxMultipleBlankOutline"
                :disabled="isSearching || !listItems.checked.length"
                @click="openUncheckAll"
              >
                <v-list-item-title>{{ $t("shopping-list.uncheck-all-items") }}</v-list-item-title>
              </v-list-item>
              <v-list-item
                :prepend-icon="$globals.icons.delete"
                :disabled="isSearching || !listItems.checked.length"
                @click="openDeleteChecked"
              >
                <v-list-item-title>{{ $t("shopping-list.delete-checked") }}</v-list-item-title>
              </v-list-item>
              <v-divider class="my-1" />
              <v-list-item
                :prepend-icon="$globals.icons.tagArrowUp"
                @click="toggleReorderLabelsDialog()"
              >
                <v-list-item-title>{{ $t("shopping-list.reorder-labels") }}</v-list-item-title>
              </v-list-item>
              <v-list-item
                :prepend-icon="$globals.icons.tags"
                @click="$router.push(`/group/data/labels`)"
              >
                <v-list-item-title>{{ $t("shopping-list.manage-labels") }}</v-list-item-title>
              </v-list-item>
            </v-list>
          </v-menu>
        </div>
      </div>

      <ShoppingListProgress
        v-if="totalCount"
        class="sl-head__progress"
        :checked="listItems.checked.length"
        :total="totalCount"
      />
    </header>

    <BannerWarning
      v-if="isOffline"
      :title="$t('shopping-list.you-are-offline')"
      :description="$t('shopping-list.you-are-offline-description')"
    />

    <!-- Viewer -->
    <section
      v-if="!edit"
      class="sl-view"
    >
      <!-- Search, toggled from the page title -->
      <v-text-field
        v-if="isSearchOpen"
        :model-value="search"
        :label="$t('search.search')"
        :prepend-inner-icon="$globals.icons.search"
        autofocus
        clearable
        hide-details
        variant="solo"
        rounded
        single-line
        class="sl-view__search"
        @update:model-value="value => search = value ?? ''"
        @click:clear="clearSearch"
      />

      <!-- Create Item: docked at the bottom on phones, inline at the top on desktop -->
      <ShoppingListAddItemForm
        v-if="!isWide"
        v-model="createListItemData"
        :labels="allLabels || []"
        :units="allUnits || []"
        :foods="allFoods || []"
        @save="createListItem"
      />

      <ShoppingListQuickAdd
        v-else
        v-model="createListItemData"
        class="sl-view__add"
        :foods="allFoods || []"
        :labels="allLabels || []"
        :units="allUnits || []"
        @save="createListItem"
      />

      <BaseEmptyState
        v-if="!totalCount"
        doodle="list"
        tint="matcha"
        :title="$t('shopping-list.empty-list-title')"
        :message="$t('shopping-list.empty-list-message')"
      />

      <div
        v-else-if="!listItems.unchecked.length && !isSearching"
        class="sl-view__done"
      >
        <div class="sl-view__done-art">
          <BaseDoodle
            name="tote"
            :size="64"
            animation="bob"
          />
          <BaseDoodle
            name="sparkle"
            :size="22"
            tint="none"
            animation="twinkle"
            class="sl-view__done-sparkle"
          />
        </div>
        <div>
          <p class="sp-hand sl-view__done-hand">
            {{ $t("shopping-list.all-done") }}
          </p>
          <p class="sl-view__done-text">
            {{ $t("shopping-list.all-done-message") }}
          </p>
        </div>
      </div>

      <TransitionGroup
        name="sl-group"
        tag="div"
        class="sl-view__groups"
      >
        <template
          v-for="(value, key, groupIndex) in itemsByLabel"
          :key="key"
        >
          <ShoppingListSection
            v-if="hasMatches(value)"
            class="sp-stagger-item"
            :style="{ '--i': groupIndex }"
            :title="String(key)"
            :count="countMatches(value)"
            :color="getLabelColor(String(key))"
          >
            <VueDraggable
              :model-value="value"
              handle=".handle"
              :delay="250"
              :delay-on-touch-only="true"
              :animation="180"
              ghost-class="sl-drag-ghost"
              :disabled="isSearching"
              @start="loadingCounter += 1"
              @end="loadingCounter -= 1"
              @update:model-value="updateIndexUncheckedByLabel(key.toString(), $event)"
            >
              <TransitionGroup name="sl-row">
                <template
                  v-for="(item, index) in value"
                  :key="item.id"
                >
                  <ShoppingListItem
                    v-if="matchesSearch(item)"
                    v-model="value[index]"
                    class="shopping-list-item-row"
                    :edit="editingItem === item.id"
                    :draggable="!isSearching"
                    :labels="allLabels || []"
                    :units="allUnits || []"
                    :foods="allFoods || []"
                    :recipes="recipeMap"
                    @checked="(item) => {
                      saveListItem(item);
                      itemCheckedToast(item);
                    }"
                    @save="(item) => {
                      editingItem = undefined;
                      saveListItem(item);
                    }"
                    @delete="deleteListItem(item)"
                    @view="editingItem = undefined"
                    @edit="editingItem = item.id"
                  />
                </template>
              </TransitionGroup>
            </VueDraggable>
          </ShoppingListSection>
        </template>
      </TransitionGroup>

      <!-- Checked Items -->
      <ShoppingListSection
        v-if="listItems.checked && hasMatches(listItems.checked)"
        v-model:open="checkedOpen"
        bag
        class="sl-view__bag"
        :title="$t('shopping-list.in-the-bag')"
        :count="visibleCheckedCount"
      >
        <template #actions>
          <!-- both act on every checked item, including any the search is hiding -->
          <v-btn
            variant="text"
            size="small"
            :prepend-icon="$globals.icons.checkboxMultipleBlankOutline"
            :disabled="isSearching"
            @click="openUncheckAll"
          >
            {{ $t("shopping-list.uncheck-all-items") }}
          </v-btn>
          <v-btn
            variant="text"
            size="small"
            color="error"
            :prepend-icon="$globals.icons.delete"
            :disabled="isSearching"
            @click="openDeleteChecked"
          >
            {{ $t("shopping-list.delete-checked") }}
          </v-btn>
        </template>
        <TransitionGroup name="sl-row">
          <div
            v-for="(item, idx) in listItems.checked"
            v-show="matchesSearch(item)"
            :key="item.id"
          >
            <ShoppingListItem
              v-model="listItems.checked[idx]"
              class="shopping-list-item-row"
              :labels="allLabels || []"
              :units="allUnits || []"
              :foods="allFoods || []"
              @checked="saveListItem"
              @save="saveListItem"
              @delete="deleteListItem(item)"
            />
          </div>
        </TransitionGroup>
      </ShoppingListSection>

      <v-alert
        v-if="!hasSearchResults"
        type="info"
        variant="tonal"
        density="compact"
      >
        {{ $t('search.no-results') }}
      </v-alert>
    </section>

    <!-- Recipe References -->
    <ShoppingListRecipes
      v-if="shoppingList.recipeReferences && shoppingList.recipeReferences.length > 0"
      class="sl-page__recipes"
      :references="shoppingList.recipeReferences"
      :disabled="isOffline"
      @add="addRecipeReferenceToList"
      @remove="removeRecipeReferenceToList"
    />

    <div class="sl-page__awake">
      <ShoppingListWakeSwitch />
    </div>
  </v-container>
</template>

<script setup lang="ts">
import { VueDraggable } from "vue-draggable-plus";
import MultiPurposeLabelSection from "~/components/Domain/ShoppingList/MultiPurposeLabelSection.vue";
import ShoppingListAddItemForm from "~/components/Domain/ShoppingList/ShoppingListAddItemForm.vue";
import ShoppingListQuickAdd from "~/components/Domain/ShoppingList/ShoppingListQuickAdd.vue";
import ShoppingListItem from "~/components/Domain/ShoppingList/ShoppingListItem.vue";
import ShoppingListProgress from "~/components/Domain/ShoppingList/ShoppingListProgress.vue";
import ShoppingListRecipes from "~/components/Domain/ShoppingList/ShoppingListRecipes.vue";
import ShoppingListSection from "~/components/Domain/ShoppingList/ShoppingListSection.vue";
import ShoppingListWakeSwitch from "~/components/Domain/ShoppingList/ShoppingListWakeSwitch.vue";
import { useIsDesktopShell } from "~/composables/use-app-navigation";
import { useShoppingListPage } from "~/composables/shopping-list-page/use-shopping-list-page";
import { useLabelStore, useUnitStore, useFoodStore } from "~/composables/store";
import { alert } from "~/composables/use-toast";
import type { ShoppingListItemOut } from "~/lib/api/types/household";

definePageMeta({
  middleware: ["auth"],
});

const i18n = useI18n();
// labelled toolbar and an inline add field on desktop; icons, an overflow and a docked add field on phones
const isWide = useIsDesktopShell();

useSeoMeta({
  title: i18n.t("shopping-list.shopping-list"),
});

const route = useRoute();
const id = route.params.id as string;

const editingItem = ref<string | undefined>(undefined);
const shoppingListPage = useShoppingListPage(id);
const { store: allLabels } = useLabelStore();
const { store: allUnits } = useUnitStore();
const { store: allFoods } = useFoodStore();

function itemCheckedToast(item: ShoppingListItemOut) {
  setTimeout(() => {
    alert.info(
      i18n.t("shopping-list.item-checked-off", { item: item.food?.name || item.note || i18n.t("recipe.ingredient") }),
      undefined,
      {
        timeout: 4000,
        action: {
          message: i18n.t("general.undo"),
          onClick: () => {
            item.checked = false;
            shoppingListPage.saveListItem(item);
          },
        },
      },
    );
  }, 500);
}

const {
  shoppingList,
  state,
  checkAll,
  uncheckAll,
  deleteChecked,
  reorderLabelsDialog,
  localLabels,
  saveLabelOrder,
  cancelLabelOrder,
  updateLabelOrder,
  edit,
  openCheckAll,
  copyListItems,
  toggleReorderLabelsDialog,
  isOffline,
  createListItemData,
  createListItem,
  itemsByLabel,
  getLabelColor,
  loadingCounter,
  updateIndexUncheckedByLabel,
  recipeMap,
  saveListItem,
  deleteListItem,
  listItems,
  openUncheckAll,
  openDeleteChecked,
  removeRecipeReferenceToList,
  addRecipeReferenceToList,
  search,
  isSearching,
  isSearchOpen,
  canSearch,
  toggleSearch,
  matchesSearch,
  hasMatches,
  countMatches,
  clearSearch,
  visibleCheckedCount,
  hasSearchResults,
} = shoppingListPage;

// Once per streak of failures: the items stay queued and look saved, so this is the only sign they aren't
watch(shoppingListPage.hasFailedWrites, (failed) => {
  if (failed) {
    alert.error(i18n.t("shopping-list.changes-not-saved"));
  }
});

const totalCount = computed(() => shoppingList.value?.listItems?.length ?? 0);

// Open the checked section while searching, so an item that has already been
// checked off can be found and unchecked without opening the section by hand.
const checkedOpen = ref(false);
watch(isSearching, (searching) => {
  checkedOpen.value = searching;
});
</script>

<style scoped>
.sl-page {
  max-width: 920px;
  padding-bottom: 48px;
}

/* room for the docked add field above the tab bar */
.sl-page--docked {
  padding-bottom: 104px;
}

.sl-head__back.v-btn {
  margin-inline-start: -12px;
  color: var(--sp-ink-muted);
}

.sl-head__row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px 16px;
  margin-top: 2px;
}

.sl-head__title {
  min-width: 0;
}

.sl-head__name {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: clamp(1.6rem, 1.25rem + 1.4vw, 2.25rem);
  line-height: 1.12;
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

.sl-head__squiggle {
  margin-top: 2px;
  color: var(--sp-primary);
}

.sl-head__tools {
  flex: none;
  display: flex;
  align-items: center;
  gap: 2px;
  margin-top: 4px;
}

.sl-head__progress {
  margin-top: 16px;
}

.sl-view {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin-top: 22px;
}

.sl-view__groups {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.sl-view__done {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 18px 22px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-secondary-soft);
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out);
}

.sl-view__done-art {
  position: relative;
  flex: none;
  color: var(--sp-ink);
}

.sl-view__done-sparkle {
  position: absolute;
  top: -6px;
  right: -10px;
  color: var(--sp-primary);
}

.sl-view__done-hand {
  font-size: 1.7rem;
  line-height: 1;
  color: var(--sp-secondary-ink);
  transform: rotate(-2deg);
  transform-origin: left bottom;
}

.sl-view__done-text {
  margin-top: 4px;
  font-weight: 600;
  color: var(--sp-ink);
}

.sl-page__recipes {
  margin-top: 36px;
}

.sl-page__awake {
  display: flex;
  justify-content: flex-end;
  margin-top: 24px;
}

/* a row that's been ticked fades and slides down out of its group */
.sl-row-leave-active {
  transition:
    opacity var(--sp-dur-slow) var(--sp-ease-out),
    transform var(--sp-dur-slow) var(--sp-ease-out);
}

.sl-row-leave-to {
  opacity: 0;
  transform: translateY(14px);
}

.sl-row-enter-active {
  animation: sp-rise-in var(--sp-dur-slow) var(--sp-ease-out);
}

.sl-group-leave-active {
  transition: opacity var(--sp-dur) var(--sp-ease-out);
}

.sl-group-leave-to {
  opacity: 0;
}

:deep(.sl-drag-ghost) {
  opacity: 0.5;
  background: var(--sp-primary-soft);
}

@media (max-width: 959.98px) {
  .sl-page__awake {
    justify-content: center;
  }
}
</style>
