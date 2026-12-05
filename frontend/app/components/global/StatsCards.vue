<template>
  <v-card
    :min-width="minWidth"
    :to="to"
    class="sp-stat"
  >
    <div class="sp-stat__row">
      <span class="sp-icon-tile sp-stat__icon">
        <v-icon
          size="22"
          :icon="activeIcon"
        />
      </span>
      <div class="sp-stat__text">
        <span class="sp-stat__value">
          <slot name="value" />
        </span>
        <span class="sp-stat__title">
          <slot name="title" />
        </span>
      </div>
    </div>
  </v-card>
</template>

<script setup lang="ts">
const props = defineProps({
  icon: {
    type: String,
    default: null,
  },
  minWidth: {
    type: String,
    default: "",
  },
  to: {
    type: String,
    default: null,
  },
});

const { $globals } = useNuxtApp();

const activeIcon = computed(() => {
  return props.icon ?? $globals.icons.primary;
});
</script>

<style scoped>
.sp-stat__row {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 18px 14px 14px;
}

.sp-stat__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.sp-stat__value {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.75rem;
  line-height: 1;
  letter-spacing: -0.02em;
}

.sp-stat__title {
  margin-top: 4px;
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--sp-ink-muted);
  white-space: nowrap;
}
</style>
