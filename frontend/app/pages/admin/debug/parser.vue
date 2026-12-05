<template>
  <v-container class="sp-debug">
    <SettingsPageHeader
      :eyebrow="$t('admin.debug-eyebrow')"
      :title="$t('admin.ingredients-natural-language-processor')"
      doodle="whisk"
      tint="matcha"
    >
      {{ $t('admin.ingredients-natural-language-processor-explanation') }}
    </SettingsPageHeader>

    <SettingsSection
      :icon="$globals.icons.slotMachine"
      tint="matcha"
      :title="$t('admin.ingredient-text')"
      :description="$t('admin.ingredients-natural-language-processor-explanation-2')"
    >
      <div class="sp-debug__controls">
        <v-btn-toggle
          v-model="state.parser"
          mandatory="force"
          @change="processIngredient"
        >
          <v-btn value="nlp">
            {{ $t('admin.nlp') }}
          </v-btn>
          <v-btn value="brute">
            {{ $t('admin.brute') }}
          </v-btn>
          <v-btn value="openai">
            {{ $t('admin.ai-providers') }}
          </v-btn>
        </v-btn-toggle>
        <v-checkbox
          v-model="showConfidence"
          :label="$t('admin.show-individual-confidence')"
          hide-details
          density="comfortable"
        />
      </div>
      <v-form
        class="sp-debug__form"
        @submit.prevent="processIngredient"
      >
        <v-text-field
          v-model="state.ingredient"
          :label="$t('admin.ingredient-text')"
          hide-details
        />
        <v-btn
          type="submit"
          color="primary"
          variant="flat"
          size="large"
          :prepend-icon="$globals.icons.check"
        >
          {{ $t("general.submit") }}
        </v-btn>
      </v-form>

      <div
        v-if="state.results"
        class="sp-debug__results"
      >
        <p
          v-if="state.parser !== 'brute' && getConfidence('average')"
          class="sp-debug__average"
        >
          <span class="sp-sticker sp-sticker--matcha">
            {{ $t('admin.average-confident', [getConfidence("average")]) }}
          </span>
        </p>
        <dl class="sp-debug__props">
          <template
            v-for="(prop, key, index) in properties"
            :key="key"
          >
            <div
              v-if="prop.value"
              class="sp-debug__prop sp-stagger-item"
              :style="{ '--i': index }"
            >
              <dt>{{ prop.subtitle }}</dt>
              <dd>{{ prop.value }}</dd>
              <span
                v-if="prop.confidence && showConfidence"
                class="sp-debug__confidence"
              >
                {{ $t('admin.average-confident', [prop.confidence]) }}
              </span>
            </div>
          </template>
        </dl>
      </div>
    </SettingsSection>

    <SettingsSection
      :icon="$globals.icons.formatListCheck"
      tint="caramel"
      :title="$t('admin.try-an-example')"
    >
      <ul class="sp-debug__examples">
        <li
          v-for="(text, idx) in tryText"
          :key="idx"
        >
          <button
            type="button"
            class="sp-debug__example"
            @click="processTryText(text)"
          >
            <v-icon
              size="16"
              :icon="$globals.icons.play"
            />
            {{ text }}
          </button>
        </li>
      </ul>
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import { alert } from "~/composables/use-toast";
import { useUserApi } from "~/composables/api";
import type { IngredientConfidence } from "~/lib/api/types/recipe";
import type { Parser } from "~/lib/api/user/recipes/recipe";

type ConfidenceAttribute = "average" | "comment" | "name" | "unit" | "quantity" | "food";

definePageMeta({
  layout: "admin",
});

const api = useUserApi();

const state = reactive({
  loading: false,
  ingredient: "",
  results: false,
  parser: "nlp" as Parser,
});

const i18n = useI18n();

// Set page title
useSeoMeta({
  title: i18n.t("admin.parser"),
});

const confidence = ref<IngredientConfidence>({});

function getColor(attribute: ConfidenceAttribute) {
  const percentage = getConfidence(attribute);
  if (percentage === undefined) return;

  const p_as_num = parseFloat(percentage.replace("%", ""));

  // Set color based off range
  if (p_as_num > 75) {
    return "success";
  }
  else if (p_as_num > 60) {
    return "warning";
  }
  else {
    return "error";
  }
}

function getConfidence(attribute: ConfidenceAttribute) {
  if (!confidence.value) {
    return;
  }

  const property = confidence.value[attribute];
  if (property !== undefined && property !== null) {
    return `${(+property * 100).toFixed(0)}%`;
  }
  return undefined;
}

const tryText = [
  "2 tbsp minced cilantro, leaves and stems",
  "1 large yellow onion, coarsely chopped",
  "1 1/2 tsp garam masala",
  "1 inch piece fresh ginger, (peeled and minced)",
  "2 cups mango chunks, (2 large mangoes) (fresh or frozen)",
];

function processTryText(str: string) {
  state.ingredient = str;
  processIngredient();
}

async function processIngredient() {
  if (state.ingredient === "") {
    return;
  }

  state.loading = true;

  const { data } = await api.recipes.parseIngredient(state.parser, state.ingredient);

  if (data) {
    state.results = true;

    if (data.confidence) confidence.value = data.confidence;

    // TODO: Remove ts-ignore
    // ts-ignore because data will likely change significantly once I figure out how to return results
    // for the parser. For now we'll leave it like this
    properties.comment.value = data.ingredient.note || "";
    properties.quantity.value = data.ingredient.quantity || "";
    properties.unit.value = data.ingredient?.unit?.name || "";
    properties.food.value = data.ingredient?.food?.name || "";

    (["comment", "quantity", "unit", "food"] as ConfidenceAttribute[]).forEach((property) => {
      const color = getColor(property);
      const confidence = getConfidence(property);
      if (color) {
        properties[property].color = color;
      }
      if (confidence) {
        properties[property].confidence = confidence;
      }
    });
  }
  else {
    alert.error(i18n.t("events.something-went-wrong") as string);
    state.results = false;
  }
  state.loading = false;
}

const properties = reactive({
  quantity: {
    subtitle: i18n.t("recipe.quantity"),
    value: "" as string | number,
    color: null,
    confidence: null,
  },
  unit: {
    subtitle: i18n.t("recipe.unit"),
    value: "",
    color: null,
    confidence: null,
  },
  food: {
    subtitle: i18n.t("shopping-list.food"),
    value: "",
    color: null,
    confidence: null,
  },
  comment: {
    subtitle: i18n.t("recipe.comment"),
    value: "",
    color: null,
    confidence: null,
  },
});

const showConfidence = ref(false);
</script>

<style scoped>
.sp-debug {
  max-width: 920px;
  padding-bottom: 40px;
}

.sp-debug__controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 16px;
  margin-bottom: 14px;
}

.sp-debug__form {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.sp-debug__form .v-input {
  flex: 1 1 280px;
}

.sp-debug__results {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 2px dashed var(--sp-line);
}

.sp-debug__average {
  margin-bottom: 12px;
}

.sp-debug__props {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
  gap: 10px;
  margin: 0;
}

.sp-debug__prop {
  padding: 12px 14px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}

.sp-debug__prop dt {
  font-size: 0.8125rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.sp-debug__prop dd {
  margin: 4px 0 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.15rem;
}

.sp-debug__confidence {
  display: block;
  margin-top: 6px;
  font-size: 0.8125rem;
  font-weight: 700;
  color: var(--sp-ink-muted);
}

.sp-debug__examples {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.sp-debug__example {
  appearance: none;
  background: var(--sp-foam);
  border: 0;
  font: inherit;
  color: inherit;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  min-height: 44px;
  padding: 8px 14px;
  border-radius: var(--sp-radius-md);
  text-align: start;
  transition:
    background-color var(--sp-dur-fast) var(--sp-ease-out),
    transform var(--sp-dur-fast) var(--sp-ease-pop);
}

.sp-debug__example:hover {
  background: var(--sp-primary-soft);
}

.sp-debug__example:active {
  transform: scale(0.99);
}
</style>
