<template>
  <section
    class="rp-hero"
    :class="{ 'rp-hero--landscape': landscape && !$vuetify.display.xs, 'rp-hero--no-photo': !showImage }"
  >
    <div class="rp-hero__media">
      <div
        v-if="showImage"
        class="rp-hero__frame"
      >
        <span
          class="rp-hero__tape"
          aria-hidden="true"
        />
        <RecipePageInfoCardImage
          :recipe="recipe"
          @error="imageFailed = true"
        />
      </div>
      <div
        v-else
        class="rp-hero__placeholder"
        :class="`rp-hero__placeholder--${art.tint}`"
      >
        <span
          class="rp-hero__tape"
          aria-hidden="true"
        />
        <span
          class="rp-hero__placeholder-blob"
          aria-hidden="true"
        />
        <BaseDoodle
          :name="art.doodle"
          :size="$vuetify.display.xs ? 88 : 128"
          tint="none"
          animation="bob"
          class="rp-hero__placeholder-doodle"
        />
        <BaseDoodle
          name="sparkle"
          :size="26"
          tint="none"
          animation="twinkle"
          class="rp-hero__placeholder-sparkle"
        />
        <span class="rp-hero__placeholder-note sp-hand">{{ $t("recipe-page.no-photo") }}</span>
      </div>
      <a
        v-if="sourceSite && showImage"
        class="rp-hero__caption sp-hand"
        :href="recipe.orgURL!"
        target="_blank"
        rel="noopener"
      >{{ $t("recipe-page.from-site", { site: sourceSite }) }}</a>
    </div>

    <div class="rp-hero__body">
      <p
        v-if="recipe.recipeCategory.length"
        class="rp-hero__eyebrow sp-eyebrow"
      >
        <template
          v-for="(category, i) in recipe.recipeCategory"
          :key="category.id ?? category.name"
        >
          <span
            v-if="i > 0"
            aria-hidden="true"
          > · </span>
          <NuxtLink
            v-if="category.id && groupSlug"
            :to="`/g/${groupSlug}?categories=${category.id}`"
          >{{ category.name }}</NuxtLink>
          <span v-else>{{ category.name }}</span>
        </template>
      </p>
      <h1 class="rp-hero__title">
        {{ recipe.name }}
      </h1>

      <div class="rp-hero__meta">
        <RecipeRating
          :key="recipe.slug"
          class="rp-hero__rating"
          :model-value="recipe.rating"
          :recipe-id="recipe.id"
          :slug="recipe.slug"
        />
        <span
          v-if="isOwnGroup && owner"
          class="rp-hero__author"
        >
          <UserAvatar
            :user-id="owner.id"
            :tooltip="false"
            size="28"
          />
          {{ owner.fullName }}
        </span>
      </div>

      <div
        v-if="$slots.actions"
        class="rp-hero__actions"
      >
        <slot name="actions" />
      </div>

      <SafeMarkdown
        v-if="recipe.description"
        :source="recipe.description"
        class="rp-hero__desc"
      />

      <RecipeTimeCard
        v-if="hasTime || hasYield"
        class="rp-hero__stats"
        :prep-time="recipe.prepTime"
        :total-time="recipe.totalTime"
        :perform-time="recipe.performTime"
        :prep-time-seconds="recipe.prepTimeSeconds"
        :total-time-seconds="recipe.totalTimeSeconds"
        :perform-time-seconds="recipe.performTimeSeconds"
      >
        <RecipeYield
          v-if="hasYield"
          :yield-quantity="recipe.recipeYieldQuantity"
          :yield-text="recipe.recipeYield"
          :scale="recipeScale"
        />
      </RecipeTimeCard>

      <RecipeLastMade
        v-if="isOwnGroup"
        :recipe="recipe"
        class="rp-hero__made"
      />
    </div>
  </section>
</template>

<script setup lang="ts">
import { useLoggedInState } from "~/composables/use-logged-in-state";
import RecipeRating from "~/components/Domain/Recipe/RecipeRating.vue";
import RecipeLastMade from "~/components/Domain/Recipe/RecipeLastMade.vue";
import RecipeTimeCard from "~/components/Domain/Recipe/RecipeTimeCard.vue";
import RecipeYield from "~/components/Domain/Recipe/RecipeYield.vue";
import RecipePageInfoCardImage from "~/components/Domain/Recipe/RecipePage/RecipePageParts/RecipePageInfoCardImage.vue";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import { useUserStore } from "~/composables/store/use-user-store";
import { usePageState } from "~/composables/recipe-page/shared-state";
import { placeholderArt } from "~/lib/recipe/sticker-tint";
import { isHttpUrl } from "~/lib/validators/url";
import type { RecipeOut } from "~/lib/api/types/recipe";
import type { UserSummary } from "~/lib/api/types/user";

interface Props {
  recipe: RecipeOut;
  recipeScale?: number;
  landscape: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  recipeScale: 1,
});

const { isOwnGroup } = useLoggedInState();
const route = useRoute();
const auth = useSporkAuth();
const groupSlug = computed(() => (route.params.groupSlug as string) || auth.user.value?.groupSlug || "");

// group members aren't visible outside the group, so don't fetch them
const users = isOwnGroup.value ? useUserStore().store : ref<UserSummary[]>([]);
const owner = computed(() => users.value.find(u => u.id === props.recipe.userId));

const hasTime = computed(() => {
  const { prepTime, totalTime, performTime, prepTimeSeconds, totalTimeSeconds, performTimeSeconds } = props.recipe;
  return [prepTime, totalTime, performTime, prepTimeSeconds, totalTimeSeconds, performTimeSeconds].some(x => !!x);
});

const hasYield = computed(() => !!(props.recipe.recipeYieldQuantity || props.recipe.recipeYield));

// A new image (upload, paste, URL) gets another chance even if the last one failed to load
const { imageKey } = usePageState(props.recipe.slug);
const imageFailed = ref(false);
watch(() => [props.recipe.image, imageKey.value], () => {
  imageFailed.value = false;
});
const showImage = computed(() => !!props.recipe.image && !imageFailed.value);

// The same drawing the recipe's card uses when it has no photo
const art = computed(() => placeholderArt(props.recipe.id || props.recipe.slug));

const sourceSite = computed(() => {
  const url = props.recipe.orgURL;
  if (!url || !isHttpUrl(url)) {
    return "";
  }
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  }
  catch {
    return "";
  }
});
</script>

<style scoped>
.rp-hero {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-template-areas: "media" "body";
  gap: 22px;
}

@container rp (min-width: 860px) {
  .rp-hero {
    grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
    grid-template-areas: "body media";
    gap: 32px 56px;
    align-items: center;
    padding-top: 20px;
  }

  .rp-hero--landscape {
    grid-template-columns: minmax(0, 1fr);
    grid-template-areas: "media" "body";
  }
}

.rp-hero__media {
  grid-area: media;
  position: relative;
  min-width: 0;
}

.rp-hero__body {
  grid-area: body;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  min-width: 0;
}

/* ---- Photo ---- */
.rp-hero__frame {
  position: relative;
  isolation: isolate;
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

/* Phones: the photo runs edge to edge under the top bar, rounded at the bottom only */
.rp-hero__frame {
  margin: -8px calc(-1 * var(--sp-gutter)) 0;
}

.rp-hero__frame :deep(.rp-photo) {
  aspect-ratio: 10 / 7.4;
  border-radius: 0 0 var(--sp-radius-xl) var(--sp-radius-xl);
}

.rp-hero__tape {
  display: none;
}

@container rp (min-width: 600px) {
  .rp-hero__frame {
    margin: 0;
  }

  .rp-hero__frame :deep(.rp-photo) {
    aspect-ratio: 16 / 10;
    border-radius: var(--sp-radius-xl);
    box-shadow: var(--sp-shadow-lg);
  }

  /* A second print peeking out from behind */
  .rp-hero__frame::before {
    content: "";
    position: absolute;
    inset: 14px -12px -12px 16px;
    z-index: -1;
    border-radius: var(--sp-radius-xl);
    background: var(--sp-caramel-soft);
    transform: rotate(2.4deg);
  }

  /* A strip of tape over the top corner */
  .rp-hero__tape {
    display: block;
    position: absolute;
    top: 4px;
    left: 6px;
    z-index: 2;
    width: 104px;
    height: 30px;
    background: color-mix(in srgb, var(--sp-cream) 72%, transparent);
    border-inline: 2px dotted color-mix(in srgb, var(--sp-ink) 8%, transparent);
    box-shadow: 0 1px 3px rgba(var(--sp-shadow-rgb), 0.12);
    transform: rotate(-38deg);
    backdrop-filter: blur(1px);
    pointer-events: none;
  }
}

@container rp (min-width: 860px) {
  .rp-hero__tape {
    left: -18px;
  }

  .rp-hero__frame :deep(.rp-photo) {
    aspect-ratio: 1 / 1;
    max-height: 560px;
  }

  .rp-hero--landscape .rp-hero__frame :deep(.rp-photo) {
    aspect-ratio: 21 / 9;
  }
}

.rp-hero__caption {
  display: none;
}

@container rp (min-width: 860px) {
  .rp-hero__caption {
    display: block;
    width: max-content;
    max-width: 100%;
    margin: 14px 8px 0 auto;
    font-size: 1.35rem;
    color: var(--sp-ink-muted);
    text-decoration: none;
    transform: rotate(-1.5deg);
  }

  .rp-hero__caption:hover {
    color: var(--sp-primary);
    text-decoration: underline wavy;
    text-underline-offset: 4px;
  }
}

/* ---- No photo ---- */
.rp-hero__placeholder {
  --rp-ph-bg: var(--sp-primary-soft);
  position: relative;
  isolation: isolate;
  display: grid;
  place-items: center;
  align-content: center;
  gap: 4px;
  min-height: 200px;
  margin: -8px calc(-1 * var(--sp-gutter)) 0;
  overflow: hidden;
  border-radius: 0 0 var(--sp-radius-xl) var(--sp-radius-xl);
  background-color: var(--sp-surface);
  /* dotted paper */
  background-image: radial-gradient(
    circle at 1.5px 1.5px,
    color-mix(in srgb, var(--sp-ink) 16%, transparent) 1.2px,
    transparent 1.8px
  );
  background-size: 20px 20px;
  color: var(--sp-ink);
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.rp-hero__placeholder--matcha {
  --rp-ph-bg: var(--sp-secondary-soft);
}

.rp-hero__placeholder--caramel {
  --rp-ph-bg: var(--sp-caramel-soft);
}

.rp-hero__placeholder--lavender {
  --rp-ph-bg: var(--sp-info-soft);
}

.rp-hero__placeholder-blob {
  position: absolute;
  left: 50%;
  top: 44%;
  z-index: -1;
  width: 190px;
  height: 160px;
  border-radius: 46% 54% 52% 48% / 55% 45% 55% 45%;
  background: var(--rp-ph-bg);
  transform: translate(-50%, -50%) rotate(-8deg);
}

.rp-hero__placeholder-sparkle {
  position: absolute;
  top: 22%;
  right: calc(50% - 96px);
  color: var(--sp-primary);
}

.rp-hero__placeholder-note {
  margin-top: 6px;
  font-size: 1.5rem;
  color: var(--sp-ink-muted);
  transform: rotate(-2deg);
}

@container rp (min-width: 600px) {
  .rp-hero__placeholder {
    margin: 0;
    min-height: 300px;
    border: 1px solid var(--sp-line);
    border-radius: var(--sp-radius-xl);
    box-shadow: var(--sp-shadow-md);
  }

  .rp-hero__placeholder-blob {
    width: 250px;
    height: 210px;
  }

  .rp-hero__placeholder-sparkle {
    right: calc(50% - 128px);
  }
}

@container rp (min-width: 860px) {
  .rp-hero__placeholder {
    height: 440px;
    overflow: visible;
  }
}

/* ---- Title block ---- */
.rp-hero__eyebrow {
  margin: 0 0 6px;
  font-size: 1.5rem;
}

.rp-hero__eyebrow a {
  color: inherit;
  text-decoration: none;
}

.rp-hero__eyebrow a:hover {
  text-decoration: underline wavy;
  text-underline-offset: 4px;
}

.rp-hero__title {
  margin: 0;
  max-width: 18ch;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: clamp(2.1rem, 1.3rem + 2.6vw, 3.3rem);
  line-height: 1.04;
  letter-spacing: -0.03em;
  text-wrap: balance;
  overflow-wrap: anywhere;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

.rp-hero__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 14px;
  margin-top: 12px;
}

.rp-hero__rating {
  margin-left: -6px;
}

.rp-hero__author {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 3px 14px 3px 3px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  font-weight: 700;
  font-size: 0.9375rem;
}

.rp-hero__actions {
  width: 100%;
  margin-top: 18px;
}

.rp-hero__desc {
  margin-top: 20px;
  max-width: 60ch;
  font-size: 1.0625rem;
  line-height: 1.65;
  color: var(--sp-ink-muted);
}

.rp-hero__desc :deep(p + p) {
  margin-top: 0.75em;
}

.rp-hero__stats {
  width: 100%;
  margin-top: 22px;
}

.rp-hero__made {
  margin-top: 16px;
}
</style>
