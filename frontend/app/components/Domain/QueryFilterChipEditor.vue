<template>
  <v-card
    class="filter-editor"
    :min-width="$vuetify.display.xs ? undefined : 360"
    :max-width="$vuetify.display.xs ? undefined : 440"
  >
    <div class="filter-editor__head">
      <span class="sp-icon-tile sp-icon-tile--lavender filter-editor__tile">
        <v-icon
          :icon="$globals.icons.filter"
          size="18"
        />
      </span>
      <h3 class="filter-editor__title">
        {{ field.label }}
      </h3>
    </div>
    <div class="filter-editor__body">
      <v-select
        :model-value="field.relationalOperatorValue.value"
        :items="field.relationalOperatorChoices"
        item-title="label"
        item-value="value"
        :label="$t('search.rule-condition')"
        density="comfortable"
        hide-details
        @update:model-value="setOperator"
      />
      <QueryFilterFieldValueInput
        v-if="!isNullOperator(field.relationalOperatorValue)"
        :field="field"
        variant="filled"
        :label="$t('search.rule-value')"
        density="comfortable"
        @update:value="field = { ...field, value: $event }"
        @update:values="field = { ...field, values: $event }"
        @update:organizers="setOrganizers"
      />
    </div>
    <v-card-actions class="filter-editor__actions">
      <v-btn
        color="error"
        variant="text"
        :prepend-icon="$globals.icons.delete"
        @click="emit('remove')"
      >
        {{ $t("search.remove-filter") }}
      </v-btn>
      <v-spacer />
      <v-btn
        color="primary"
        variant="flat"
        @click="emit('done')"
      >
        {{ $t("general.done") }}
      </v-btn>
    </v-card-actions>
  </v-card>
</template>

<script setup lang="ts">
import QueryFilterFieldValueInput from "~/components/Domain/QueryFilterFieldValueInput.vue";
import { type Field, type OrganizerBase, useQueryFilterBuilder } from "~/composables/use-query-filter-builder";
import type { RelationalKeyword, RelationalOperator } from "~/lib/api/types/non-generated";

const field = defineModel<Field>("field", { required: true });

const emit = defineEmits<{
  remove: [];
  done: [];
}>();

const { isNullOperator, updateRelationalOperator } = useQueryFilterBuilder();

function setOperator(value: RelationalKeyword | RelationalOperator) {
  const updated = { ...field.value };
  updateRelationalOperator(updated, value);
  field.value = updated;
}

function setOrganizers(organizers: OrganizerBase[]) {
  field.value = {
    ...field.value,
    organizers,
    values: organizers.map(organizer => organizer.id?.toString() || "").filter(id => id),
  };
}
</script>

<style scoped>
.filter-editor__head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 18px 18px 6px;
}

.filter-editor__tile {
  width: 34px;
  height: 34px;
  border-radius: 12px;
}

.filter-editor__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.2rem;
}

.filter-editor__body {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 10px 18px 6px;
}

.filter-editor__body :deep(.v-input__details) {
  display: none;
}

.filter-editor__actions.v-card-actions {
  padding: 10px 14px 14px;
}
</style>
