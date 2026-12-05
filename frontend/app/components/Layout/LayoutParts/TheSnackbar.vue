<template>
  <div>
    <v-snackbar
      v-model="toastAlert.open"
      location="top"
      variant="flat"
      transition="sp-toast"
      class="sp-toast"
      :class="`sp-toast--${toastAlert.color}`"
      :timeout="toastAlert.timeout ?? 2000"
    >
      <div class="sp-toast__row">
        <span class="sp-toast__badge">
          <v-icon
            :icon="icon"
            size="18"
          />
        </span>
        <span class="sp-toast__text">
          <strong v-if="toastAlert.title">{{ toastAlert.title }}</strong>
          {{ toastAlert.text }}
        </span>
      </div>

      <template #actions>
        <v-btn
          variant="text"
          class="sp-toast__action"
          @click="() => {
            toastAlert.action?.onClick();
            toastAlert.open = false
          }"
        >
          {{ toastAlert.action?.message ?? $t('general.close') }}
        </v-btn>
      </template>
    </v-snackbar>
    <v-snackbar
      v-model="toastLoading.open"
      content-class="py-2"
      density="compact"
      location="bottom"
      variant="flat"
      transition="sp-toast"
      class="sp-toast sp-toast--loading"
      :class="`sp-toast--${toastLoading.color}`"
      :timeout="-1"
    >
      <div
        class="d-flex flex-column align-center justify-start"
        @click="toastLoading.open = false"
      >
        <div class="mb-2 mt-0 text-center sp-toast__text">
          {{ toastLoading.text }}
        </div>
        <v-progress-linear
          indeterminate
          class="sp-toast__progress"
        />
      </div>
    </v-snackbar>
  </div>
</template>

<script setup lang="ts">
import { useNuxtApp } from "#app";
import { toastAlert, toastLoading } from "~/composables/use-toast";

const { $globals } = useNuxtApp();
const icon = computed(() => {
  switch (toastAlert.color) {
    case "error":
      return $globals.icons.alertOutline;
    case "success":
      return $globals.icons.checkBold;
    case "info":
      return $globals.icons.informationVariant;
    default:
      return $globals.icons.alertOutline;
  }
});
</script>

<style scoped>
/* Toasts are inverted (espresso in light mode, cream in dark) with a coloured badge for the kind */
.sp-toast :deep(.v-snackbar__wrapper) {
  --sp-toast-accent: var(--sp-info);
  background: var(--sp-ink);
  color: var(--sp-surface);
  border-radius: var(--sp-radius-lg);
  min-width: min(344px, calc(100vw - 24px));
}

.sp-toast--success :deep(.v-snackbar__wrapper) {
  --sp-toast-accent: var(--sp-success);
}

.sp-toast--error :deep(.v-snackbar__wrapper) {
  --sp-toast-accent: var(--sp-error);
}

.sp-toast--warning :deep(.v-snackbar__wrapper) {
  --sp-toast-accent: var(--sp-warning);
}

.sp-toast__row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.sp-toast__badge {
  display: grid;
  place-items: center;
  flex: none;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--sp-toast-accent);
  color: var(--sp-surface);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--sp-toast-accent) 30%, transparent);
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) 120ms both;
}

.sp-toast__text {
  font-weight: 700;
  font-size: 0.9375rem;
  line-height: 1.4;
}

.sp-toast__action {
  color: var(--sp-surface);
}

.sp-toast__progress {
  color: var(--sp-toast-accent);
}
</style>
