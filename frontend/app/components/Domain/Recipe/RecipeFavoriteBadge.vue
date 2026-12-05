<template>
  <v-tooltip
    location="bottom"
    :disabled="frosted"
  >
    <template #activator="{ props: tooltipProps }">
      <v-btn
        v-if="isFavorite || showAlways"
        icon
        :variant="buttonStyle ? 'flat' : 'text'"
        :rounded="buttonStyle ? 'circle' : undefined"
        :size="frosted ? undefined : 'small'"
        :color="buttonStyle ? 'info' : undefined"
        class="sp-fav"
        :class="{
          'sp-fav--frosted': frosted,
          'sp-fav--on': isFavorite,
          'sp-fav--button': buttonStyle,
        }"
        :aria-label="label"
        :aria-pressed="isFavorite ? 'true' : 'false'"
        v-bind="{ ...tooltipProps, ...$attrs }"
        @click.prevent.stop="toggleFavorite"
      >
        <span
          :key="animationKey"
          class="sp-fav__icon"
          :class="animationClass"
        >
          <v-icon
            :size="!buttonStyle ? (frosted ? 22 : undefined) : 'x-large'"
            :color="buttonStyle ? 'white' : undefined"
          >
            {{ isFavorite ? $globals.icons.heart : $globals.icons.heartOutline }}
          </v-icon>
        </span>
        <span
          v-if="burstKey"
          :key="`burst-${burstKey}`"
          class="sp-fav__burst"
          aria-hidden="true"
        >
          <span
            v-for="(particle, i) in particles"
            :key="i"
            class="sp-fav__particle"
            :class="`sp-fav__particle--${particle.kind}`"
            :style="{ '--angle': `${particle.angle}deg`, '--dist': `${particle.dist}px`, '--i': i }"
          />
        </span>
      </v-btn>
    </template>
    <span>{{ label }}</span>
  </v-tooltip>
</template>

<script setup lang="ts">
import { useUserSelfRatings } from "~/composables/use-users";
import { useUserApi } from "~/composables/api";

// The root is the tooltip, so class/style/etc. go to the button instead
defineOptions({ inheritAttrs: false });

interface Props {
  recipeId?: string;
  showAlways?: boolean;
  buttonStyle?: boolean;
  /** A round, frosted button that sits on top of a recipe photo */
  frosted?: boolean;
}
const props = withDefaults(defineProps<Props>(), {
  recipeId: "",
  showAlways: false,
  buttonStyle: false,
  frosted: false,
});

const i18n = useI18n();
const { userRatings, refreshUserRatings } = useUserSelfRatings();

// Shown straight away when tapped, while the change is saved
const optimistic = ref<boolean | null>(null);

const isFavorite = computed(() => {
  if (optimistic.value !== null) {
    return optimistic.value;
  }
  const rating = userRatings.value.find(r => r.recipeId === props.recipeId);
  return rating?.isFavorite || false;
});

const label = computed(() => isFavorite.value ? i18n.t("recipe.remove-from-favorites") : i18n.t("recipe.add-to-favorites"));

// Favouriting pops the heart with a small burst; un-favouriting lets it sink back gently
const animationKey = ref(0);
const animationClass = ref("");
const burstKey = ref(0);
let burstTimer: ReturnType<typeof setTimeout> | undefined;

const particles = [
  { angle: -90, dist: 24, kind: "heart" },
  { angle: -30, dist: 22, kind: "dot" },
  { angle: 25, dist: 25, kind: "spark" },
  { angle: 80, dist: 21, kind: "dot" },
  { angle: 135, dist: 24, kind: "heart" },
  { angle: 190, dist: 22, kind: "spark" },
  { angle: 235, dist: 23, kind: "dot" },
];

function playAnimation(favorited: boolean) {
  animationKey.value++;
  animationClass.value = favorited ? "sp-fav__icon--pop" : "sp-fav__icon--deflate";
  if (favorited) {
    burstKey.value++;
    clearTimeout(burstTimer);
    burstTimer = setTimeout(() => {
      burstKey.value = 0;
    }, 900);
  }
}

onBeforeUnmount(() => clearTimeout(burstTimer));

async function toggleFavorite() {
  const api = useUserApi();
  const auth = useSporkAuth();

  if (!auth.user.value) return;
  const next = !isFavorite.value;
  optimistic.value = next;
  playAnimation(next);
  try {
    if (next) {
      await api.users.addFavorite(auth.user.value?.id, props.recipeId);
    }
    else {
      await api.users.removeFavorite(auth.user.value?.id, props.recipeId);
    }
    await refreshUserRatings();
  }
  finally {
    optimistic.value = null;
  }
}
</script>

<style scoped>
.sp-fav {
  overflow: visible;
}

.sp-fav:not(.sp-fav--button) {
  color: var(--sp-ink-muted);
}

.sp-fav.sp-fav--on:not(.sp-fav--button) {
  color: var(--sp-primary);
}

/* Round and frosted, for sitting on a photo */
.sp-fav--frosted.v-btn {
  width: 42px;
  height: 42px;
  background: color-mix(in srgb, var(--sp-surface) 78%, transparent);
  -webkit-backdrop-filter: saturate(1.5) blur(10px);
  backdrop-filter: saturate(1.5) blur(10px);
  box-shadow:
    0 0 0 1px color-mix(in srgb, var(--sp-surface) 60%, transparent),
    var(--sp-shadow-sm);
  color: var(--sp-ink);
}

.sp-fav--frosted.v-btn.sp-fav--on {
  color: var(--sp-primary);
}

@media (hover: hover) {
  .sp-fav--frosted.v-btn:hover {
    background: var(--sp-surface);
  }
}

.sp-fav__icon {
  display: inline-flex;
}

.sp-fav__icon--pop {
  animation: sp-fav-pop 520ms var(--sp-ease-pop) both;
}

.sp-fav__icon--deflate {
  animation: sp-fav-deflate 420ms var(--sp-ease-out) both;
}

@keyframes sp-fav-pop {
  0% {
    transform: scale(0.55);
  }
  45% {
    transform: scale(1.32) rotate(-8deg);
  }
  70% {
    transform: scale(0.92) rotate(3deg);
  }
  100% {
    transform: none;
  }
}

@keyframes sp-fav-deflate {
  0% {
    transform: none;
  }
  40% {
    transform: scale(0.78, 0.7) translateY(2px);
  }
  100% {
    transform: none;
  }
}

/* The burst: a few hearts, dots and sparks that fly out and fade */
.sp-fav__burst {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.sp-fav__particle {
  position: absolute;
  left: 50%;
  top: 50%;
  width: 7px;
  height: 7px;
  margin: -3.5px 0 0 -3.5px;
  border-radius: 50%;
  background: var(--sp-primary);
  opacity: 0;
  animation: sp-fav-burst 680ms var(--sp-ease-out) both;
  animation-delay: calc(var(--i) * 14ms);
}

.sp-fav__particle--dot {
  width: 6px;
  height: 6px;
  margin: -3px 0 0 -3px;
  background: var(--sp-caramel);
}

.sp-fav__particle--spark {
  width: 3px;
  height: 9px;
  margin: -4.5px 0 0 -1.5px;
  border-radius: 2px;
  background: var(--sp-secondary);
}

/* A tiny heart: a rotated square with two round lobes */
.sp-fav__particle--heart {
  border-radius: 1px;
  background: var(--sp-primary);
}

.sp-fav__particle--heart::before,
.sp-fav__particle--heart::after {
  content: "";
  position: absolute;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: inherit;
}

.sp-fav__particle--heart::before {
  left: -3.5px;
  top: 0;
}

.sp-fav__particle--heart::after {
  left: 0;
  top: -3.5px;
}

@keyframes sp-fav-burst {
  0% {
    opacity: 0;
    transform: rotate(var(--angle)) translateY(-6px) scale(0.4);
  }
  25% {
    opacity: 1;
  }
  100% {
    opacity: 0;
    transform: rotate(var(--angle)) translateY(calc(var(--dist) * -1)) scale(1) rotate(45deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .sp-fav__icon--pop,
  .sp-fav__icon--deflate {
    animation: none;
  }

  .sp-fav__burst {
    display: none;
  }
}
</style>
