<template>
  <span
    class="sp-id"
    :class="{ 'sp-id--full': full }"
  >
    <code
      class="sp-id__code"
      :title="value"
    >{{ shown }}</code>
    <v-btn
      v-if="value"
      variant="text"
      size="small"
      density="comfortable"
      class="sp-id__copy"
      :icon="copied ? $globals.icons.check : $globals.icons.contentCopy"
      :aria-label="$t('general.copy-value', { value })"
      @click.stop="copy(value)"
    />
  </span>
</template>

<script setup lang="ts">
import { useClipboard } from "@vueuse/core";

/**
 * A long identifier (a UUID) shown short in monospace, with a button that copies all of it.
 * It never wraps into a tall cell.
 */
const props = withDefaults(defineProps<{
  value: string;
  /** Characters shown before the ellipsis */
  length?: number;
  /** Show the whole value (it still never wraps; it scrolls sideways if it must) */
  full?: boolean;
}>(), {
  length: 8,
  full: false,
});

const { copy, copied } = useClipboard({ legacy: true });

const shown = computed(() => {
  const v = props.value || "";
  if (props.full || v.length <= props.length + 1) {
    return v;
  }
  return `${v.slice(0, props.length)}…`;
});
</script>

<style scoped>
.sp-id {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  max-width: 100%;
  white-space: nowrap;
  vertical-align: middle;
}

.sp-id__code {
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.8125rem;
  padding: 2px 8px;
  border-radius: var(--sp-radius-xs);
  background: var(--sp-foam);
  color: var(--sp-ink);
  overflow: hidden;
  text-overflow: ellipsis;
  min-width: 0;
}

.sp-id--full .sp-id__code {
  overflow-x: auto;
  text-overflow: clip;
}

.sp-id__copy {
  flex: none;
  color: var(--sp-ink-muted);
}
</style>
