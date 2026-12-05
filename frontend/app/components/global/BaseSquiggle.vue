<template>
  <svg
    class="sp-squiggle"
    :class="{ 'sp-squiggle--animate': animate }"
    :width="width"
    :height="height"
    :viewBox="`0 0 ${width} 14`"
    preserveAspectRatio="none"
    fill="none"
    aria-hidden="true"
    focusable="false"
  >
    <path
      :d="path"
      stroke="currentColor"
      :stroke-width="thickness"
      stroke-linecap="round"
      stroke-linejoin="round"
      pathLength="1"
    />
  </svg>
</template>

<script setup lang="ts">
/**
 * The hand-drawn wavy underline that sits under page titles. It draws itself in on mount.
 * Colour comes from currentColor (it's rose inside BasePageTitle).
 */
const props = withDefaults(defineProps<{
  width?: number;
  thickness?: number;
  animate?: boolean;
}>(), {
  width: 132,
  thickness: 3,
  animate: true,
});

const height = 14;

// Waves of slightly uneven size and height, so it reads as drawn by hand
const path = computed(() => {
  const w = props.width;
  const amplitudes = [4.2, 3.4, 4.6, 3.8, 4.4, 3.2];
  const step = 15;
  let x = 3;
  let d = `M${x} 7.5`;
  let i = 0;
  while (x + step < w - 3) {
    const a = amplitudes[i % amplitudes.length]!;
    const dir = i % 2 === 0 ? -1 : 1;
    d += ` Q${(x + step / 2).toFixed(1)} ${(7.5 + dir * a * 1.6).toFixed(1)} ${(x + step).toFixed(1)} 7.5`;
    x += step;
    i++;
  }
  d += ` Q${((x + w - 3) / 2).toFixed(1)} ${(7.5 + (i % 2 === 0 ? -3 : 3)).toFixed(1)} ${(w - 3).toFixed(1)} 6.5`;
  return d;
});
</script>

<style scoped>
.sp-squiggle {
  display: block;
  overflow: visible;
}

.sp-squiggle--animate path {
  stroke-dasharray: 1;
  animation: sp-draw 900ms var(--sp-ease-out) 180ms both;
}
</style>
