<template>
  <div
    v-if="cookbook"
    class="sp-cb-editor"
  >
    <section class="sp-cb-editor__section">
      <v-text-field
        v-model="cookbook.name"
        :label="$t('cookbook.cookbook-name')"
        color="primary"
        hide-details="auto"
      />
      <v-textarea
        v-model="cookbook.description"
        auto-grow
        :rows="2"
        :label="$t('recipe.description')"
        color="primary"
        hide-details="auto"
      />
    </section>

    <section class="sp-cb-editor__section">
      <h3 class="sp-cb-editor__heading">
        <span class="sp-icon-tile sp-icon-tile--matcha sp-cb-editor__tile">
          <v-icon
            :icon="$globals.icons.filter"
            size="18"
          />
        </span>
        {{ $t("cookbook.which-recipes") }}
      </h3>
      <p class="sp-cb-editor__hint">
        {{ $t("cookbook.which-recipes-hint") }}
      </p>
      <div class="sp-cb-editor__builder">
        <QueryFilterBuilder
          :field-defs="fieldDefs"
          :initial-query-filter="cookbook.queryFilter"
          @input="handleInput"
        />
      </div>
    </section>

    <section class="sp-cb-editor__public sp-inset">
      <v-switch
        v-model="cookbook.public"
        hide-details
        color="primary"
        inset
      >
        <template #label>
          <span class="sp-cb-editor__switch-text">
            <span class="sp-cb-editor__switch-title">{{ $t('cookbook.public-cookbook') }}</span>
            <span class="sp-cb-editor__switch-hint">{{ $t('cookbook.public-cookbook-description') }}</span>
          </span>
        </template>
      </v-switch>
    </section>
  </div>
</template>

<script setup lang="ts">
import QueryFilterBuilder from "~/components/Domain/QueryFilterBuilder.vue";
import { useRecipeFilterFields } from "~/composables/use-recipe-filter-fields";
import type { CookBookOut } from "~/lib/api/types/cookbook";

const modelValue = defineModel<CookBookOut>({ required: true });
const cookbook = toRef(modelValue);
function handleInput(value: string | undefined) {
  cookbook.value.queryFilterString = value || "";
}

const fieldDefs = useRecipeFilterFields();
</script>

<style scoped>
.sp-cb-editor {
  display: flex;
  flex-direction: column;
  gap: 22px;
  padding: 4px 2px;
}

.sp-cb-editor__section {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.sp-cb-editor__heading {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.15rem;
}

.sp-cb-editor__tile {
  width: 32px;
  height: 32px;
  border-radius: 11px;
}

.sp-cb-editor__hint {
  margin-top: -6px;
  color: var(--sp-ink-muted);
  font-size: 0.9375rem;
}

.sp-cb-editor__builder {
  padding: 10px 12px;
  border-radius: var(--sp-radius-md);
  border: 1.5px dashed var(--sp-line-strong);
}

.sp-cb-editor__public {
  padding: 8px 16px;
}

.sp-cb-editor__switch-text {
  display: flex;
  flex-direction: column;
  padding-left: 8px;
}

.sp-cb-editor__switch-title {
  font-weight: 700;
  color: var(--sp-ink);
}

.sp-cb-editor__switch-hint {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--sp-ink-muted);
}
</style>
