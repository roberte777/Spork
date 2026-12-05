<template>
  <svg
    class="sp-doodle"
    :class="[`sp-doodle--${animation}`, { 'sp-doodle--draw-in': animation === 'draw' }]"
    :width="size"
    :height="size"
    viewBox="0 0 48 48"
    fill="none"
    stroke="currentColor"
    :stroke-width="strokeWidth"
    stroke-linecap="round"
    stroke-linejoin="round"
    :role="label ? 'img' : undefined"
    :aria-label="label || undefined"
    :aria-hidden="label ? undefined : 'true'"
    focusable="false"
  >
    <path
      v-if="doodle.tint && tintColor"
      class="sp-doodle__tint"
      :d="doodle.tint"
      :style="{ fill: tintColor }"
      stroke="none"
      transform="translate(1.6 1.9)"
    />
    <path
      v-for="(d, i) in doodle.lines"
      :key="`l${i}`"
      class="sp-doodle__line"
      :d="d"
      pathLength="1"
      :style="{ '--i': i }"
    />
    <path
      v-for="(d, i) in doodle.steam || []"
      :key="`s${i}`"
      class="sp-doodle__steam"
      :d="d"
      :style="{ '--i': i }"
    />
    <path
      v-for="(d, i) in doodle.sparkle || []"
      :key="`k${i}`"
      class="sp-doodle__sparkle"
      :d="d"
      :style="{ '--i': i }"
    />
  </svg>
</template>

<script setup lang="ts">
import { DOODLES } from "~/lib/doodles";
import type { Doodle, DoodleName, DoodleTint } from "~/lib/doodles";

type DoodleAnimation = "none" | "bob" | "twinkle" | "wiggle" | "draw";

const props = withDefaults(defineProps<{
  /** Which drawing (see ~/lib/doodles) */
  name: DoodleName;
  /** Rendered width and height in px */
  size?: number | string;
  /** Soft colour behind the lines; defaults to the doodle's own */
  tint?: DoodleTint;
  /** bob: floats gently; twinkle: pulses; wiggle: wiggles on hover; draw: draws itself in once */
  animation?: DoodleAnimation;
  /** Accessible name. Leave empty for decorative doodles (the usual case). */
  label?: string;
}>(), {
  size: 48,
  tint: undefined,
  animation: "none",
  label: "",
});

const doodle = computed<Doodle>(() => DOODLES[props.name]);

const TINTS: Record<DoodleTint, string | null> = {
  blush: "var(--sp-primary-soft)",
  matcha: "var(--sp-secondary-soft)",
  caramel: "var(--sp-caramel-soft)",
  lavender: "var(--sp-info-soft)",
  foam: "var(--sp-foam)",
  none: null,
};

const tintColor = computed(() => TINTS[props.tint ?? doodle.value.defaultTint ?? "none"]);

// Lines stay a similar weight on screen: thicker (in grid units) when drawn small
const strokeWidth = computed(() => {
  const px = Number(props.size) || 48;
  if (px <= 28) return 2.8;
  if (px <= 64) return 2.2;
  return 1.8;
});
</script>

<style scoped>
.sp-doodle {
  display: inline-block;
  flex: none;
  overflow: visible;
  vertical-align: middle;
}

.sp-doodle__steam {
  animation: sp-steam 2.6s var(--sp-ease-in-out) infinite;
  animation-delay: calc(var(--i) * 0.45s);
}

.sp-doodle__sparkle {
  animation: sp-twinkle 2.4s var(--sp-ease-in-out) infinite;
  animation-delay: calc(var(--i) * 0.8s);
  transform-box: fill-box;
  transform-origin: center;
}

.sp-doodle--bob {
  animation: sp-bob 4.4s var(--sp-ease-in-out) infinite;
}

.sp-doodle--twinkle {
  animation: sp-twinkle 3s var(--sp-ease-in-out) infinite;
}

@media (hover: hover) {
  .sp-doodle--wiggle:hover {
    animation: sp-wiggle 520ms var(--sp-ease-out);
  }
}

.sp-doodle--draw-in .sp-doodle__line {
  stroke-dasharray: 1;
  animation: sp-draw 900ms var(--sp-ease-out) both;
  animation-delay: calc(var(--i) * 120ms);
}

.sp-doodle--draw-in .sp-doodle__tint {
  animation: sp-fade-in 600ms var(--sp-ease-out) both;
  animation-delay: 500ms;
}
</style>
