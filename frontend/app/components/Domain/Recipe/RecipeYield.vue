<template>
  <!-- A stat tile; sits inside RecipeTimeCard's list, which owns the tile styles -->
  <li
    v-if="yieldDisplay"
    class="recipe-stat"
    style="--i: 3"
  >
    <div class="recipe-stat__inner">
      <span class="recipe-stat__tile sp-icon-tile sp-icon-tile--lavender">
        <v-icon
          :icon="$globals.icons.bread"
          size="20"
        />
      </span>
      <span class="recipe-stat__text">
        <span class="recipe-stat__label">{{ $t("recipe.yield") }}</span>
        <SafeInlineHtml
          class="recipe-stat__value"
          :html="yieldDisplay"
        />
      </span>
    </div>
  </li>
</template>

<script setup lang="ts">
import { useScaledAmount } from "~/composables/recipes/use-scaled-amount";

interface Props {
  yieldQuantity?: number;
  yieldText?: string | null;
  scale?: number;
  color?: string;
}
const props = withDefaults(defineProps<Props>(), {
  yieldQuantity: 0,
  yieldText: "",
  scale: 1,
  color: "accent custom-transparent",
});

const yieldDisplay = computed<string>(() => {
  const components: string[] = [];

  const { scaledAmountDisplay } = useScaledAmount(props.yieldQuantity, props.scale);
  if (scaledAmountDisplay) {
    components.push(scaledAmountDisplay);
  }

  const text = props.yieldText;
  if (text) {
    components.push(text);
  }

  return components.join(" ");
});
</script>
