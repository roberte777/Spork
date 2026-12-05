<template>
  <component
    :is="$vuetify.display.xs ? VBottomSheet : VMenu"
    v-model="open"
    :close-on-content-click="false"
    location="bottom start"
  >
    <template #activator="{ props: activatorProps }">
      <v-chip
        v-bind="activatorProps"
        class="sp-sticker filter-chip"
        :class="[tintClass, { 'filter-chip--incomplete': !isValid }]"
        closable
        close-label="search.remove-filter"
        @click:close="emit('remove')"
      >
        <span class="filter-chip__label">{{ field.label }}</span>
        <span class="filter-chip__op">{{ field.relationalOperatorValue.label }}</span>
        <span class="filter-chip__value">{{ valueText }}</span>
      </v-chip>
    </template>
    <QueryFilterChipEditor
      v-model:field="field"
      @remove="emit('remove')"
      @done="open = false"
    />
  </component>
</template>

<script setup lang="ts">
import { VBottomSheet, VMenu } from "vuetify/components";
import QueryFilterChipEditor from "~/components/Domain/QueryFilterChipEditor.vue";
import { type Field, useQueryFilterBuilder } from "~/composables/use-query-filter-builder";
import { stickerTint } from "~/lib/recipe/sticker-tint";

const MAX_NAMES = 2;

const field = defineModel<Field>("field", { required: true });
const open = defineModel<boolean>("open", { default: false });

const emit = defineEmits<{
  remove: [];
}>();

const { buildQueryFilterString, formatFieldValue, isNullOperator, isOrganizerType } = useQueryFilterBuilder();

const isValid = computed(() => !!buildQueryFilterString([field.value], false));

// An organizer filter takes the colour its sticker has on the recipe cards, so "Winter" stays lavender
const tintClass = computed(() => {
  if (!isOrganizerType(field.value.type)) {
    return "sp-sticker--foam";
  }
  const first = field.value.organizers[0];
  const tint = stickerTint(first?.fullName || first?.name || field.value.label);
  return tint === "blush" ? "" : `sp-sticker--${tint}`;
});

const valueText = computed(() => {
  if (isNullOperator(field.value.relationalOperatorValue)) {
    return "";
  }

  if (isOrganizerType(field.value.type) || field.value.fieldChoices?.length) {
    const names = isOrganizerType(field.value.type)
      ? field.value.organizers.map(organizer => organizer.fullName || organizer.name)
      : field.value.values.map(value => field.value.fieldChoices?.find(choice => choice.value === value)?.label ?? String(value));

    if (!names.length) {
      return "…";
    }

    const shown = names.slice(0, MAX_NAMES).join(", ");
    return names.length > MAX_NAMES ? `${shown} +${names.length - MAX_NAMES}` : shown;
  }

  if (field.value.value === "" || field.value.value === null || field.value.value === undefined) {
    return "…";
  }

  return formatFieldValue(field.value, String(field.value.value));
});
</script>

<style scoped>
/* Long chips shrink to fit their row and cut off the text, so the close button stays visible */
.filter-chip {
  max-width: 100%;
}

.filter-chip :deep(.v-chip__content) {
  display: block;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.filter-chip.v-chip {
  min-height: 34px;
  padding-inline: 14px 8px;
  cursor: pointer;
}

.filter-chip__label {
  font-weight: 800;
}

.filter-chip__op {
  margin-inline: 0.3em;
  font-weight: 600;
  opacity: 0.75;
}

.filter-chip__value {
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 16em;
}

/* Not filled in yet: a dashed outline, like a sticker waiting to be stuck down */
.filter-chip--incomplete.v-chip {
  background: transparent;
  box-shadow: none;
  outline: 1.5px dashed color-mix(in srgb, currentColor 45%, transparent);
  outline-offset: -1.5px;
}

.filter-chip :deep(.v-chip__close) {
  margin-inline-start: 6px;
  opacity: 0.8;
}
</style>
