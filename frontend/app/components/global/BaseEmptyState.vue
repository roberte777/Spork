<template>
  <section
    class="sp-empty"
    :class="{ 'sp-empty--compact': compact }"
  >
    <div class="sp-empty__art">
      <span class="sp-empty__blob" :style="{ background: blobColor }" />
      <BaseDoodle
        :name="doodle"
        :size="compact ? 64 : 96"
        :tint="tint"
        animation="bob"
        class="sp-empty__doodle"
      />
      <BaseDoodle
        name="sparkle"
        :size="compact ? 18 : 24"
        tint="none"
        animation="twinkle"
        class="sp-empty__sparkle"
      />
    </div>
    <h2
      v-if="title"
      class="sp-empty__title"
    >
      {{ title }}
    </h2>
    <p
      v-if="message"
      class="sp-empty__message"
    >
      {{ message }}
    </p>
    <div
      v-if="$slots.default"
      class="sp-empty__body"
    >
      <slot />
    </div>
    <div
      v-if="$slots.actions"
      class="sp-empty__actions"
    >
      <slot name="actions" />
    </div>
  </section>
</template>

<script setup lang="ts">
/**
 * An empty state: a floating doodle, a short handwritten line and an optional action.
 *
 *   <BaseEmptyState doodle="calendar" :message="$t('meal-plan.nothing-planned-yet')">
 *     <template #actions><BaseButton create @click="add" /></template>
 *   </BaseEmptyState>
 */
import type { DoodleName, DoodleTint } from "~/lib/doodles";

const props = withDefaults(defineProps<{
  doodle?: DoodleName;
  tint?: DoodleTint;
  /** Optional heading, in the display face */
  title?: string;
  /** The handwritten line. Keep it short. */
  message?: string;
  /** Smaller version for use inside cards and lists */
  compact?: boolean;
}>(), {
  doodle: "cup",
  tint: undefined,
  title: "",
  message: "",
  compact: false,
});

const blobColor = computed(() => {
  switch (props.tint) {
    case "matcha": return "var(--sp-secondary-soft)";
    case "caramel": return "var(--sp-caramel-soft)";
    case "lavender": return "var(--sp-info-soft)";
    case "foam": return "var(--sp-foam)";
    default: return "var(--sp-primary-soft)";
  }
});
</script>

<style scoped>
.sp-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 40px 16px;
  color: var(--sp-ink);
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

.sp-empty--compact {
  padding: 20px 12px;
}

.sp-empty__art {
  position: relative;
  display: grid;
  place-items: center;
  width: 140px;
  height: 124px;
  margin-bottom: 8px;
}

.sp-empty--compact .sp-empty__art {
  width: 96px;
  height: 84px;
}

.sp-empty__blob {
  position: absolute;
  inset: 10% 8% 6% 10%;
  border-radius: 46% 54% 52% 48% / 55% 45% 55% 45%;
  opacity: 0.7;
  transform: rotate(-8deg);
}

.sp-empty__doodle {
  position: relative;
  color: var(--sp-ink);
}

.sp-empty__sparkle {
  position: absolute;
  top: 6%;
  right: 10%;
  color: var(--sp-primary);
}

.sp-empty__title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.5rem;
  line-height: 1.2;
  margin: 0 0 4px;
}

.sp-empty--compact .sp-empty__title {
  font-size: 1.2rem;
}

.sp-empty__message {
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.6rem;
  line-height: 1.15;
  color: var(--sp-ink-muted);
  max-width: 28ch;
  transform: rotate(-1.5deg);
}

.sp-empty--compact .sp-empty__message {
  font-size: 1.35rem;
}

.sp-empty__body {
  margin-top: 8px;
  max-width: 46ch;
  color: var(--sp-ink-muted);
  font-size: 0.9375rem;
}

.sp-empty__actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-top: 20px;
}
</style>
