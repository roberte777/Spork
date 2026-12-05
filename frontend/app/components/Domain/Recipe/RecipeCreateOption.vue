<template>
  <v-switch
    v-model="model"
    class="sp-copt"
    color="primary"
    inset
    hide-details
    density="comfortable"
    :disabled="disabled"
  >
    <template #label>
      <span class="sp-copt__text">
        <span class="sp-copt__label">{{ label }}</span>
        <span
          v-if="hint"
          class="sp-copt__hint"
        >{{ hint }}</span>
      </span>
    </template>
  </v-switch>
</template>

<script setup lang="ts">
/** One import option: a switch with its label and a one-line hint underneath */
defineProps<{
  label: string;
  hint?: string;
  disabled?: boolean;
}>();

const model = defineModel<boolean>({ default: false });
</script>

<style scoped>
.sp-copt :deep(.v-selection-control) {
  min-height: 56px;
  align-items: center;
}

.sp-copt__text {
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: 6px 0 6px 6px;
}

.sp-copt__label {
  font-weight: 700;
  line-height: 1.3;
  color: var(--sp-ink);
}

.sp-copt__hint {
  font-size: 0.8125rem;
  font-weight: 500;
  line-height: 1.35;
  color: var(--sp-ink-muted);
}
</style>
