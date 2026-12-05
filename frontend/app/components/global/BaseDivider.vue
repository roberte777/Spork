<template>
  <BaseSquiggle
    class="sp-divider"
    :class="colorClass"
    :width="pixelWidth"
    :thickness="pixelThickness"
  />
</template>

<script setup lang="ts">
/** A short hand-drawn rule, centred, used between a heading and what follows */
const props = defineProps({
  width: {
    type: String,
    default: "100px",
  },
  thickness: {
    type: String,
    default: "2px",
  },
  color: {
    type: String,
    default: "primary",
  },
});

const pixelWidth = computed(() => Number.parseFloat(props.width) || 100);
const pixelThickness = computed(() => Math.max(2.5, Number.parseFloat(props.thickness) || 2));
const colorClass = computed(() => (props.color ? `text-${props.color}` : ""));
</script>

<style scoped>
.sp-divider {
  margin: 4px auto 12px;
}
</style>
