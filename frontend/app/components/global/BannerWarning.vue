<template>
  <v-alert
    variant="tonal"
    type="warning"
    :icon="$globals.icons.alert"
    class="sp-banner-warning"
  >
    <div
      v-if="title"
      class="sp-banner-warning__title"
    >
      {{ title }}
    </div>
    <div v-if="description">
      {{ description }}
    </div>
    <div
      v-if="$slots.default"
      class="py-2"
    >
      <slot />
    </div>
  </v-alert>
</template>

<script setup lang="ts">
defineProps({
  title: {
    type: String,
    required: false,
    default: "",
  },
  description: {
    type: String,
    required: false,
    default: "",
  },
});
</script>

<style scoped>
.sp-banner-warning__title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.0625rem;
  margin-bottom: 2px;
}
</style>
