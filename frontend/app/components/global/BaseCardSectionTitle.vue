<template>
  <v-card
    color="transparent"
    flat
    class="sp-section-title pb-2"
    :class="{
      'mt-8': section,
    }"
  >
    <v-card-title
      :class="`sp-section-title__title sp-section-title__title--${size} pl-0 py-0 d-flex align-center`"
    >
      <slot name="prepend-title" />
      <span
        v-if="icon"
        class="sp-icon-tile sp-section-title__icon"
      >
        <v-icon
          size="20"
          :icon="icon"
        />
      </span>
      {{ title }}
      <slot name="append-title" />
    </v-card-title>
    <v-card-text
      v-if="$slots.default"
      class="pt-2 pl-0 sp-section-title__text"
    >
      <p class="pb-0 mb-0">
        <slot />
      </p>
    </v-card-text>
    <v-divider class="mt-2 mb-3" />
  </v-card>
</template>

<script setup lang="ts">
type Size = "large" | "medium" | "small";

defineProps({
  title: {
    type: String,
    required: true,
  },
  size: {
    type: String as () => Size,
    default: "large",
  },
  icon: {
    type: String,
    default: "",
  },
  section: {
    type: Boolean,
    default: false,
  },
});
</script>

<style scoped>
.sp-section-title.v-card {
  border: 0;
  box-shadow: none;
  border-radius: 0;
  overflow: visible;
}

.sp-section-title__title {
  gap: 10px;
  white-space: normal;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  letter-spacing: -0.01em;
  line-height: 1.25;
}

.sp-section-title__title--large {
  font-size: 1.45rem;
}

.sp-section-title__title--medium {
  font-size: 1.2rem;
}

.sp-section-title__title--small {
  font-size: 1.05rem;
}

.sp-section-title__icon {
  width: 34px;
  height: 34px;
  border-radius: 12px;
}

.sp-section-title__text {
  color: var(--sp-ink-muted);
  font-size: 0.9375rem;
}
</style>
