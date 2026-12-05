<template>
  <span
    class="sp-sticker sp-label-pill"
    :style="{ '--sp-label': label.color || 'var(--sp-ink-muted)' }"
  >
    <span
      class="sp-label-pill__dot"
      aria-hidden="true"
    />
    <span class="sp-label-pill__text">{{ label.name }}</span>
  </span>
</template>

<script setup lang="ts">
/**
 * A shopping label as a sticker: a soft tint of the label's own colour with a dot of the full
 * colour, and text mixed toward ink so it stays readable whatever colour was picked.
 */
defineProps<{
  label: { name: string; color?: string | null };
}>();
</script>

<style scoped>
.sp-label-pill {
  --sp-sticker-bg: color-mix(in srgb, var(--sp-label) 20%, var(--sp-surface));
  --sp-sticker-ink: color-mix(in srgb, var(--sp-label) 38%, var(--sp-ink));
  max-width: 100%;
}

.sp-label-pill__dot {
  flex: none;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--sp-label);
  box-shadow: 0 0 0 1.5px color-mix(in srgb, var(--sp-label) 40%, var(--sp-surface));
}

.sp-label-pill__text {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
