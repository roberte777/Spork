<template>
  <span
    class="rp-check"
    :class="{ 'rp-check--on': modelValue, 'rp-check--large': large }"
  >
    <input
      type="checkbox"
      class="rp-check__input"
      :checked="modelValue"
      :aria-label="label"
      @click.stop
      @change="onChange"
    >
    <svg
      class="rp-check__box"
      viewBox="0 0 24 24"
      aria-hidden="true"
      focusable="false"
    >
      <rect
        class="rp-check__frame"
        x="2.6"
        y="2.4"
        width="18.8"
        height="19"
        rx="6.4"
      />
      <path
        class="rp-check__tick"
        d="M6.4 12.5 C7.9 13.7 9 15 10.2 16.7 C12.3 12.8 14.7 9.7 18 7.1"
        pathLength="1"
      />
    </svg>
  </span>
</template>

<script setup lang="ts">
/**
 * The checklist box for ingredients and tools: a real checkbox (so keyboards and screen readers
 * get the usual control) drawn as a soft square whose tick draws itself in. The input covers a
 * 44px area around the box so it is easy to hit with a thumb.
 */
defineProps<{
  modelValue: boolean;
  label: string;
  large?: boolean;
}>();

const emit = defineEmits<{ "update:modelValue": [value: boolean] }>();

function onChange(event: Event) {
  emit("update:modelValue", (event.target as HTMLInputElement).checked);
}
</script>

<style scoped>
.rp-check {
  --rp-check-size: 24px;
  position: relative;
  display: inline-grid;
  place-items: center;
  flex: none;
  width: var(--rp-check-size);
  height: var(--rp-check-size);
}

.rp-check--large {
  --rp-check-size: 30px;
}

.rp-check__input {
  position: absolute;
  inset: 50% auto auto 50%;
  z-index: 1;
  width: 44px;
  height: 44px;
  margin: -22px 0 0 -22px;
  opacity: 0;
  cursor: pointer;
}

.rp-check__box {
  width: 100%;
  height: 100%;
  overflow: visible;
  pointer-events: none;
  transition: transform var(--sp-dur) var(--sp-ease-pop);
}

.rp-check__frame {
  fill: var(--sp-surface);
  stroke: var(--sp-line-strong);
  stroke-width: 2;
  transition:
    fill var(--sp-dur-fast) var(--sp-ease-out),
    stroke var(--sp-dur-fast) var(--sp-ease-out);
}

@media (hover: hover) {
  .rp-check__input:hover + .rp-check__box .rp-check__frame {
    stroke: var(--sp-secondary);
  }
}

.rp-check__tick {
  fill: none;
  stroke: rgb(var(--v-theme-on-secondary));
  stroke-width: 2.6;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-dasharray: 1;
  stroke-dashoffset: 1;
}

.rp-check--on .rp-check__frame {
  fill: var(--sp-secondary);
  stroke: var(--sp-secondary);
}

.rp-check--on .rp-check__box {
  animation: rp-check-pop var(--sp-dur-slow) var(--sp-ease-pop);
}

.rp-check--on .rp-check__tick {
  animation: sp-draw 320ms var(--sp-ease-out) 60ms both;
}

.rp-check__input:focus-visible + .rp-check__box {
  border-radius: 8px;
  outline: 2.5px solid var(--sp-primary);
  outline-offset: 3px;
}

@keyframes rp-check-pop {
  0% {
    transform: scale(0.82);
  }
  60% {
    transform: scale(1.1);
  }
  100% {
    transform: scale(1);
  }
}

@media (prefers-reduced-motion: reduce) {
  .rp-check--on .rp-check__box {
    animation: none;
  }
}

@media print {
  .rp-check__frame {
    fill: #fff;
    stroke: #000;
  }
}
</style>
