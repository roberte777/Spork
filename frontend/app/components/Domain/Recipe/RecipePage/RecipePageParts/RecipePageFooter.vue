<template>
  <div
    v-if="isEditForm"
    class="rp-source-edit"
  >
    <v-text-field
      v-model="recipe.orgURL"
      :label="$t('recipe.original-url')"
      :prepend-inner-icon="$globals.icons.link"
      hide-details="auto"
    />
    <AdvancedOnly>
      <div class="rp-extras">
        <h3 class="rp-extras__title">
          {{ $t('recipe.api-extras') }}
        </h3>
        <p class="rp-extras__hint">
          {{ $t('recipe.api-extras-description') }}
        </p>
        <div
          v-for="(_, key) in recipe.extras"
          :key="key"
          class="rp-extras__row"
        >
          <v-text-field
            v-model="recipe.extras[key]"
            density="compact"
            hide-details
            :label="key"
          />
          <v-btn
            color="error"
            variant="text"
            icon
            :aria-label="$t('general.delete')"
            @click="removeApiExtra(key)"
          >
            <v-icon :icon="$globals.icons.delete" />
          </v-btn>
        </div>
        <div class="rp-extras__row">
          <v-text-field
            v-model="apiNewKey"
            density="compact"
            hide-details
            :label="$t('recipe.message-key')"
          />
          <BaseButton
            create
            small
            @click="createApiExtra"
          />
        </div>
      </div>
    </AdvancedOnly>
  </div>
  <div
    v-else-if="isHttpUrl(recipe.orgURL) && !isCookMode"
    class="rp-source"
  >
    <a
      class="rp-source__link sp-press"
      :href="recipe.orgURL!"
      target="_blank"
      rel="noopener"
    >
      <v-icon
        :icon="$globals.icons.externalLink"
        size="18"
      />
      {{ $t("recipe.original-url") }}
      <span
        v-if="sourceSite"
        class="rp-source__site"
      >{{ sourceSite }}</span>
    </a>
  </div>
</template>

<script setup lang="ts">
import { usePageState } from "~/composables/recipe-page/shared-state";
import type { RecipeOut } from "~/lib/api/types/recipe";
import { isHttpUrl } from "~/lib/validators/url";

const recipe = defineModel<RecipeOut>({ required: true });
const { isEditForm, isCookMode } = usePageState(recipe.value.slug);
const apiNewKey = ref("");

const sourceSite = computed(() => {
  try {
    return recipe.value.orgURL ? new URL(recipe.value.orgURL).hostname.replace(/^www\./, "") : "";
  }
  catch {
    return "";
  }
});

function createApiExtra() {
  if (!recipe.value) {
    return;
  }
  if (!recipe.value.extras) {
    recipe.value.extras = {};
  }
  // check for duplicate keys
  if (Object.keys(recipe.value.extras).includes(apiNewKey.value)) {
    return;
  }
  recipe.value.extras[apiNewKey.value] = "";
  apiNewKey.value = "";
}

function removeApiExtra(key: string | number) {
  if (!recipe.value) {
    return;
  }
  if (!recipe.value.extras) {
    return;
  }
  // eslint-disable-next-line @typescript-eslint/no-dynamic-delete
  delete recipe.value.extras[key];
  recipe.value.extras = { ...recipe.value.extras };
}
</script>

<style scoped>
.rp-source {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}

.rp-source__link {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 0 18px 0 14px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  color: var(--sp-ink);
  font-weight: 800;
  font-size: 0.9375rem;
  text-decoration: none;
}

.rp-source__site {
  font-weight: 600;
  color: var(--sp-ink-muted);
}

@media (hover: hover) {
  .rp-source__link:hover {
    border-color: var(--sp-line-strong);
    box-shadow: var(--sp-shadow-sm);
  }
}

.rp-extras {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 2px dashed var(--sp-line);
}

.rp-extras__title {
  margin: 0;
  font-size: 1.1rem;
}

.rp-extras__hint {
  margin: 4px 0 12px;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.rp-extras__row {
  display: flex;
  align-items: center;
  gap: 8px;
  max-width: 520px;
  margin-bottom: 10px;
}
</style>
