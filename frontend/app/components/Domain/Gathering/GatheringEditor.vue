<template>
  <div class="gt-editor">
    <v-text-field
      v-model="model.name"
      :label="$t('gathering.name')"
      :placeholder="$t('gathering.name-placeholder')"
      :rules="[validators.required]"
      autofocus
    />
    <div class="gt-editor__when">
      <v-text-field
        v-model="model.date"
        type="date"
        :label="$t('gathering.date')"
        :rules="[validators.required]"
      />
      <v-text-field
        v-model="model.startTime"
        type="time"
        clearable
        :label="$t('gathering.start-time')"
      />
    </div>
    <v-text-field
      v-model="model.location"
      clearable
      :label="$t('gathering.location')"
    />
    <v-textarea
      v-model="model.description"
      rows="2"
      auto-grow
      :label="$t('gathering.description')"
    />

    <fieldset class="gt-editor__audience">
      <legend class="gt-editor__legend">
        {{ $t("gathering.audience") }}
      </legend>
      <v-radio-group
        v-model="model.audience"
        hide-details
      >
        <v-radio value="household">
          <template #label>
            <span class="gt-editor__choice">
              <span class="gt-editor__choice-title">{{ $t("gathering.audience-household") }}</span>
              <span class="gt-editor__choice-hint">{{ $t("gathering.audience-household-hint", { household: householdName }) }}</span>
            </span>
          </template>
        </v-radio>
        <v-radio value="group">
          <template #label>
            <span class="gt-editor__choice">
              <span class="gt-editor__choice-title">{{ $t("gathering.audience-group") }}</span>
              <span class="gt-editor__choice-hint">{{ $t("gathering.audience-group-hint") }}</span>
            </span>
          </template>
        </v-radio>
      </v-radio-group>
    </fieldset>

    <v-alert
      v-if="model.audience === 'household' && narrowingCount > 0"
      type="warning"
      class="mt-4"
      :text="$t('gathering.narrowing-warning', narrowingCount)"
    />
  </div>
</template>

<script setup lang="ts">
import type { GatheringDraft } from "~/composables/use-gatherings";
import { validators } from "~/composables/use-validators";

withDefaults(defineProps<{
  /** Name of the household that owns the gathering */
  householdName?: string;
  /** Items assigned to people outside the owning household, unassigned if the audience becomes the household */
  narrowingCount?: number;
}>(), {
  householdName: "",
  narrowingCount: 0,
});

const model = defineModel<GatheringDraft>({ required: true });
</script>

<style scoped>
.gt-editor__when {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 180px), 1fr));
  gap: 0 16px;
}

.gt-editor__audience {
  border: 0;
  margin: 4px 0 0;
  padding: 0;
}

.gt-editor__legend {
  margin-bottom: 4px;
  font-weight: 700;
  color: var(--sp-ink);
}

.gt-editor__choice {
  display: flex;
  flex-direction: column;
  padding: 6px 0;
}

.gt-editor__choice-title {
  font-weight: 700;
  color: var(--sp-ink);
}

.gt-editor__choice-hint {
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}
</style>
