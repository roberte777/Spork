<template>
  <div class="d-flex flex-column ga-4">
    <ParseDialogChangeParser
      v-model="state.parser"
      :available-parsers="availableParsers"
      :show-nlp-language-hint="showNlpLanguageHint"
      @update:model-value="$emit('changeParser', $event)"
      @parse="$emit('parse')"
    />
    <div>
      <header class="rp-parse-review__head">
        <h3 class="rp-parse-review__title">
          {{ $t("recipe.parser.review-parsed-ingredients") }}
        </h3>
        <p class="rp-parse-review__hint">
          {{ $t("recipe-page.parse-review-hint") }}
        </p>
      </header>
      <v-card-text class="rp-parse-review__list">
        <VueDraggable
          v-model="parsedIngs"
          handle=".handle"
          :delay="250"
          :delay-on-touch-only="true"
          v-bind="{
            animation: 200,
            group: 'recipe-ingredients',
            disabled: false,
            ghostClass: 'ghost',
          }"
          @start="drag = true"
          @end="drag = false"
        >
          <TransitionGroup type="transition">
            <v-lazy v-for="(ingredient, index) in parsedIngs" :key="index">
              <RecipeIngredientEditor
                v-model="ingredient.ingredient"
                enable-drag-handle
                enable-context-menu
                :delete-disabled="parsedIngs.length <= 1"
                class="mb-3"
                @delete="parsedIngs.splice(index, 1)"
                @insert-above="insertNewIngredient(index)"
                @insert-below="insertNewIngredient(index + 1)"
              >
                <template #before-divider>
                  <p v-if="ingredient.input" class="rp-parse-review__original">
                    {{ $t("recipe.original-text-with-value", { originalText: ingredient.input }) }}
                  </p>
                </template>
              </RecipeIngredientEditor>
            </v-lazy>
          </TransitionGroup>
        </VueDraggable>
      </v-card-text>
    </div>
  </div>
</template>

<script setup lang="ts">
import { VueDraggable } from "vue-draggable-plus";
import type { MenuItem } from "~/components/global/BaseOverflowButton.vue";
import type { ParsedIngredient } from "~/lib/api/types/recipe";
import type { Parser } from "~/lib/api/user/recipes/recipe";

defineEmits<{
  parse: [];
  changeParser: [Parser];
}>();
const props = defineProps<{
  availableParsers: MenuItem[];
  parser: Parser;
  showNlpLanguageHint: boolean;
}>();
const parsedIngs = defineModel<ParsedIngredient[]>({ required: true });

const state = reactive({
  parser: props.parser,
});

const drag = ref(false);

function insertNewIngredient(index: number) {
  const ing = {
    input: "",
    confidence: {},
    ingredient: {
      quantity: 0,
      referenceId: uuid4(),
    },
  } as ParsedIngredient;

  parsedIngs.value.splice(index, 0, ing);
}
</script>

<style scoped>
.rp-parse-review__head {
  padding: 4px 16px 0;
}

.rp-parse-review__title {
  margin: 0;
  font-size: 1.3rem;
}

.rp-parse-review__hint {
  margin-top: 2px;
  font-size: 0.9375rem;
  color: var(--sp-ink-muted);
}

.rp-parse-review__list {
  padding-top: 8px;
}

.rp-parse-review__original {
  margin: 4px 0 2px;
  padding: 4px 10px;
  border-left: 3px solid var(--sp-primary-soft);
  font-size: 0.8125rem;
  font-style: italic;
  color: var(--sp-ink-muted);
}
</style>
