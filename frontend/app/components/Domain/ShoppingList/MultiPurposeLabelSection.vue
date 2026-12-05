<template>
  <div class="sl-label-row handle">
    <v-icon
      class="sl-label-row__grip"
      :icon="$globals.icons.arrowUpDown"
      size="20"
    />
    <span
      class="sl-label-row__dot"
      :style="labelColor ? { background: labelColor } : undefined"
      aria-hidden="true"
    />
    <span class="sl-label-row__name">{{ modelValue.label.name }}</span>
  </div>
</template>

<script setup lang="ts">
import type { ShoppingListMultiPurposeLabelOut } from "~/lib/api/types/household";

const props = defineProps<{
  useColor?: boolean;
}>();
const modelValue = defineModel<ShoppingListMultiPurposeLabelOut>({ required: true });

const labelColor = ref<string | undefined>(props.useColor ? modelValue.value.label.color : undefined);
</script>

<style scoped>
.sl-label-row {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 48px;
  margin: 4px 0;
  padding: 0 14px 0 8px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  cursor: grab;
  transition: box-shadow var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .sl-label-row:hover {
    box-shadow: var(--sp-shadow-sm);
  }
}

.sl-label-row__grip {
  color: var(--sp-ink-muted);
}

.sl-label-row__dot {
  flex: none;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: var(--sp-ink-faint);
  box-shadow: inset 0 0 0 1.5px rgba(var(--sp-shadow-rgb), 0.18);
}

.sl-label-row__name {
  font-weight: 700;
}
</style>
