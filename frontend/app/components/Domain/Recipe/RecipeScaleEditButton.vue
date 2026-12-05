<template>
  <div
    v-if="yieldDisplay"
    class="rp-serves"
  >
    <div
      class="rp-serves__stepper"
      :class="{ 'rp-serves__stepper--static': !canEditScale }"
      role="group"
      :aria-label="$t('recipe.servings')"
    >
      <v-btn
        v-if="canEditScale"
        class="rp-serves__step"
        icon
        variant="flat"
        :disabled="disableDecrement"
        :aria-label="$t('recipe.decrease-scale-label')"
        @click="recalculateScale(yieldQuantity - 1)"
      >
        <v-icon
          :icon="$globals.icons.minus"
          size="20"
        />
      </v-btn>
      <v-menu
        v-model="menu"
        :disabled="!canEditScale"
        location="bottom center"
        offset="8"
        :close-on-content-click="false"
      >
        <template #activator="{ props: activatorProps }">
          <button
            type="button"
            class="rp-serves__value"
            :disabled="!canEditScale"
            :aria-label="canEditScale ? `${yieldPlain}. ${$t('recipe-page.set-servings')}` : undefined"
            v-bind="activatorProps"
          >
            <v-icon
              v-if="!canEditScale"
              :icon="$globals.icons.silverwareForkKnife"
              size="18"
              class="rp-serves__icon"
            />
            <SafeInlineHtml
              :key="yieldDisplay"
              class="rp-serves__text"
              :html="yieldDisplay"
            />
          </button>
        </template>
        <v-card
          min-width="260"
          class="rp-serves__menu"
        >
          <v-card-title class="rp-serves__menu-title">
            {{ $t("recipe.servings") }}
          </v-card-title>
          <v-card-text class="pt-2">
            <div class="d-flex align-center ga-2">
              <v-number-input
                :model-value="yieldQuantity"
                :precision="null"
                :min="0"
                :label="$t('recipe.servings')"
                control-variant="hidden"
                hide-details
                autofocus
                @update:model-value="recalculateScale($event || 0)"
              />
              <v-btn
                variant="tonal"
                :prepend-icon="$globals.icons.undo"
                :disabled="scale === 1"
                @click="scale = 1"
              >
                {{ $t("recipe.reset-servings-count") }}
              </v-btn>
            </div>
          </v-card-text>
        </v-card>
      </v-menu>
      <v-btn
        v-if="canEditScale"
        class="rp-serves__step"
        icon
        variant="flat"
        :aria-label="$t('recipe.increase-scale-label')"
        @click="recalculateScale(yieldQuantity + 1)"
      >
        <v-icon
          :icon="$globals.icons.createAlt"
          size="20"
        />
      </v-btn>
    </div>
    <Transition name="rp-serves-reset">
      <v-btn
        v-if="canEditScale && scale !== 1"
        class="rp-serves__reset"
        variant="text"
        size="small"
        :prepend-icon="$globals.icons.undo"
        @click="scale = 1"
      >
        {{ $t("recipe-page.back-to-servings", { amount: originalDisplay }) }}
      </v-btn>
    </Transition>
  </div>
</template>

<script setup lang="ts">
import { calculateScaleFromYield, useScaledAmount } from "~/composables/recipes/use-scaled-amount";

interface Props {
  recipeServings?: number;
  editScale?: boolean;
}
const props = withDefaults(defineProps<Props>(), {
  recipeServings: 0,
  editScale: false,
});

const scale = defineModel<number>({ required: true });

const i18n = useI18n();
const menu = ref<boolean>(false);
const canEditScale = computed(() => props.editScale && props.recipeServings > 0);

function recalculateScale(newYield: number) {
  const newScale = calculateScaleFromYield(newYield, props.recipeServings);
  if (newScale !== null) {
    scale.value = newScale;
  }
}

const recipeYieldAmount = computed(() => {
  return useScaledAmount(props.recipeServings, scale.value);
});
const yieldQuantity = computed(() => recipeYieldAmount.value.scaledAmount);
const yieldDisplay = computed(() => {
  return yieldQuantity.value
    ? i18n.t(
      "recipe.serves-amount", { amount: recipeYieldAmount.value.scaledAmountDisplay },
    ) as string
    : "";
});

// The same text without the fraction markup, for the accessible name
const yieldPlain = computed(() => yieldDisplay.value.replace(/<[^>]+>/g, ""));

const originalDisplay = computed(() => useScaledAmount(props.recipeServings, 1).scaledAmountDisplay);

const disableDecrement = computed(() => {
  return yieldQuantity.value <= 1;
});
</script>

<style scoped>
.rp-serves {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 8px;
}

.rp-serves__stepper {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 4px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  box-shadow: inset 0 1px 2px rgba(var(--sp-shadow-rgb), 0.06);
}

.rp-serves__stepper--static {
  padding: 0;
  background: none;
  box-shadow: none;
}

.rp-serves__step.v-btn {
  width: 40px;
  height: 40px;
  background: var(--sp-surface);
  color: var(--sp-ink);
  box-shadow: var(--sp-shadow-xs);
}

/* the tap area reaches 44px past the drawn circle */
.rp-serves__step.v-btn::after {
  content: "";
  position: absolute;
  inset: -2px;
}

.rp-serves__value {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 40px;
  padding: 0 12px;
  border: 0;
  border-radius: var(--sp-radius-pill);
  background: none;
  color: var(--sp-ink);
  font: inherit;
  font-weight: 800;
  font-size: 1rem;
  white-space: nowrap;
  cursor: pointer;
  transition: background-color var(--sp-dur-fast) var(--sp-ease-out);
}

.rp-serves__value:disabled {
  cursor: default;
}

@media (hover: hover) {
  .rp-serves__value:not(:disabled):hover {
    background: color-mix(in srgb, var(--sp-surface) 70%, transparent);
  }
}

.rp-serves__stepper--static .rp-serves__value {
  padding-left: 2px;
}

.rp-serves__icon {
  color: var(--sp-primary);
}

/* The number bounces a little each time it changes */
.rp-serves__text {
  display: inline-block;
  animation: sp-pop-in var(--sp-dur) var(--sp-ease-out);
}

.rp-serves__reset.v-btn {
  color: var(--sp-primary-ink);
  font-weight: 800;
}

.rp-serves-reset-enter-active,
.rp-serves-reset-leave-active {
  transition:
    opacity var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur) var(--sp-ease-pop);
}

.rp-serves-reset-enter-from,
.rp-serves-reset-leave-to {
  opacity: 0;
  transform: translateX(-6px) scale(0.92);
}

@media (max-width: 599.98px) {
  .rp-serves__value {
    padding: 0 8px;
  }
}

.rp-serves__menu-title {
  padding-bottom: 0;
}
</style>
