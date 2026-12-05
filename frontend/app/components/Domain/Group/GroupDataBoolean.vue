<template>
  <span
    class="sp-bool"
    :class="value ? 'sp-bool--yes' : 'sp-bool--no'"
  >
    <v-icon
      size="18"
      :icon="value ? $globals.icons.checkboxMarkedCircle : $globals.icons.minusCircle"
    />
    {{ value ? $t("general.yes") : $t("general.no") }}
  </span>
</template>

<script setup lang="ts">
/** A yes/no table value: an icon and the word, so it never relies on colour alone. */
defineProps<{
  value?: boolean | null;
}>();
</script>

<style scoped>
.sp-bool {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-weight: 700;
  font-size: 0.875rem;
  white-space: nowrap;
}

.sp-bool--yes {
  color: color-mix(in srgb, var(--sp-success) var(--sp-ink-mix), var(--sp-ink));
}

.sp-bool--no {
  color: var(--sp-ink-muted);
}
</style>
