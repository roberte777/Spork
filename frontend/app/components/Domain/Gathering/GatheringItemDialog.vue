<template>
  <BaseDialog
    v-model="dialog"
    :title="item ? $t('gathering.edit-item') : $t('gathering.add-item')"
    :submit-text="item ? $t('general.save') : $t('general.add')"
    :icon="$globals.icons.potSteam"
    :submit-disabled="submitDisabled"
    width="900"
    bottom-sheet
    can-submit
    disable-submit-on-enter
    @submit="submit"
  >
    <v-card-text class="gt-item-dialog">
      <div class="gt-item-dialog__settings">
        <v-btn-toggle
          v-model="mode"
          mandatory
          class="w-100"
        >
          <v-btn
            value="recipe"
            class="flex-grow-1"
            :prepend-icon="$globals.icons.silverwareForkKnife"
          >
            {{ $t("gathering.item-recipe") }}
          </v-btn>
          <v-btn
            value="other"
            class="flex-grow-1"
            :prepend-icon="$globals.icons.textBox"
          >
            {{ $t("gathering.item-other") }}
          </v-btn>
        </v-btn-toggle>

        <v-text-field
          v-if="mode === 'other'"
          v-model="title"
          class="mt-4"
          :label="$t('gathering.item-title')"
          :placeholder="$t('gathering.item-title-placeholder')"
        />
        <v-text-field
          v-model="note"
          class="mt-4"
          :label="$t('gathering.item-note')"
          :placeholder="$t('gathering.item-note-placeholder')"
        />
        <GatheringAssigneeSelect
          v-if="!item"
          v-model="assignedUserId"
          :members="members"
        />
      </div>

      <div
        v-if="mode === 'recipe'"
        class="gt-item-dialog__recipes"
      >
        <RecipeSelector
          ref="selector"
          v-model="recipe"
          height="auto"
        />
      </div>
    </v-card-text>
  </BaseDialog>
</template>

<script setup lang="ts">
import RecipeSelector from "~/components/Domain/Recipe/RecipeSelector.vue";
import GatheringAssigneeSelect from "~/components/Domain/Gathering/GatheringAssigneeSelect.vue";
import type { GatheringAudienceMember, GatheringItemCreate, GatheringItemOut } from "~/lib/api/types/household";
import type { RecipeSummary } from "~/lib/api/types/recipe";

const props = withDefaults(defineProps<{
  /** The item to edit; leave empty to add a new one */
  item?: GatheringItemOut | null;
  members?: GatheringAudienceMember[];
  /** Who a new item starts assigned to */
  defaultAssigneeId?: string | null;
}>(), {
  item: null,
  members: () => [],
  defaultAssigneeId: null,
});

const emit = defineEmits<{
  submit: [payload: GatheringItemCreate];
}>();

const dialog = defineModel<boolean>({ default: false });

const selector = ref<InstanceType<typeof RecipeSelector> | null>(null);
const mode = ref<"recipe" | "other">("recipe");
const recipe = ref<RecipeSummary | null>(null);
const title = ref("");
const note = ref("");
const assignedUserId = ref<string | null>(null);

watch(dialog, (open) => {
  if (!open) {
    return;
  }
  const item = props.item;
  mode.value = item && !item.recipeId ? "other" : "recipe";
  recipe.value = item?.recipe ?? null;
  title.value = item && !item.recipeId ? item.title : "";
  note.value = item?.note ?? "";
  assignedUserId.value = item ? item.assignedUserId : props.defaultAssigneeId;
  selector.value?.reset();
}, { immediate: true });

const submitDisabled = computed(() => mode.value === "recipe" ? !recipe.value : !title.value.trim());

function submit() {
  const isRecipe = mode.value === "recipe";
  emit("submit", {
    recipeId: isRecipe ? recipe.value?.id ?? null : null,
    title: isRecipe ? null : title.value.trim(),
    note: note.value.trim() || null,
    assignedUserId: assignedUserId.value,
  });
}
</script>

<style scoped>
.gt-item-dialog {
  display: grid;
  gap: 16px;
}

@media (min-width: 840px) {
  .gt-item-dialog:has(.gt-item-dialog__recipes) {
    grid-template-columns: minmax(260px, 1fr) 1.4fr;
    align-items: start;
  }
}
</style>
