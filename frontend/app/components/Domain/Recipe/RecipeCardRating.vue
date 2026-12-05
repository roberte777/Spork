<template>
  <div
    class="rating-display"
    :class="{ 'rating-display--average': showGroupAverage }"
    role="img"
    :aria-label="ariaLabel"
  >
    <span
      v-for="(star, index) in ratingDisplay"
      :key="index"
      class="star"
      :class="`star--${star}`"
    >
      <svg
        viewBox="0 0 24 24"
        aria-hidden="true"
        focusable="false"
      >
        <defs v-if="star === 'half'">
          <clipPath :id="`${uid}-half`">
            <rect
              x="0"
              y="0"
              width="12"
              height="24"
            />
          </clipPath>
        </defs>
        <path
          class="star__outline"
          :d="STAR_PATH"
        />
        <path
          v-if="star !== 'empty'"
          class="star__fill"
          :d="STAR_PATH"
          :clip-path="star === 'half' ? `url(#${uid}-half)` : undefined"
        />
      </svg>
    </span>
  </div>
</template>

<script setup lang="ts">
import { useUserSelfRatings } from "~/composables/use-users";

type Star = "full" | "half" | "empty";

// A soft, slightly rounded five-point star
const STAR_PATH = "M12 2.8l2.6 5.6 6.1.7c.6.1.8.8.4 1.2l-4.5 4.2 1.2 6c.1.6-.5 1-1 .7L12 18.2l-5.4 3c-.5.3-1.1-.1-1-.7l1.2-6-4.5-4.2c-.4-.4-.2-1.1.4-1.2l6.1-.7L11.3 2.8c.2-.5 1-.5 1.2 0z";

const props = defineProps({
  modelValue: {
    type: Number,
    default: 0,
  },
  recipeId: {
    type: String,
    default: "",
  },
});

const i18n = useI18n();
const uid = useId();
const { userRatings } = useUserSelfRatings();

const userRating = computed(() => {
  return userRatings.value.find(r => r.recipeId === props.recipeId)?.rating ?? null;
});

// this display is always readonly, so we show the user's own rating if they have one,
// and otherwise fall back to the group average (muted), if there is one.
// An unset rating may be null or 0
const showGroupAverage = computed(() => !userRating.value && !!props.modelValue);
const ratingValue = computed(() => (showGroupAverage.value ? props.modelValue : userRating.value) || 0);
const ratingDisplay = computed<Star[]>(
  () => {
    const stars: Star[] = [];

    for (let i = 0; i < 5; i++) {
      const diff = ratingValue.value - i;
      if (diff >= 1) {
        stars.push("full");
      }
      else if (diff >= 0.25) { // round to half star if rating is at least 0.25 but not quite a full star
        stars.push("half");
      }
      else {
        stars.push("empty");
      }
    }

    return stars;
  },
);

const ariaLabel = computed(() => {
  const value = Math.round(ratingValue.value * 10) / 10;
  if (!value) {
    return i18n.t("recipe.not-rated");
  }
  return showGroupAverage.value
    ? i18n.t("recipe.rated-average-out-of-five", { rating: value })
    : i18n.t("recipe.rated-out-of-five", { rating: value });
});
</script>

<style scoped>
.rating-display {
  /* Caramel stars with a deeper caramel edge, so they still read on cream */
  --sp-star-fill: var(--sp-caramel);
  --sp-star-edge: color-mix(in srgb, var(--sp-caramel) 40%, var(--sp-accent));
  display: inline-flex;
  align-items: center;
  gap: 1px;
  line-height: 0;
}

/* The group average (when you haven't rated it yourself) is quieter */
.rating-display--average {
  --sp-star-fill: color-mix(in srgb, var(--sp-caramel) 45%, var(--sp-foam));
  --sp-star-edge: var(--sp-ink-muted);
}

.star {
  display: inline-block;
  width: 15px;
  height: 15px;
  user-select: none;
}

.star svg {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
}

.star__outline {
  fill: none;
  /* 3:1 against the card, so an empty star still reads */
  stroke: color-mix(in srgb, var(--sp-ink) 56%, transparent);
  stroke-width: 1.6;
  stroke-linejoin: round;
}

.star__fill {
  fill: var(--sp-star-fill);
  stroke: var(--sp-star-edge);
  stroke-width: 1.6;
  stroke-linejoin: round;
}

.star--half .star__outline {
  stroke: var(--sp-star-edge);
}
</style>
