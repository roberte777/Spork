<template>
  <svg
    class="sp-awning"
    :class="{ 'sp-awning--animate': animate }"
    :viewBox="`0 0 ${viewWidth} ${VIEW_HEIGHT}`"
    preserveAspectRatio="none"
    :style="{ height: `${height}px` }"
    aria-hidden="true"
    focusable="false"
  >
    <path
      v-for="stripe in stripeShapes"
      :key="stripe.x"
      :d="stripe.d"
      :class="stripe.light ? 'sp-awning__light' : 'sp-awning__colour'"
      vector-effect="non-scaling-stroke"
    />
    <rect
      class="sp-awning__rail"
      x="0"
      y="0"
      :width="viewWidth"
      :height="RAIL"
    />
  </svg>
</template>

<script setup lang="ts">
/**
 * A striped café awning with a scalloped edge, for the top of a card or a hero spot.
 * Stripes are the primary colour and cream; it stretches to the width of its container.
 */
const props = withDefaults(defineProps<{
  /** Number of stripes (odd numbers keep both ends coloured) */
  stripes?: number;
  /** Height in px, scallops included */
  height?: number;
  /** Unrolls downward on mount */
  animate?: boolean;
}>(), {
  stripes: 11,
  height: 44,
  animate: true,
});

const STRIPE = 20;
const RAIL = 6;
const VIEW_HEIGHT = 40;
const SCALLOP_DEPTH = 9;

const viewWidth = computed(() => props.stripes * STRIPE);

const stripeShapes = computed(() =>
  Array.from({ length: props.stripes }, (_, i) => {
    const x0 = i * STRIPE;
    const x1 = x0 + STRIPE;
    const bottom = VIEW_HEIGHT - SCALLOP_DEPTH - 1;
    return {
      x: x0,
      light: i % 2 === 1,
      d: `M${x0} 0 H${x1} V${bottom} A${STRIPE / 2} ${SCALLOP_DEPTH} 0 0 1 ${x0} ${bottom} Z`,
    };
  }),
);
</script>

<style scoped>
.sp-awning {
  display: block;
  width: 100%;
  overflow: visible;
  transform-origin: top center;
  filter: drop-shadow(0 3px 2px rgba(var(--sp-shadow-rgb), 0.16));
}

.sp-awning__colour {
  fill: var(--sp-primary);
  stroke: color-mix(in srgb, var(--sp-primary) 80%, var(--sp-ink));
  stroke-width: 1;
}

.sp-awning__light {
  fill: var(--sp-cream);
  stroke: color-mix(in srgb, var(--sp-primary) 45%, transparent);
  stroke-width: 1;
}

.sp-awning__rail {
  fill: color-mix(in srgb, var(--sp-primary) 78%, var(--sp-ink));
}

.sp-awning--animate {
  animation: sp-unroll 760ms var(--sp-ease-pop) 80ms both;
}
</style>
