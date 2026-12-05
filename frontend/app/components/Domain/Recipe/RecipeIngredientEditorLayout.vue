<template>
  <div v-if="header" class="d-flex align-center ga-1">
    <slot name="dragHandle" />
    <slot v-if="!$vuetify.display.mdAndDown" name="form" />
    <slot name="contextMenu" />
  </div>
  <slot v-else-if="!$vuetify.display.mdAndDown" name="form" />
  <slot v-if="$vuetify.display.mdAndDown" name="form" />
</template>

<script setup lang="ts">
defineProps<{ header: boolean }>();
</script>
