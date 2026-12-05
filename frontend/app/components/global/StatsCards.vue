<template>
  <v-card
    :min-width="minWidth"
    :to="to || undefined"
    class="sp-stat"
  >
    <div class="sp-stat__row">
      <span
        class="sp-icon-tile sp-stat__icon"
        :class="tint && tint !== 'blush' ? `sp-icon-tile--${tint}` : undefined"
      >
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
      <v-icon
        v-if="to"
        class="sp-stat__go"
        size="18"
        :icon="$globals.icons.chevronRight"
        aria-hidden="true"
      />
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
  /** Icon tile colour: blush (default), matcha, caramel, lavender or foam */
  tint: {
    type: String as () => "blush" | "matcha" | "caramel" | "lavender" | "foam" | "",
    default: "",
  },
});

const { $globals } = useNuxtApp();

const activeIcon = computed(() => {
  return props.icon ?? $globals.icons.primary;
});
</script>

<style scoped>
.sp-stat {
  height: 100%;
}

.sp-stat__row {
  display: flex;
  align-items: center;
  gap: 14px;
  height: 100%;
  padding: 14px 14px 14px 14px;
}

.sp-stat__text {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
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
  line-height: 1.25;
  color: var(--sp-ink-muted);
  overflow-wrap: anywhere;
}

.sp-stat__go {
  flex: none;
  color: var(--sp-ink-faint);
  transition:
    transform var(--sp-dur) var(--sp-ease-pop),
    color var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .sp-stat:hover .sp-stat__go {
    transform: translateX(3px);
    color: var(--sp-primary);
  }
}

.sp-stat:hover .sp-stat__icon {
  transform: rotate(3deg) scale(1.06);
}
</style>
