<template>
  <v-card
    height="100%"
    :loading="loading"
    class="sp-dialog"
  >
    <template #loader="{ isActive }">
      <v-progress-linear
        :active="isActive"
        indeterminate
      />
    </template>
    <div class="sp-dialog__head">
      <span
        v-if="icon"
        class="sp-icon-tile sp-dialog__icon"
        :style="tileStyle"
      >
        <v-icon
          :icon="icon"
          size="22"
        />
      </span>
      <h2 class="sp-dialog__title">
        {{ title }}
      </h2>
      <v-btn
        :icon="$globals.icons.close"
        variant="text"
        size="small"
        class="sp-dialog__close"
        :aria-label="$t('general.close')"
        @click="emit('cancel')"
      />
    </div>

    <div class="sp-dialog__body">
      <slot />
    </div>

    <v-spacer />
    <v-card-actions
      class="sp-dialog__actions"
      :class="$vuetify.display.xs ? 'pb-4 grid-small' : undefined"
    >
      <slot name="card-actions">
        <v-btn
          variant="text"
          @click="emit('cancel')"
        >
          {{ cancelLabel }}
        </v-btn>
        <v-spacer v-if="!$vuetify.display.xs" />
        <slot name="custom-card-action" />
        <BaseButton
          v-if="canDelete"
          delete
          @click="emit('delete')"
        />
        <BaseButton
          v-if="canConfirm"
          :color="color"
          type="submit"
          :disabled="submitDisabled"
          @click="emit('confirm')"
        >
          <template #icon>
            {{ $globals.icons.check }}
          </template>
          {{ $t("general.confirm") }}
        </BaseButton>
        <BaseButton
          v-if="canSubmit"
          type="submit"
          :disabled="submitDisabled || loading"
          @click="emit('submit')"
        >
          {{ submitLabel }}
          <template
            v-if="submitIcon"
            #icon
          >
            {{ submitIcon }}
          </template>
        </BaseButton>
      </slot>
    </v-card-actions>
  </v-card>
</template>

<script setup lang="ts">
import { useGlobalI18n } from "~/composables/use-global-i18n";

interface DialogProps {
  color?: string;
  title?: string;
  icon?: string | null;
  loading?: boolean;

  // submit
  submitIcon?: string | null;
  submitText?: string;
  submitDisabled?: boolean;

  // cancel
  cancelText?: string;

  // actions
  canDelete?: boolean;
  canConfirm?: boolean;
  canSubmit?: boolean;
}

interface DialogEmits {
  (e: "submit" | "cancel" | "confirm" | "delete"): void;
}

// Using TypeScript interface with withDefaults for props
const props = withDefaults(defineProps<DialogProps>(), {
  color: "primary",
  title: "Modal Title",
  icon: null,
  loading: false,

  // submit
  submitIcon: null,
  submitDisabled: false,

  // actions
  canDelete: false,
  canConfirm: false,
  canSubmit: false,
});
const emit = defineEmits<DialogEmits>();

const i18n = useGlobalI18n();

const submitLabel = computed(() => props.submitText ?? i18n.t("general.create"));

// The header icon sits on a soft tint of the dialog's colour (rose by default, cranberry for deletes)
const BRAND = ["primary", "secondary", "accent", "info", "success", "warning", "error"];
const tileStyle = computed(() => {
  const name = BRAND.includes(props.color) ? props.color : "primary";
  return {
    "--sp-tile-bg": `rgb(var(--v-theme-${name}-soft))`,
    "--sp-tile-ink": `color-mix(in srgb, rgb(var(--v-theme-${name})) var(--sp-ink-mix), var(--sp-ink))`,
  };
});
const cancelLabel = computed(() => props.cancelText ?? i18n.t("general.cancel"));
</script>

<style scoped>
.sp-dialog__head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 18px 12px 12px 22px;
}

.sp-dialog__title {
  flex: 1 1 auto;
  min-width: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.35rem;
  letter-spacing: -0.01em;
  line-height: 1.25;
}

.sp-dialog__close {
  align-self: flex-start;
  color: var(--sp-ink-muted);
}

.sp-dialog__body {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
}

.sp-dialog__actions {
  padding: 12px 18px 16px;
  border-top: 1px dashed var(--sp-line-strong);
}

/* On extra-small displays the dialog is a bottom sheet or fullscreen, so the
   actions stretch evenly across the full width. Larger displays keep the
   default v-card-actions flex row, where the spacer pushes the actions right. */
.grid-small {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(min-content, 1fr);
  padding-bottom: calc(16px + env(safe-area-inset-bottom, 0px)) !important;
}
</style>
