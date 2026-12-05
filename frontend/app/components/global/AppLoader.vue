<template>
  <div
    class="sp-loader"
    :class="`sp-loader--${variant}`"
    role="status"
    :aria-label="waitingTextCalculated || $t('general.loading')"
  >
    <div class="sp-loader__cup">
      <BaseDoodle
        name="cup"
        :size="cupSize"
        tint="caramel"
      />
    </div>
    <div
      v-if="$slots.default || (variant !== 'tiny' && variant !== 'small')"
      class="sp-loader__text"
    >
      <slot>
        {{ waitingTextCalculated }}
      </slot>
    </div>
  </div>
</template>

<script setup lang="ts">
const props = defineProps({
  loading: {
    type: Boolean,
    default: true,
  },
  tiny: {
    type: Boolean,
    default: false,
  },
  small: {
    type: Boolean,
    default: false,
  },
  medium: {
    type: Boolean,
    default: true,
  },
  large: {
    type: Boolean,
    default: false,
  },
  waitingText: {
    type: String,
    default: undefined,
  },
});

const variant = computed(() => {
  if (props.tiny) return "tiny";
  if (props.small) return "small";
  if (props.large) return "large";
  return "medium";
});

const cupSize = computed(() => ({ tiny: 26, small: 44, medium: 80, large: 128 })[variant.value]);

const i18n = useI18n();
const waitingTextCalculated = props.waitingText == null ? i18n.t("general.loading") : props.waitingText;
</script>

<style scoped>
.sp-loader {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin: 12px auto;
  color: var(--sp-ink);
  animation: sp-fade-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.sp-loader--tiny {
  margin: 0 auto;
}

.sp-loader__cup {
  animation: sp-bob 2.4s var(--sp-ease-in-out) infinite;
}

.sp-loader__text {
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.5rem;
  line-height: 1.1;
  color: var(--sp-ink-muted);
  transform: rotate(-1.5deg);
}

.sp-loader--large .sp-loader__text {
  font-size: 1.9rem;
}
</style>
