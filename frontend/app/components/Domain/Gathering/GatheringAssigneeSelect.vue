<template>
  <v-select
    v-model="selected"
    :items="choices"
    item-title="title"
    item-value="value"
    :label="$t(GATHERING_LABELS.whoIsMaking)"
    :prepend-inner-icon="$globals.icons.user"
  >
    <template #item="{ props: itemProps, item }">
      <v-list-item
        v-bind="itemProps"
        :subtitle="item.raw.subtitle"
      />
    </template>
  </v-select>
</template>

<script setup lang="ts">
import { GATHERING_LABELS } from "~/composables/use-gatherings";
import type { GatheringAudienceMember } from "~/lib/api/types/household";

const props = withDefaults(defineProps<{
  members?: GatheringAudienceMember[];
}>(), {
  members: () => [],
});

/** A user id, or null for nobody */
const model = defineModel<string | null>({ default: null });

const i18n = useI18n();

// Vuetify treats a null value as "nothing selected", so "nobody" is an empty string inside the select
const NOBODY = "";
const selected = computed({
  get: () => model.value ?? NOBODY,
  set: (value: string) => {
    model.value = value || null;
  },
});

const choices = computed(() => [
  { value: NOBODY, title: i18n.t("gathering.nobody-yet"), subtitle: "" },
  ...props.members.map(member => ({
    value: member.id,
    title: member.fullName || member.username,
    subtitle: member.householdName,
  })),
]);
</script>
