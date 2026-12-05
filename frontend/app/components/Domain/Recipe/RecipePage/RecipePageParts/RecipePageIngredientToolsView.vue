<template>
  <section
    v-if="recipe.recipeIngredient.length || recipe.tools?.length"
    class="rp-ingcard sp-paper"
    :class="{ 'rp-ingcard--cook': isCookMode }"
  >
    <RecipeIngredients
      :value="recipe.recipeIngredient"
      :scale="scale"
      :is-cook-mode="isCookMode"
      :storage-key="ingredientStorageKey"
    >
      <template
        v-if="$slots.controls"
        #controls
      >
        <div class="rp-ingcard__controls">
          <slot name="controls" />
        </div>
      </template>
    </RecipeIngredients>

    <div
      v-if="!isEditMode && recipe.tools && recipe.tools.length > 0"
      class="rp-tools"
    >
      <h3 class="rp-tools__title">
        <span
          class="sp-icon-tile sp-icon-tile--lavender rp-tools__tile"
          aria-hidden="true"
        >
          <v-icon
            :icon="$globals.icons.tools"
            size="18"
          />
        </span>
        {{ $t("tool.required-tools") }}
      </h3>
      <p
        v-if="canSaveTools"
        class="rp-tools__hint"
      >
        {{ $t("recipe-page.tick-tools") }}
      </p>
      <ul class="rp-tools__list">
        <li
          v-for="(tool, index) in recipe.tools"
          :key="tool.id ?? index"
          class="rp-tool"
          :class="{ 'rp-tool--on': recipeTools[index]?.onHand }"
          @click="onRowClick($event, index)"
        >
          <RecipePageCheckbox
            :model-value="!!recipeTools[index]?.onHand"
            :label="`${tool.name}: ${$t('tool.on-hand')}`"
            :large="isCookMode"
            @update:model-value="setOnHand(index, $event)"
          />
          <span class="rp-tool__name">{{ tool.name }}</span>
          <span
            v-if="recipeTools[index]?.onHand"
            class="rp-tool__badge"
          >{{ $t("tool.on-hand") }}</span>
        </li>
      </ul>
    </div>
  </section>
</template>

<script setup lang="ts">
import type { RecipeToolWithOnHand } from "~/composables/store/use-tool-store";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { usePageState, usePageUser } from "~/composables/recipe-page/shared-state";
import { useToolStore } from "~/composables/store";
import type { RecipeOut } from "~/lib/api/types/recipe";
import RecipeIngredients from "~/components/Domain/Recipe/RecipeIngredients.vue";
import RecipePageCheckbox from "./RecipePageCheckbox.vue";

interface Props {
  recipe: RecipeOut;
  scale: number;
  isCookMode?: boolean;
  ingredientStorageKey?: string;
}
const props = withDefaults(defineProps<Props>(), {
  isCookMode: false,
  ingredientStorageKey: undefined,
});

const { isOwnGroup } = useLoggedInState();

const toolStore = isOwnGroup.value ? useToolStore() : null;
const { user } = usePageUser();
const { isEditMode } = usePageState(props.recipe.slug);

const canSaveTools = computed(() => !!(user.id && user.householdSlug && toolStore));

const recipeTools = ref<RecipeToolWithOnHand[]>([]);
watch(() => props.recipe.tools, () => {
  if (!(user.householdSlug && toolStore)) {
    recipeTools.value = props.recipe.tools.map(tool => ({ ...tool, onHand: false }) as RecipeToolWithOnHand);
  }
  else {
    recipeTools.value = props.recipe.tools.map((tool) => {
      const onHand = tool.householdsWithTool?.includes(user.householdSlug) || false;
      return { ...tool, onHand } as RecipeToolWithOnHand;
    });
  }
}, { immediate: true });

function setOnHand(index: number, value: boolean) {
  const tool = recipeTools.value[index];
  if (!tool) {
    return;
  }
  tool.onHand = value;
  updateTool(index);
}

function onRowClick(event: MouseEvent, index: number) {
  if ((event.target as HTMLElement | null)?.closest("a, button, input")) {
    return;
  }
  setOnHand(index, !recipeTools.value[index]?.onHand);
}

function updateTool(index: number) {
  if (user.id && user.householdSlug && toolStore) {
    const tool = recipeTools.value[index];
    if (!tool) {
      return;
    }
    if (tool.onHand && !tool.householdsWithTool?.includes(user.householdSlug)) {
      if (!tool.householdsWithTool) {
        tool.householdsWithTool = [user.householdSlug];
      }
      else {
        tool.householdsWithTool.push(user.householdSlug);
      }
    }
    else if (!tool.onHand && tool.householdsWithTool?.includes(user.householdSlug)) {
      tool.householdsWithTool = tool.householdsWithTool.filter(household => household !== user.householdSlug);
    }

    toolStore.actions.updateOne(tool);
  }
  else {
    console.log("no user, skipping server update");
  }
}
</script>

<style scoped>
.rp-ingcard {
  padding: 22px 22px 18px;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) 80ms both;
}

@media (max-width: 599.98px) {
  .rp-ingcard {
    padding: 18px 16px 14px;
  }
}

.rp-ingcard__controls {
  margin: 4px 0 10px;
  padding: 10px 0 12px;
  border-block: 2px dashed var(--sp-line);
}

.rp-ingcard--cook {
  padding: 20px;
}

.rp-ingcard--cook .rp-ingcard__controls {
  margin-top: 0;
  border-top: 0;
  padding-top: 0;
}

/* ---- Tools: the same checklist as the ingredients ---- */
.rp-tools {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 2px dashed var(--sp-line);
}

.rp-tools__title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.2rem;
  line-height: 1.25;
}

.rp-tools__tile.sp-icon-tile {
  width: 32px;
  height: 32px;
  border-radius: 11px;
}

.rp-tools__hint {
  margin-top: 6px;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.rp-tools__list {
  margin: 6px 0 0;
  padding: 0;
  list-style: none;
}

.rp-tool {
  display: flex;
  align-items: center;
  gap: 14px;
  min-height: 48px;
  padding: 8px 4px 8px 2px;
  border-bottom: 1px dashed var(--sp-line);
  cursor: pointer;
}

.rp-tool:last-child {
  border-bottom: 0;
}

.rp-tool__name {
  flex: 1;
  min-width: 0;
  font-size: 1.0625rem;
  font-weight: 600;
}

.rp-tool__badge {
  flex: none;
  padding: 2px 10px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-secondary-soft);
  color: var(--sp-secondary-ink);
  font-size: 0.8125rem;
  font-weight: 800;
  animation: sp-pop-in var(--sp-dur) var(--sp-ease-out) both;
}

.rp-ingcard--cook .rp-tool__name {
  font-size: 1.2rem;
}
</style>
