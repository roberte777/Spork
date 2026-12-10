<template>
  <div>
    <!-- Step 1: which of the gathering's recipes to shop for -->
    <BaseDialog
      v-model="dialog"
      bottom-sheet
      :title="$t('gathering.choose-recipes')"
      :icon="$globals.icons.cartCheck"
      :submit-text="$t('gathering.next')"
      :submit-disabled="!selectedIds.length"
      :loading="loading"
      can-submit
      @submit="next"
    >
      <v-card-text>
        <template v-if="recipeItems.length">
          <p class="gt-shop__hint">
            {{ noneAssigned ? $t("gathering.choose-recipes-hint-all") : $t("gathering.choose-recipes-hint") }}
          </p>
          <v-checkbox
            v-for="item in recipeItems"
            :key="item.id"
            v-model="selectedIds"
            :value="item.id"
            hide-details
            density="comfortable"
          >
            <template #label>
              <span class="gt-shop__label">
                <span>{{ item.title }}</span>
                <span class="gt-shop__bringer">
                  {{ item.assignedUser ? item.assignedUser.fullName || item.assignedUser.username : $t("gathering.nobody-yet") }}
                </span>
              </span>
            </template>
          </v-checkbox>
        </template>
        <BaseEmptyState
          v-else
          compact
          doodle="tote"
          :message="$t('gathering.no-recipes-on-gathering')"
        />
      </v-card-text>
    </BaseDialog>

    <!-- Step 2: the usual list and ingredient picker -->
    <RecipeDialogAddToShoppingList
      v-if="shoppingLists"
      v-model="listDialog"
      :recipes="chosenRecipes"
      :shopping-lists="shoppingLists"
      @list-created="addShoppingList"
    />
  </div>
</template>

<script setup lang="ts">
import RecipeDialogAddToShoppingList from "~/components/Domain/Recipe/RecipeDialogAddToShoppingList.vue";
import type { RecipeWithScale } from "~/components/Domain/Recipe/RecipeDialogAddToShoppingList.vue";
import { useAddToShoppingListDialog } from "~/composables/shopping-list-page/use-add-to-shopping-list-dialog";
import { preselectedShoppingItemIds } from "~/composables/use-gatherings";
import type { GatheringItemOut } from "~/lib/api/types/household";

const props = defineProps<{
  items: GatheringItemOut[];
  currentUserId: string;
}>();

const dialog = defineModel<boolean>({ default: false });

const { shoppingLists, open: listDialog, addAllLoading: loading, addAllToList, addShoppingList } = useAddToShoppingListDialog();

/** Free-text items have nothing to shop for, so only recipe items are offered */
const recipeItems = computed(() => props.items.filter(item => item.recipe));
const noneAssigned = computed(() => !recipeItems.value.some(item => item.assignedUserId));
const selectedIds = ref<string[]>([]);
const chosenRecipes = ref<RecipeWithScale[]>([]);

watch(dialog, (open) => {
  if (open) {
    selectedIds.value = preselectedShoppingItemIds(props.items, props.currentUserId);
  }
});

async function next() {
  chosenRecipes.value = recipeItems.value
    .filter(item => selectedIds.value.includes(item.id) && item.recipe)
    .map(item => ({ ...item.recipe!, scale: 1 }));
  dialog.value = false;
  await addAllToList();
}
</script>

<style scoped>
.gt-shop__label {
  display: flex;
  flex-direction: column;
}

.gt-shop__bringer {
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.gt-shop__hint {
  margin-bottom: 8px;
  color: var(--sp-ink-muted);
}
</style>
