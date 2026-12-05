<template>
  <div
    class="sp-strength"
    :class="`sp-strength--${level}`"
  >
    <div class="sp-strength__head">
      <span class="sp-strength__label">{{ $t("user.password-strength-label") }}</span>
      <span class="sp-strength__word">
        <v-icon
          size="16"
          :icon="level >= 3 ? $globals.icons.checkboxMarkedCircle : level === 0 ? $globals.icons.alertCircle : $globals.icons.informationOutline"
        />
        {{ empty ? "—" : pwStrength.strength.value }}
      </span>
    </div>
    <div
      class="sp-strength__meter"
      role="meter"
      :aria-valuenow="Math.round(pwStrength.score.value)"
      aria-valuemin="0"
      aria-valuemax="100"
      :aria-valuetext="empty ? undefined : pwStrength.strength.value"
      :aria-label="$t('user.password-strength', { strength: empty ? '' : pwStrength.strength.value })"
    >
      <span
        v-for="n in 4"
        :key="n"
        class="sp-strength__bar"
        :class="{ 'sp-strength__bar--on': !empty && n <= level + 1 }"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { usePasswordStrength } from "~/composables/use-passwords";

/**
 * Password strength as four segments that fill and change colour, plus the strength in words,
 * so it doesn't rely on colour alone.
 */
const modelValue = defineModel<string>({ default: "" });
const i18n = useI18n();

const pwStrength = usePasswordStrength(modelValue, i18n);

const empty = computed(() => !modelValue.value);

// 0 weak, 1 good, 2 strong, 3 very strong (the same thresholds the composable uses)
const level = computed(() => {
  const score = pwStrength.score.value;
  if (score < 50) return 0;
  if (score < 80) return 1;
  if (score < 100) return 2;
  return 3;
});
</script>

<style scoped>
.sp-strength {
  --sp-strength: var(--sp-error);
  margin: 4px 0 8px;
}

.sp-strength--1 {
  --sp-strength: var(--sp-warning);
}

.sp-strength--2 {
  --sp-strength: var(--sp-info);
}

.sp-strength--3 {
  --sp-strength: var(--sp-success);
}

.sp-strength__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 6px;
}

.sp-strength__label {
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--sp-ink-muted);
}

.sp-strength__word {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.875rem;
  font-weight: 800;
  color: color-mix(in srgb, var(--sp-strength) var(--sp-ink-mix), var(--sp-ink));
}

.sp-strength__meter {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
}

.sp-strength__bar {
  height: 8px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  box-shadow: inset 0 0 0 1px var(--sp-line);
  transform-origin: left center;
  transition: background-color var(--sp-dur) var(--sp-ease-out);
}

.sp-strength__bar--on {
  background: var(--sp-strength);
  box-shadow: none;
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out);
}
</style>
