<template>
  <div
    class="sp-rating"
    :class="{
      'sp-rating--bounce': bouncing,
      'sp-rating--average': showGroupAverage,
      'sp-rating--readonly': isReadonly,
      'sp-rating--small': small,
    }"
    :role="isReadonly ? 'img' : undefined"
    :aria-label="readonlyLabel"
    @click.prevent
  >
    <v-rating
      :model-value="displayRating"
      :aria-hidden="isReadonly ? 'true' : undefined"
      active-color="var(--sp-star)"
      color="var(--sp-star-empty)"
      length="5"
      :half-increments="showGroupAverage"
      :density="small ? 'compact' : 'default'"
      :size="small ? 'x-small' : undefined"
      :readonly="isReadonly"
      :hover="!isReadonly && canHover"
      :clearable="!!displayRating"
      @update:model-value="updateRating(+$event)"
    />
  </div>
</template>

<script setup lang="ts">
import { useMediaQuery } from "@vueuse/core";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useUserSelfRatings } from "~/composables/use-users";

interface Props {
  readonly?: boolean;
  recipeId?: string;
  slug?: string;
  small?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  readonly: false,
  recipeId: "",
  slug: "",
  small: false,
});

const groupRating = defineModel<number | null>({ default: 0 });

const { isOwnGroup } = useLoggedInState();
const isReadonly = computed(() => props.readonly || !isOwnGroup.value);
const { userRatings, setRating } = useUserSelfRatings();

// on touch devices a tap fires mouseenter without a matching mouseleave, which leaves v-rating
// rendering the stuck hover value instead of the model value
const canHover = useMediaQuery("(hover: hover) and (pointer: fine)");

const userRating = computed<number | null>(() => {
  return userRatings.value.find(r => r.recipeId === props.recipeId)?.rating ?? null;
});

const localUserRating = ref(userRating.value);

// while a write is in flight a refetch may still report the pre-click value, so ignore it
const pendingWrites = ref(0);
watch(userRating, (value) => {
  if (!pendingWrites.value) {
    localUserRating.value = value;
  }
});

// only fall back to the group average when we can't offer the user their own rating,
// and only when there's actually a group average to show. An unset rating may be null or 0
const showGroupAverage = computed(() => {
  return isReadonly.value && !localUserRating.value && !!groupRating.value;
});

const displayRating = computed(() => {
  return showGroupAverage.value ? (groupRating.value ?? 0) : (localUserRating.value || 0);
});

// A reader who can't rate gets the stars as a picture with a name, not as five disabled buttons
const i18n = useI18n();
const readonlyLabel = computed(() => {
  if (!isReadonly.value) {
    return undefined;
  }
  const rating = Math.round(displayRating.value * 10) / 10;
  return showGroupAverage.value
    ? i18n.t("recipe-page.average-rating", { rating })
    : i18n.t("recipe-page.rating-value", { rating });
});

// Setting a rating makes the filled stars hop, one after another
const bouncing = ref(false);
let bounceTimer: ReturnType<typeof setTimeout> | undefined;
function bounce() {
  bouncing.value = false;
  clearTimeout(bounceTimer);
  requestAnimationFrame(() => {
    bouncing.value = true;
    bounceTimer = setTimeout(() => {
      bouncing.value = false;
    }, 900);
  });
}
onBeforeUnmount(() => clearTimeout(bounceTimer));

async function updateRating(val?: number) {
  if (isReadonly.value) {
    return;
  }

  // user ratings are always whole stars
  let rating = Math.round(val ?? 0);
  if (rating === localUserRating.value) {
    rating = 0;
  }

  localUserRating.value = rating;
  if (rating) {
    bounce();
  }

  pendingWrites.value++;
  try {
    await setRating(props.slug, rating, null);
  }
  finally {
    pendingWrites.value--;
  }
}
</script>

<style scoped>
.sp-rating {
  /* Caramel, deepened just enough to read on cream (the group average uses it too) */
  --sp-star: color-mix(in srgb, var(--sp-caramel) 40%, var(--sp-accent));
  /* Empty stars still need 3:1 against the page, which --sp-ink-faint misses on cream */
  --sp-star-empty: color-mix(in srgb, var(--sp-ink) 56%, transparent);
  display: inline-block;
}

.sp-rating :deep(.v-rating__item .v-btn) {
  transition: transform var(--sp-dur-fast) var(--sp-ease-pop);
}

@media (hover: hover) {
  .sp-rating:not(.sp-rating--readonly) :deep(.v-rating__item .v-btn:hover) {
    transform: scale(1.15) rotate(-6deg);
  }
}

/* Full size (the recipe page): stars close together, each still a 44px-tall target */
.sp-rating:not(.sp-rating--small) :deep(.v-rating__item .v-btn) {
  width: 30px;
  height: 44px;
  border-radius: var(--sp-radius-sm);
}

.sp-rating:not(.sp-rating--small) :deep(.v-rating__item .v-icon) {
  font-size: 26px;
}

/* Read-only: nothing to hover or press */
.sp-rating--readonly :deep(.v-rating__item .v-btn) {
  pointer-events: none;
  cursor: default;
}

.sp-rating--readonly :deep(.v-btn__overlay) {
  display: none;
}

.sp-rating--bounce :deep(.v-rating__wrapper .v-icon) {
  animation: sp-star-hop 560ms var(--sp-ease-pop) backwards;
}

.sp-rating--bounce :deep(.v-rating__wrapper:nth-child(2 of .v-rating__wrapper) .v-icon) {
  animation-delay: 70ms;
}

.sp-rating--bounce :deep(.v-rating__wrapper:nth-child(3 of .v-rating__wrapper) .v-icon) {
  animation-delay: 140ms;
}

.sp-rating--bounce :deep(.v-rating__wrapper:nth-child(4 of .v-rating__wrapper) .v-icon) {
  animation-delay: 210ms;
}

.sp-rating--bounce :deep(.v-rating__wrapper:nth-child(5 of .v-rating__wrapper) .v-icon) {
  animation-delay: 280ms;
}

@keyframes sp-star-hop {
  0% {
    transform: none;
  }
  35% {
    transform: translateY(-7px) scale(1.25) rotate(-10deg);
  }
  65% {
    transform: translateY(1px) scale(0.92) rotate(4deg);
  }
  100% {
    transform: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sp-rating--bounce :deep(.v-rating__wrapper .v-icon),
  .sp-rating :deep(.v-rating__item .v-btn:hover) {
    animation: none;
    transform: none;
  }
}
</style>
