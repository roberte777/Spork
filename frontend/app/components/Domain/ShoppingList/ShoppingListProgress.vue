<template>
  <div
    class="sl-progress"
    :class="{ 'sl-progress--done': done }"
  >
    <p
      class="sl-progress__caption sp-hand"
      aria-live="polite"
    >
      {{ $t("shopping-list.progress-in-the-bag", { checked, total }) }}
    </p>
    <div
      class="sl-progress__track"
      role="progressbar"
      :aria-valuemin="0"
      :aria-valuemax="total"
      :aria-valuenow="checked"
      :aria-label="$t('shopping-list.progress-in-the-bag', { checked, total })"
    >
      <span
        class="sl-progress__fill"
        :style="{ transform: `scaleX(${total ? checked / total : 0})` }"
      />
    </div>

    <!-- finishing the list: a short burst of doodles and a handwritten line, then it clears -->
    <div
      v-if="celebrating"
      class="sl-progress__party"
      aria-hidden="true"
    >
      <span
        v-for="(bit, i) in BITS"
        :key="i"
        class="sl-progress__bit"
        :style="{ '--x': `${bit.x}px`, '--y': `${bit.y}px`, '--r': `${bit.r}deg`, '--d': `${i * 40}ms`, 'color': bit.color }"
      >
        <BaseDoodle
          :name="bit.doodle"
          :size="bit.size"
          :tint="bit.tint"
        />
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * How much of the list is in the bag: a slim bar that fills as items are ticked, with a handwritten
 * count. Ticking the last item off sets off a small burst of doodles (skipped under reduced motion),
 * while the page shows its handwritten "all done".
 */
import type { DoodleName, DoodleTint } from "~/lib/doodles";

const props = defineProps<{
  checked: number;
  total: number;
}>();

const done = computed(() => props.total > 0 && props.checked >= props.total);

const BITS: { doodle: DoodleName; size: number; x: number; y: number; r: number; tint: DoodleTint; color: string }[] = [
  { doodle: "sparkle", size: 30, x: -160, y: -30, r: -20, tint: "caramel", color: "var(--sp-accent)" },
  { doodle: "heart", size: 28, x: -104, y: -58, r: -12, tint: "blush", color: "var(--sp-primary)" },
  { doodle: "sparkle", size: 22, x: -44, y: -64, r: 10, tint: "none", color: "var(--sp-primary)" },
  { doodle: "heart", size: 24, x: 30, y: -62, r: 14, tint: "blush", color: "var(--sp-primary)" },
  { doodle: "sparkle", size: 32, x: 98, y: -52, r: 22, tint: "lavender", color: "var(--sp-info)" },
  { doodle: "sprig", size: 30, x: 156, y: -24, r: 30, tint: "matcha", color: "var(--sp-secondary)" },
  { doodle: "sparkle", size: 20, x: 120, y: 34, r: -8, tint: "none", color: "var(--sp-accent)" },
  { doodle: "heart", size: 20, x: -130, y: 30, r: -26, tint: "blush", color: "var(--sp-primary)" },
];

const celebrating = ref(false);
let timer: ReturnType<typeof setTimeout> | null = null;

watch(done, (isDone, wasDone) => {
  if (!isDone || wasDone) return;
  if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
  celebrating.value = true;
  if (timer) clearTimeout(timer);
  timer = setTimeout(() => {
    celebrating.value = false;
  }, 2000);
});

onBeforeUnmount(() => {
  if (timer) clearTimeout(timer);
});
</script>

<style scoped>
.sl-progress {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-width: 420px;
}

.sl-progress__caption {
  margin: 0;
  font-size: 1.4rem;
  line-height: 1.1;
  color: var(--sp-ink-muted);
  transform: rotate(-1.5deg);
  transform-origin: left bottom;
}

.sl-progress--done .sl-progress__caption {
  color: var(--sp-secondary-ink);
}

.sl-progress__track {
  position: relative;
  height: 8px;
  overflow: hidden;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  box-shadow: inset 0 1px 2px rgba(var(--sp-shadow-rgb), 0.08);
}

.sl-progress__fill {
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background: var(--sp-primary);
  transform-origin: left center;
  transition: transform var(--sp-dur-enter) var(--sp-ease-out);
}

.sl-progress--done .sl-progress__fill {
  background: var(--sp-secondary);
}

.sl-progress__party {
  position: absolute;
  left: 50%;
  top: 30px;
  width: 0;
  height: 0;
  pointer-events: none;
  z-index: 4;
}

.sl-progress__bit {
  position: absolute;
  left: -14px;
  top: -14px;
  animation: sl-burst 1600ms var(--sp-ease-out) var(--d) both;
}

@keyframes sl-burst {
  0% {
    opacity: 0;
    transform: translate(0, 0) scale(0.3) rotate(0deg);
  }
  18% {
    opacity: 1;
  }
  55% {
    opacity: 1;
    transform: translate(var(--x), var(--y)) scale(1.1) rotate(var(--r));
  }
  100% {
    opacity: 0;
    transform: translate(calc(var(--x) * 1.08), calc(var(--y) + 18px)) scale(0.9) rotate(var(--r));
  }
}

@media (prefers-reduced-motion: reduce) {
  .sl-progress__party {
    display: none;
  }
}
</style>
