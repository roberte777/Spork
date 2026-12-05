<template>
  <div class="sp-auth">
    <div
      class="sp-auth__column"
      :class="{ 'sp-auth__column--wide': wide }"
    >
      <div
        class="sp-auth__doodles"
        aria-hidden="true"
      >
        <BaseDoodle
          name="cup"
          :size="92"
          animation="bob"
          class="sp-auth__doodle sp-auth__doodle--cup"
        />
        <BaseDoodle
          name="croissant"
          :size="84"
          animation="bob"
          class="sp-auth__doodle sp-auth__doodle--croissant"
        />
        <BaseDoodle
          name="sprig"
          :size="76"
          animation="bob"
          class="sp-auth__doodle sp-auth__doodle--sprig"
        />
        <BaseDoodle
          name="heart"
          :size="56"
          animation="bob"
          class="sp-auth__doodle sp-auth__doodle--heart"
        />
        <BaseDoodle
          name="sparkle"
          :size="40"
          tint="none"
          animation="twinkle"
          class="sp-auth__doodle sp-auth__doodle--sparkle"
        />
        <BaseDoodle
          name="sparkle"
          :size="28"
          tint="none"
          animation="twinkle"
          class="sp-auth__doodle sp-auth__doodle--sparkle-2"
        />
      </div>

      <slot name="above" />

      <section class="sp-auth__card">
        <BaseAwning
          :stripes="wide ? 17 : 11"
          :height="46"
        />
        <div class="sp-auth__badge">
          <AppLogo
            :size="68"
            wiggle
          />
        </div>

        <header class="sp-auth__header">
          <span
            v-if="eyebrow"
            class="sp-auth__eyebrow-row"
          >
            <span class="sp-eyebrow sp-auth__eyebrow">{{ eyebrow }}</span>
            <BaseDoodle
              name="sparkle"
              :size="22"
              tint="none"
              animation="twinkle"
              class="sp-auth__eyebrow-sparkle"
            />
          </span>
          <h1 class="sp-auth__title">
            {{ title }}
          </h1>
          <BaseSquiggle
            :width="92"
            class="sp-auth__squiggle"
          />
          <p
            v-if="subtitle"
            class="sp-auth__subtitle"
          >
            {{ subtitle }}
          </p>
        </header>

        <div class="sp-auth__body">
          <slot />
        </div>
      </section>

      <footer
        v-if="$slots.footer"
        class="sp-auth__footer"
      >
        <slot name="footer" />
      </footer>
    </div>
  </div>
</template>

<script setup lang="ts">
/**
 * The frame for signed-out pages (sign in, register, password reset): a card under a café awning
 * with the logo hung on it, a handwritten welcome and a few doodles around the edges.
 */
withDefaults(defineProps<{
  title: string;
  /** Handwritten line above the title */
  eyebrow?: string;
  subtitle?: string;
  /** Wider card for multi-step forms */
  wide?: boolean;
}>(), {
  eyebrow: "",
  subtitle: "",
  wide: false,
});
</script>

<style scoped>
.sp-auth {
  position: relative;
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding: max(24px, env(safe-area-inset-top)) 16px max(28px, env(safe-area-inset-bottom));
  overflow: hidden;
}

@media (min-width: 600px) {
  .sp-auth {
    align-items: center;
    padding: 48px 24px;
  }
}

.sp-auth__column {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  gap: 18px;
  width: 100%;
  max-width: 440px;
}

.sp-auth__column--wide {
  max-width: 760px;
}

.sp-auth__card {
  position: relative;
  overflow: hidden;
  border-radius: var(--sp-radius-xl);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-lg);
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

/* The logo hangs from the awning like a shop sign */
.sp-auth__badge {
  display: flex;
  justify-content: center;
  margin-top: -14px;
  position: relative;
  z-index: 1;
}

.sp-auth__badge :deep(.sp-logo) {
  border-radius: 50%;
  box-shadow:
    0 0 0 5px var(--sp-surface),
    var(--sp-shadow-md);
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) 260ms both;
}

.sp-auth__header {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 14px 24px 6px;
}

.sp-auth__eyebrow-row {
  position: relative;
  margin-bottom: 2px;
}

.sp-auth__eyebrow {
  font-size: 1.55rem;
}

.sp-auth__eyebrow-sparkle {
  position: absolute;
  top: -10px;
  right: -26px;
  color: var(--sp-accent);
}

.sp-auth__title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 2.1rem;
  letter-spacing: -0.02em;
  line-height: 1.1;
}

.sp-auth__squiggle {
  margin-top: -2px;
  color: var(--sp-primary);
}

.sp-auth__subtitle {
  max-width: 34ch;
  margin-top: 10px;
  color: var(--sp-ink-muted);
  font-size: 0.9375rem;
  line-height: 1.5;
}

.sp-auth__body {
  padding: 14px 24px 24px;
}

@media (max-width: 400px) {
  .sp-auth__body {
    padding: 12px 18px 20px;
  }
}

.sp-auth__footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 4px;
  color: var(--sp-ink-muted);
}

/* Doodles sit just outside the card, only where there's room for them */
.sp-auth__doodles {
  position: absolute;
  inset: 0;
  pointer-events: none;
  color: var(--sp-ink);
  z-index: -1;
}

.sp-auth__doodle {
  position: absolute;
  opacity: 0.9;
}

.sp-auth__doodle--cup {
  left: -170px;
  top: 34%;
  animation-delay: -1.2s;
}

.sp-auth__doodle--croissant {
  right: -170px;
  top: 12%;
  animation-delay: -2.4s;
}

.sp-auth__doodle--sprig {
  left: -130px;
  bottom: 4%;
  animation-delay: -0.6s;
}

.sp-auth__doodle--heart {
  right: -120px;
  bottom: 14%;
  animation-delay: -3s;
}

.sp-auth__doodle--sparkle {
  left: -76px;
  top: 2%;
  color: var(--sp-primary);
}

.sp-auth__doodle--sparkle-2 {
  right: -78px;
  top: 52%;
  color: var(--sp-accent);
  animation-delay: -1.1s;
}

@media (max-width: 959.98px) {
  .sp-auth__doodles {
    display: none;
  }
}

/* The wide card needs a wider screen before the doodles fit beside it */
@media (max-width: 1159.98px) {
  .sp-auth__column--wide .sp-auth__doodles {
    display: none;
  }
}
</style>
