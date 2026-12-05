<template>
  <Transition name="sp-scroll-top">
    <v-btn
      v-if="showButton"
      :icon="$globals.icons.arrowUp"
      class="sp-scroll-top d-print-none"
      :aria-label="$t('general.back-to-top')"
      @click="scrollToTop"
    />
  </Transition>
</template>

<script setup lang="ts">
const showButton = ref(false);
const threshold = 400;

function onScroll() {
  showButton.value = document.documentElement.scrollTop > threshold;
}

function scrollToTop() {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
}

onMounted(() => {
  window.addEventListener("scroll", onScroll, { passive: true });
});

onUnmounted(() => {
  window.removeEventListener("scroll", onScroll);
});
</script>

<style scoped>
/* Sits above the mobile tab bar (--sp-bottom-inset is 0 on desktop) */
.sp-scroll-top.v-btn {
  position: fixed;
  right: 16px;
  bottom: calc(var(--sp-bottom-inset) + 16px);
  z-index: 999;
  background: var(--sp-surface);
  color: var(--sp-primary);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-md);
}

.sp-scroll-top-enter-active {
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.sp-scroll-top-leave-active {
  transition: opacity var(--sp-dur) var(--sp-ease-out);
}

.sp-scroll-top-leave-to {
  opacity: 0;
}
</style>
