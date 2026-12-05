<template>
  <div
    class="sp-switch-row"
    :class="{ 'sp-switch-row--disabled': disabled }"
  >
    <div class="sp-switch-row__text">
      <label
        :for="inputId"
        class="sp-switch-row__label"
      >
        {{ label }}
      </label>
      <p
        v-if="description"
        :id="`${inputId}-desc`"
        class="sp-switch-row__desc"
      >
        {{ description }}
      </p>
      <div
        v-if="$slots.default"
        class="sp-switch-row__extra"
      >
        <slot />
      </div>
    </div>
    <v-switch
      :id="inputId"
      v-model="model"
      class="sp-switch-row__control"
      :name="name || undefined"
      :disabled="disabled"
      :readonly="readonly"
      :color="color"
      :aria-describedby="description ? `${inputId}-desc` : undefined"
      inset
      hide-details
      density="compact"
    />
  </div>
</template>

<script setup lang="ts">
/**
 * A settings row: the setting's name and a one-line explanation on the left, a switch on the right.
 * The whole label toggles the switch.
 */
const model = defineModel<boolean | null | undefined>({ default: false });

withDefaults(defineProps<{
  label: string;
  description?: string;
  disabled?: boolean;
  readonly?: boolean;
  name?: string;
  color?: string;
}>(), {
  description: "",
  disabled: false,
  readonly: false,
  name: "",
  color: "primary",
});

const inputId = `sp-switch-${useId()}`;
</script>

<style scoped>
.sp-switch-row {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 14px 0;
}

.sp-switch-row + .sp-switch-row {
  border-top: 1px solid var(--sp-line);
}

.sp-switch-row__text {
  flex: 1 1 auto;
  min-width: 0;
}

.sp-switch-row__label {
  display: block;
  font-weight: 700;
  font-size: 1rem;
  line-height: 1.35;
  cursor: pointer;
}

.sp-switch-row__desc {
  margin-top: 3px;
  font-size: 0.875rem;
  line-height: 1.45;
  color: var(--sp-ink-muted);
}

.sp-switch-row__extra {
  margin-top: 6px;
}

.sp-switch-row__control {
  flex: none;
}

.sp-switch-row__control :deep(.v-selection-control) {
  min-height: 44px;
}

.sp-switch-row--disabled .sp-switch-row__label {
  cursor: default;
  color: var(--sp-ink-muted);
}

/*
 * A locked switch still has to read as on or off: on keeps a muted rose track with the thumb on
 * the right, off stays a faded foam track. (Vuetify greys both alike.)
 */
.sp-switch-row__control :deep(.v-selection-control--disabled) {
  opacity: 1;
}

.sp-switch-row__control :deep(.v-selection-control--disabled.v-selection-control--dirty .v-switch__track) {
  background: color-mix(in srgb, var(--sp-primary) 48%, var(--sp-surface));
  border-color: transparent;
  opacity: 1;
}

.sp-switch-row__control :deep(.v-selection-control--disabled:not(.v-selection-control--dirty) .v-switch__track),
.sp-switch-row__control :deep(.v-selection-control--disabled:not(.v-selection-control--dirty) .v-switch__thumb) {
  opacity: 0.55;
}
</style>
