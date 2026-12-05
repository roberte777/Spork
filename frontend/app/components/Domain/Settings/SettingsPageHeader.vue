<template>
  <header class="sp-page-head">
    <div class="sp-page-head__text">
      <span
        v-if="eyebrow"
        class="sp-eyebrow sp-page-head__eyebrow"
      >{{ eyebrow }}</span>
      <h1 class="sp-page-head__title">
        <slot name="title">
          {{ title }}
        </slot>
      </h1>
      <BaseSquiggle
        class="sp-page-head__squiggle"
        :width="96"
      />
      <p
        v-if="$slots.default"
        class="sp-page-head__desc"
      >
        <slot />
      </p>
      <div
        v-if="$slots.actions"
        class="sp-page-head__actions"
      >
        <slot name="actions" />
      </div>
    </div>
    <div
      v-if="$slots.art"
      class="sp-page-head__art sp-page-head__art--custom"
      :class="`sp-page-head__art--${tint}`"
    >
      <span class="sp-page-head__blob" />
      <slot name="art" />
    </div>
    <div
      v-else-if="image || doodle"
      class="sp-page-head__art"
      :class="`sp-page-head__art--${tint}`"
      aria-hidden="true"
    >
      <span class="sp-page-head__blob" />
      <img
        v-if="image"
        :src="image"
        alt=""
        class="sp-page-head__img"
      >
      <BaseDoodle
        v-else-if="doodle"
        :name="doodle"
        :size="76"
        animation="bob"
        class="sp-page-head__doodle"
      />
      <BaseDoodle
        name="sparkle"
        :size="20"
        tint="none"
        animation="twinkle"
        class="sp-page-head__sparkle"
      />
    </div>
  </header>
</template>

<script setup lang="ts">
/**
 * The header for back-office pages (settings, data, admin): eyebrow, title, squiggle and a short
 * description on the left, a small illustration on a soft blob on the right. Shorter than the
 * centred BasePageTitle, so tables and forms start higher up.
 */
import type { DoodleName } from "~/lib/doodles";

withDefaults(defineProps<{
  eyebrow?: string;
  title?: string;
  /** Path of an illustration in /svgs */
  image?: string;
  /** A doodle instead of an illustration */
  doodle?: DoodleName | "";
  tint?: "blush" | "matcha" | "caramel" | "lavender";
}>(), {
  eyebrow: "",
  title: "",
  image: "",
  doodle: "",
  tint: "blush",
});
</script>

<style scoped>
.sp-page-head {
  display: flex;
  align-items: center;
  gap: 24px;
  margin: 16px 0 28px;
}

.sp-page-head__text {
  flex: 1 1 auto;
  min-width: 0;
}

/* The ink shade of rose: stays above 4.5:1 even where the page's blush blob sits behind it */
.sp-page-head__eyebrow {
  margin-bottom: 4px;
  color: var(--sp-primary-ink);
}

.sp-page-head__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: clamp(1.7rem, 1.3rem + 1.4vw, 2.25rem);
  line-height: 1.1;
  letter-spacing: -0.02em;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

.sp-page-head__squiggle {
  margin-top: 2px;
  color: var(--sp-primary);
}

.sp-page-head__desc {
  margin-top: 8px;
  max-width: 62ch;
  font-size: 1rem;
  line-height: 1.55;
  color: var(--sp-ink-muted);
}

.sp-page-head__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}

.sp-page-head__art {
  --sp-blob: var(--sp-primary-soft);
  position: relative;
  isolation: isolate;
  flex: none;
  display: grid;
  place-items: center;
  width: 168px;
  height: 128px;
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.sp-page-head__art--matcha {
  --sp-blob: var(--sp-secondary-soft);
}

.sp-page-head__art--caramel {
  --sp-blob: var(--sp-caramel-soft);
}

.sp-page-head__art--lavender {
  --sp-blob: var(--sp-info-soft);
}

.sp-page-head__blob {
  position: absolute;
  inset: 8% 10% 4% 12%;
  z-index: -1;
  border-radius: 46% 54% 52% 48% / 55% 45% 55% 45%;
  background: var(--sp-blob);
  transform: rotate(-6deg);
}

.sp-page-head__img {
  max-width: 150px;
  max-height: 112px;
}

.sp-page-head__doodle {
  color: var(--sp-ink);
}

.sp-page-head__sparkle {
  position: absolute;
  top: 4px;
  right: 8px;
  color: var(--sp-primary);
}

@media (max-width: 599.98px) {
  .sp-page-head {
    align-items: flex-start;
    gap: 10px;
    margin: 8px 0 22px;
  }

  .sp-page-head__art {
    width: 88px;
    height: 76px;
    margin-top: 4px;
  }

  .sp-page-head__img {
    max-width: 84px;
    max-height: 64px;
  }

  .sp-page-head__doodle {
    width: 52px;
    height: 52px;
  }

  .sp-page-head__sparkle {
    top: -2px;
    right: 0;
  }

  .sp-page-head__desc {
    font-size: 0.9375rem;
  }
}
</style>
