<template>
  <v-layout-item
    position="bottom"
    :size="reservedSpace"
    :order="-1"
    model-value
    class="sp-tabbar-slot d-print-none"
  >
    <nav
      class="sp-tabbar"
      :aria-label="$t('sidebar.main-navigation')"
    >
      <template
        v-for="tab in tabs"
        :key="tab.key"
      >
        <button
          v-if="tab.key === 'create'"
          type="button"
          class="sp-tab sp-tab--create"
          @click="emit('create')"
        >
          <span class="sp-tab__fab">
            <v-icon
              :icon="tab.icon"
              size="28"
            />
          </span>
          <span class="sp-tab__label">{{ tab.title }}</span>
        </button>
        <button
          v-else-if="tab.key === 'more'"
          type="button"
          class="sp-tab"
          :class="{ 'sp-tab--active': moreActive }"
          aria-haspopup="dialog"
          @click="emit('more')"
        >
          <span class="sp-tab__pill">
            <v-icon
              :icon="tab.icon"
              size="24"
              class="sp-tab__icon"
            />
          </span>
          <span class="sp-tab__label">{{ tab.title }}</span>
        </button>
        <NuxtLink
          v-else
          :to="tab.to"
          class="sp-tab"
          :class="{ 'sp-tab--active': activeKey === tab.key }"
          :aria-current="activeKey === tab.key ? 'page' : undefined"
        >
          <span class="sp-tab__pill">
            <v-icon
              :icon="tab.icon"
              size="24"
              class="sp-tab__icon"
            />
          </span>
          <span class="sp-tab__label">{{ tab.title }}</span>
        </NuxtLink>
      </template>
    </nav>
  </v-layout-item>
</template>

<script setup lang="ts">
import { useEventListener } from "@vueuse/core";
import { pathMatches, useTabLinks } from "~/composables/use-app-navigation";

const emit = defineEmits<{ create: []; more: [] }>();

const tabs = useTabLinks();
const route = useRoute();

const activeKey = computed(() => tabs.value.find(tab => pathMatches(route.path, tab.to, tab.match))?.key);
// "More" lights up for any page that isn't one of the tabs
const moreActive = computed(() => !activeKey.value && route.path !== "/");

// Bar height + gap below it + gap above it, plus the phone's home-indicator area
const BAR_SPACE = 64 + 10 + 12;
const safeAreaBottom = ref(0);
const reservedSpace = computed(() => BAR_SPACE + safeAreaBottom.value);

function measureSafeArea() {
  const probe = document.createElement("div");
  probe.style.cssText = "position:fixed;bottom:0;height:0;visibility:hidden;pointer-events:none;padding-bottom:env(safe-area-inset-bottom,0px)";
  document.body.appendChild(probe);
  safeAreaBottom.value = Number.parseFloat(getComputedStyle(probe).paddingBottom) || 0;
  probe.remove();
}

onMounted(measureSafeArea);
useEventListener(window, "resize", measureSafeArea);

// Lets pages keep their own fixed elements clear of the bar
watchEffect(() => {
  if (import.meta.client) {
    document.documentElement.style.setProperty("--sp-bottom-inset", `${reservedSpace.value}px`);
  }
});
onBeforeUnmount(() => document.documentElement.style.removeProperty("--sp-bottom-inset"));
</script>

<style scoped>
.sp-tabbar-slot {
  pointer-events: none;
  background: transparent;
}

.sp-tabbar {
  position: absolute;
  /* full width on phones, a centred 520px bar on tablets */
  left: max(10px, calc(50% - 260px));
  right: max(10px, calc(50% - 260px));
  bottom: calc(10px + env(safe-area-inset-bottom, 0px));
  height: 64px;
  display: flex;
  align-items: stretch;
  justify-content: space-around;
  padding: 0 6px;
  border-radius: 26px;
  background: var(--sp-glass);
  -webkit-backdrop-filter: saturate(1.4) blur(16px);
  backdrop-filter: saturate(1.4) blur(16px);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-lg);
  pointer-events: auto;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

.sp-tab {
  flex: 1 1 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  padding: 0;
  border: 0;
  background: none;
  color: var(--sp-ink-muted);
  font: inherit;
  text-decoration: none;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
  transition:
    transform var(--sp-dur-fast) var(--sp-ease-pop),
    color var(--sp-dur) var(--sp-ease-out);
}

.sp-tab:active {
  transform: scale(var(--sp-press-scale));
}

.sp-tab:focus-visible {
  outline: none;
}

.sp-tab:focus-visible .sp-tab__pill,
.sp-tab:focus-visible .sp-tab__fab {
  box-shadow: var(--sp-focus-ring);
}

.sp-tab__pill {
  display: grid;
  place-items: center;
  width: 56px;
  height: 30px;
  border-radius: var(--sp-radius-pill);
  transition: background-color var(--sp-dur) var(--sp-ease-out);
}

.sp-tab__label {
  font-size: 0.8125rem;
  font-weight: 700;
  line-height: 1.1;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sp-tab--active {
  color: var(--sp-primary-ink);
}

.sp-tab--active .sp-tab__pill {
  background: var(--sp-primary-soft);
}

.sp-tab--active .sp-tab__icon {
  color: var(--sp-primary);
  animation: sp-bounce 520ms var(--sp-ease-pop);
}

.sp-tab--active .sp-tab__label {
  font-weight: 800;
}

/* The raised centre button */
.sp-tab--create {
  color: var(--sp-ink);
}

.sp-tab__fab {
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  margin-top: -26px;
  margin-bottom: 1px;
  border-radius: 50%;
  background: var(--sp-primary);
  color: rgb(var(--v-theme-on-primary));
  box-shadow:
    0 0 0 4px var(--sp-bg),
    0 10px 20px -8px color-mix(in srgb, var(--sp-primary) 80%, transparent);
  transform: rotate(-6deg);
  transition: transform var(--sp-dur) var(--sp-ease-pop);
}

.sp-tab--create:hover .sp-tab__fab,
.sp-tab--create:focus-visible .sp-tab__fab {
  transform: rotate(0deg) scale(1.05);
}

.sp-tab--create:active .sp-tab__fab {
  transform: rotate(0deg) scale(0.92);
}
</style>
