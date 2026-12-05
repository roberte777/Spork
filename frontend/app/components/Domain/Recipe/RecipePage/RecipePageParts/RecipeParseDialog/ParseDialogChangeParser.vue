<template>
  <div class="rp-parser">
    <button
      type="button"
      class="rp-parser__retry"
      @click="$emit('parse')"
    >
      <span class="sp-icon-tile sp-icon-tile--lavender rp-parser__tile">
        <v-icon
          :icon="$globals.icons.refresh"
          size="18"
        />
      </span>
      {{ $t('recipe.parser.try-again-with-parser', { parser: currentParserText }) }}
    </button>
    <v-btn
      variant="tonal"
      color="secondary"
      size="small"
      :prepend-icon="$globals.icons.edit"
      @click.stop="open = true"
    >
      {{ $t('recipe.parser.select-parser') }}
    </v-btn>
  </div>
  <v-alert
    v-if="showNlpLanguageHint"
    type="info"
    variant="tonal"
    density="compact"
    class="mt-3 text-body-2"
  >
    {{ $t("recipe.parser.natural-language-processor-english-only") }}
  </v-alert>
  <BaseDialog
    v-model="open"
    bottom-sheet
    :title="$t('recipe.parser.select-parser')"
    :icon="$globals.icons.fileSign"
  >
    <v-list>
      <v-list-item
        v-for="(parser) in availableParsers.filter(({ hide }) => !hide)"
        :key="parser.value"
        link
        :append-icon="$globals.icons.chevronRight"
        @click="
          currentParser = parser.value as Parser;
          $emit('parse')
        "
      >
        {{ parser.text }}
      </v-list-item>
    </v-list>
  </BaseDialog>
</template>

<script setup lang="ts">
import type { MenuItem } from "~/components/global/BaseOverflowButton.vue";
import type { Parser } from "~/lib/api/user/recipes/recipe";

defineProps<{ availableParsers: MenuItem[]; showNlpLanguageHint: boolean }>();
const emit = defineEmits<{ parse: [] }>();
const currentParser = defineModel<Parser>({ default: "nlp" });

const { t } = useI18n();

const currentParserText = computed(() => {
  switch (currentParser.value) {
    case "brute": return t("recipe.parser.brute-parser");
    case "openai": return t("recipe.parser.ai-parser");
  }
  return t("recipe.parser.natural-language-processor");
});
const open = ref(false);
watch(currentParser, () => emit("parse"));
</script>

<style scoped>
.rp-parser {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  padding: 8px 12px 8px 8px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-info-soft);
}

.rp-parser__retry {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1 1 220px;
  min-height: 44px;
  padding: 0;
  border: 0;
  background: none;
  color: var(--sp-ink);
  font: inherit;
  font-weight: 700;
  font-size: 0.9375rem;
  text-align: start;
  cursor: pointer;
}

.rp-parser__tile.sp-icon-tile {
  width: 34px;
  height: 34px;
  border-radius: 12px;
  background: var(--sp-surface);
}
</style>
