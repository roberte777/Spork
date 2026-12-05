<template>
  <NuxtLink
    :to="link.to"
    class="sp-link-card"
    :class="`sp-link-card--${tint}`"
  >
    <span
      v-if="image"
      class="sp-link-card__art"
      aria-hidden="true"
    >
      <span class="sp-link-card__blob" />
      <img
        :src="image"
        alt=""
        class="sp-link-card__img"
        loading="lazy"
      >
    </span>
    <span
      class="sp-icon-tile sp-link-card__tile"
      :class="tint !== 'blush' ? `sp-icon-tile--${tint}` : undefined"
      aria-hidden="true"
    >
      <v-icon
        :icon="icon || $globals.icons.cog"
        size="22"
      />
    </span>
    <span class="sp-link-card__body">
      <span class="sp-link-card__title">
        <slot name="title" />
      </span>
      <span class="sp-link-card__desc">
        <slot name="default" />
      </span>
    </span>
    <span
      class="sp-link-card__go"
      aria-hidden="true"
    >
      <v-icon
        :icon="$globals.icons.arrowRightBold"
        size="18"
      />
    </span>
  </NuxtLink>
</template>

<script setup lang="ts">
/**
 * A settings destination: the whole card is the link. Desktop shows the illustration, title,
 * one line of description and an arrow; phones get a compact row with an icon tile instead.
 */
interface LinkProp {
  text: string;
  url?: string;
  to: string;
}

type Tint = "blush" | "matcha" | "caramel" | "lavender";

withDefaults(defineProps<{
  link: LinkProp;
  image?: string;
  /** Icon for the compact phone row */
  icon?: string;
  tint?: Tint;
}>(), {
  image: "",
  icon: "",
  tint: "blush",
});
</script>

<style scoped>
.sp-link-card {
  --sp-card-tint: var(--sp-primary-soft);
  position: relative;
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 16px 18px 18px;
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  box-shadow: var(--sp-shadow-sm);
  color: var(--sp-ink);
  text-decoration: none;
  transition:
    transform var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out),
    border-color var(--sp-dur) var(--sp-ease-out);
}

.sp-link-card--matcha {
  --sp-card-tint: var(--sp-secondary-soft);
}

.sp-link-card--caramel {
  --sp-card-tint: var(--sp-caramel-soft);
}

.sp-link-card--lavender {
  --sp-card-tint: var(--sp-info-soft);
}

@media (hover: hover) {
  .sp-link-card:hover {
    transform: translateY(var(--sp-lift)) rotate(var(--sp-tilt));
    box-shadow: var(--sp-shadow-lg);
    border-color: var(--sp-line-strong);
  }

  .sp-link-card:hover .sp-link-card__go {
    transform: translateX(3px);
    background: var(--sp-primary);
    color: rgb(var(--v-theme-on-primary));
  }

  .sp-link-card:hover .sp-link-card__img {
    transform: scale(1.05) rotate(-1deg);
  }
}

.sp-link-card:active {
  transform: scale(calc((1 + var(--sp-press-scale)) / 2));
  transition-timing-function: var(--sp-ease-pop);
}

.sp-link-card__art {
  position: relative;
  display: grid;
  place-items: center;
  height: 92px;
  margin-bottom: 12px;
  border-radius: var(--sp-radius-md);
  background: color-mix(in srgb, var(--sp-card-tint) 45%, transparent);
  overflow: hidden;
}

.sp-link-card__blob {
  position: absolute;
  width: 100px;
  height: 80px;
  border-radius: 46% 54% 52% 48% / 55% 45% 55% 45%;
  background: var(--sp-card-tint);
  transform: rotate(-8deg);
}

.sp-link-card__img {
  position: relative;
  max-width: 130px;
  max-height: 78px;
  transition: transform var(--sp-dur-slow) var(--sp-ease-out);
}

.sp-link-card__tile {
  display: none;
}

.sp-link-card__body {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1 1 auto;
  min-width: 0;
  padding-right: 40px;
}

.sp-link-card__title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.15rem;
  line-height: 1.25;
  letter-spacing: -0.01em;
}

.sp-link-card__desc {
  font-size: 0.9375rem;
  line-height: 1.45;
  color: var(--sp-ink-muted);
}

.sp-link-card__go {
  position: absolute;
  right: 16px;
  bottom: 16px;
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: var(--sp-primary-soft);
  color: var(--sp-primary-ink);
  transition:
    transform var(--sp-dur) var(--sp-ease-pop),
    background-color var(--sp-dur) var(--sp-ease-out),
    color var(--sp-dur) var(--sp-ease-out);
}

.sp-link-card:focus-visible {
  outline: none;
  box-shadow: var(--sp-focus-ring), var(--sp-shadow-sm);
}

/* Phones: a compact row, icon tile on the left */
@media (max-width: 599.98px) {
  .sp-link-card {
    flex-direction: row;
    align-items: center;
    gap: 14px;
    padding: 12px 14px;
    min-height: 72px;
    border-radius: var(--sp-radius-md);
  }

  .sp-link-card__art {
    display: none;
  }

  .sp-link-card__tile {
    display: inline-grid;
  }

  .sp-link-card__body {
    gap: 2px;
    padding-right: 0;
  }

  .sp-link-card__title {
    font-size: 1.05rem;
  }

  .sp-link-card__desc {
    font-size: 0.875rem;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  .sp-link-card__go {
    position: static;
    flex: none;
    width: 30px;
    height: 30px;
    background: transparent;
  }
}
</style>
