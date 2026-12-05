<template>
  <div class="rp-parse-info">
    <div class="rp-parse-info__art">
      <BaseDoodle
        name="list"
        :size="76"
        animation="bob"
      />
    </div>
    <p class="rp-parse-info__eyebrow sp-hand">
      {{ $t("recipe.parser.ingredient-parser-headline") }}
    </p>
    <h3 class="rp-parse-info__title">
      {{ $t("recipe.parser.ingredient-parser-title") }}
    </h3>
    <p class="rp-parse-info__text">
      {{ $t("recipe.parser.ingredient-parser-description") }}
    </p>
    <p class="rp-parse-info__text">
      {{ $t("recipe.parser.ingredient-parser-final-review-description") }}
    </p>
    <h4 class="rp-parse-info__subtitle">
      {{ $t("recipe.parser.ingredient-parser-result-title") }}
    </h4>
    <div class="rp-parse-info__results">
      <span
        v-if="autoParsed"
        class="sp-sticker sp-sticker--matcha rp-parse-info__sticker"
      >
        <v-icon
          :icon="$globals.icons.checkboxMarkedCircle"
          size="18"
        />
        {{ $t("recipe.parser.ingredient-parser-result-success", autoParsed) }}
      </span>
      <span class="sp-sticker sp-sticker--caramel rp-parse-info__sticker">
        <v-icon
          :icon="$globals.icons.alert"
          size="18"
        />
        {{ $t("recipe.parser.ingredient-parser-result-failed", toReview) }}
      </span>
    </div>
  </div>
  <v-checkbox
    v-model="dontShowAgain"
    class="ml-3"
    hide-details
    density="compact"
    :label="$t('recipe.parser.dont-show-again')"
  />
</template>

<script setup lang="ts">
const dontShowAgain = defineModel<boolean>({ default: true });
defineProps<{
  autoParsed: number;
  toReview: number;
}>();
</script>

<style scoped>
.rp-parse-info {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 8px 16px 12px;
  text-align: center;
}

.rp-parse-info__art {
  display: grid;
  place-items: center;
  width: 112px;
  height: 100px;
  border-radius: 46% 54% 52% 48% / 55% 45% 55% 45%;
  background: var(--sp-secondary-soft);
}

.rp-parse-info__eyebrow {
  margin-top: 6px;
  color: var(--sp-primary);
  transform: rotate(-2deg);
}

.rp-parse-info__title {
  margin: 0;
  font-size: 1.3rem;
}

.rp-parse-info__text {
  max-width: 52ch;
  font-size: 0.9375rem;
  line-height: 1.55;
  color: var(--sp-ink-muted);
}

.rp-parse-info__subtitle {
  margin-top: 10px;
  font-family: var(--sp-font-body);
  font-weight: 800;
  font-size: 0.9375rem;
}

.rp-parse-info__results {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 4px;
}

.rp-parse-info__sticker {
  font-size: 0.9375rem;
  padding: 0.45em 1em;
}
</style>
