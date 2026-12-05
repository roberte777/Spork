<template>
  <span
    class="sp-logo"
    :class="{ 'sp-logo--wiggle': wiggle }"
    :style="{ width: `${size}px`, height: `${size}px` }"
  >
    <img
      v-if="$appInfo?.brandingLogoUrl"
      :src="$appInfo.brandingLogoUrl"
      :width="size"
      :height="size"
      alt=""
      class="sp-logo__custom"
    >
    <svg
      v-else
      viewBox="0 0 64 64"
      :width="size"
      :height="size"
      aria-hidden="true"
      focusable="false"
    >
      <circle
        cx="32"
        cy="32"
        r="31"
        class="sp-logo__disc"
      />
      <circle
        v-if="size >= 40"
        cx="32"
        cy="32"
        r="26.5"
        class="sp-logo__ring"
      />
      <g transform="rotate(36 32 32)">
        <path
          class="sp-logo__spork"
          d="M32 8.5C38.3 8.5 42.4 13.6 42.4 20C42.4 25.6 39 29.9 35 31.1V52.4C35 54.1 33.7 55.4 32 55.4C30.3 55.4 29 54.1 29 52.4V31.1C25 29.9 21.6 25.6 21.6 20C21.6 13.6 25.7 8.5 32 8.5Z"
        />
        <path
          class="sp-logo__tines"
          d="M28.4 6.5V16.2M35.6 6.5V16.2"
        />
      </g>
    </svg>
  </span>
</template>

<script setup lang="ts">
/** The Spork mark: a cream spork on a rose disc. Replaced by the admin's branding logo when set. */
withDefaults(defineProps<{
  size?: number;
  /** Wiggles when hovered */
  wiggle?: boolean;
}>(), {
  size: 75,
  wiggle: false,
});
</script>

<style scoped>
.sp-logo {
  display: inline-grid;
  place-items: center;
  flex: none;
}

.sp-logo svg,
.sp-logo__custom {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.sp-logo__disc {
  fill: var(--sp-primary);
}

.sp-logo__ring {
  fill: none;
  stroke: rgb(var(--v-theme-on-primary));
  stroke-opacity: 0.45;
  stroke-width: 1.4;
  stroke-dasharray: 2.6 3.4;
  stroke-linecap: round;
}

.sp-logo__spork {
  fill: rgb(var(--v-theme-on-primary));
}

.sp-logo__tines {
  fill: none;
  stroke: var(--sp-primary);
  stroke-width: 2.4;
  stroke-linecap: round;
}

.sp-logo--wiggle {
  transition: transform var(--sp-dur) var(--sp-ease-pop);
}

@media (hover: hover) {
  .sp-logo--wiggle:hover,
  :hover > .sp-logo--wiggle {
    animation: sp-wiggle 600ms var(--sp-ease-out);
  }
}
</style>
