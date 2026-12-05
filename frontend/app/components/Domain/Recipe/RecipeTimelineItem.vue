<template>
  <li
    class="sp-jevent"
    :class="`sp-jevent--${event.eventType}`"
  >
    <span
      class="sp-jevent__dot"
      aria-hidden="true"
    />
    <article class="sp-jevent__card">
      <header class="sp-jevent__head">
        <UserAvatar
          :user-id="event.userId"
          :size="useMobileFormat ? '32' : '36'"
          :tooltip="false"
          class="sp-jevent__avatar"
        />
        <div class="sp-jevent__who">
          <span class="sp-jevent__subject">{{ event.subject }}</span>
          <span
            v-if="metaText"
            class="sp-jevent__meta"
          >{{ metaText }}</span>
        </div>
        <RecipeTimelineContextMenu
          v-if="currentUser && currentUser.id == event.userId && event.eventType != 'system'"
          class="sp-jevent__menu"
          :menu-top="false"
          :event="event"
          :image-url="eventImageUrl"
          :menu-icon="$globals.icons.dotsVertical"
          color="transparent"
          :elevation="0"
          :card-menu="false"
          :use-items="{
            edit: true,
            delete: true,
          }"
          @update="$emit('update', $event)"
          @delete="$emit('delete')"
        />
      </header>

      <NuxtLink
        v-if="showRecipeCards && recipe && recipeLink"
        :to="recipeLink"
        class="sp-jevent__recipe"
        @click="$emit('selected')"
      >
        <span class="sp-jevent__thumb">
          <RecipeCardImage
            tiny
            :icon-size="56"
            :slug="recipe.slug"
            :recipe-id="recipe.id"
            :image-version="recipe.image"
            height="100%"
            min-height="0"
          />
        </span>
        <span class="sp-jevent__recipe-text">
          <span class="sp-jevent__recipe-name">{{ recipe.name }}</span>
          <span
            v-if="recipeDescription"
            class="sp-jevent__recipe-desc"
          >{{ recipeDescription }}</span>
        </span>
        <v-icon
          v-if="recipeLink"
          :icon="$globals.icons.chevronRight"
          class="sp-jevent__chevron"
        />
      </NuxtLink>
      <div
        v-else-if="showRecipeCards && recipe"
        class="sp-jevent__recipe"
        @click="$emit('selected')"
      >
        <span class="sp-jevent__thumb">
          <RecipeCardImage
            tiny
            :icon-size="56"
            :slug="recipe.slug"
            :recipe-id="recipe.id"
            :image-version="recipe.image"
            height="100%"
            min-height="0"
          />
        </span>
        <span class="sp-jevent__recipe-text">
          <span class="sp-jevent__recipe-name">{{ recipe.name }}</span>
          <span
            v-if="recipeDescription"
            class="sp-jevent__recipe-desc"
          >{{ recipeDescription }}</span>
        </span>
        <v-icon
          v-if="recipeLink"
          :icon="$globals.icons.chevronRight"
          class="sp-jevent__chevron"
        />
      </div>

      <v-img
        v-if="eventImageUrl && !hideImage"
        :src="eventImageUrl"
        min-height="50"
        :max-height="useMobileFormat ? 250 : 320"
        cover
        class="sp-jevent__image"
        @error="hideImage = true"
      />

      <div
        v-if="event.eventMessage"
        class="sp-jevent__note"
      >
        <SafeMarkdown :source="event.eventMessage" />
      </div>
    </article>
  </li>
</template>

<script setup lang="ts">
import RecipeCardImage from "./RecipeCardImage.vue";
import RecipeTimelineContextMenu from "./RecipeTimelineContextMenu.vue";
import type { TimelineEventEdit } from "./RecipeTimelineContextMenu.vue";
import { useStaticRoutes } from "~/composables/api";
import { useUserStore } from "~/composables/store/use-user-store";
import type { RecipeSummary, RecipeTimelineEventOut } from "~/lib/api/types/recipe";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import SafeMarkdown from "~/components/global/SafeMarkdown.vue";

interface Props {
  event: RecipeTimelineEventOut;
  recipe?: RecipeSummary;
  showRecipeCards?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  recipe: undefined,
  showRecipeCards: false,
});

defineEmits<{
  selected: [];
  update: [edit: TimelineEventEdit];
  delete: [];
}>();

const display = useDisplay();
const i18n = useI18n();
const attrs = useAttrs();
const { recipeTimelineEventSmallImage } = useStaticRoutes();
const { store: users } = useUserStore();

const { user: currentUser } = useSporkAuth();

const route = useRoute();
const groupSlug = computed(() => (route.params.groupSlug as string) || currentUser?.value?.groupSlug || "");

const useMobileFormat = computed(() => {
  return display.smAndDown.value;
});

const userName = computed(() => users.value.find(user => user.id === props.event.userId)?.fullName || "");
// "Ana made this" already says who; other entries (notes, system events) name them under the subject
const showUserName = computed(() => !!userName.value && !props.event.subject.includes(userName.value));

const timeText = computed(() => {
  if (!props.event.timestamp) {
    return "";
  }
  const date = new Date(props.event.timestamp);
  // "Made this" entries only pick a day and are saved at 23:59:59 local time; the day heading
  // above already says when, and "11:59 PM" would be made up
  if (date.getHours() === 23 && date.getMinutes() === 59 && date.getSeconds() === 59) {
    return "";
  }
  return new Intl.DateTimeFormat(i18n.locale.value, { hour: "numeric", minute: "2-digit" }).format(date);
});

const metaText = computed(() => [showUserName.value ? userName.value : "", timeText.value].filter(Boolean).join(" · "));

const recipeLink = computed(() => (attrs.selected || !props.recipe ? "" : `/g/${groupSlug.value}/r/${props.recipe.slug}`));

const recipeDescription = computed(() => (props.recipe?.description || "")
  .replace(/[*_`#>~[\]]+/g, "")
  .replace(/\s+/g, " ")
  .trim());

const hideImage = ref(false);
const imageKey = ref(1);
watch(() => props.event, () => {
  hideImage.value = false;
  imageKey.value++;
});

const eventImageUrl = computed<string>(() => {
  if (props.event.image !== "has image") {
    return "";
  }

  return recipeTimelineEventSmallImage(props.event.recipeId, props.event.id, imageKey.value);
});
</script>

<style scoped>
.sp-jevent {
  --sp-jevent-dot: var(--sp-primary);
  position: relative;
  list-style: none;
  padding-left: 34px;
}

.sp-jevent--comment {
  --sp-jevent-dot: var(--sp-info);
}

.sp-jevent--system {
  --sp-jevent-dot: var(--sp-line-strong);
}

/* A small dot sitting on the journal's dashed line */
.sp-jevent__dot {
  position: absolute;
  left: 5px;
  top: 24px;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: var(--sp-jevent-dot);
  box-shadow: 0 0 0 4px var(--sp-bg);
}

.sp-jevent--system .sp-jevent__dot {
  background: var(--sp-surface);
  border: 2px solid var(--sp-line-strong);
}

.sp-jevent__card {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 14px 10px 16px 16px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-sm);
}

.sp-jevent__head {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.sp-jevent__avatar {
  flex: none;
  box-shadow:
    0 0 0 2px var(--sp-surface),
    0 0 0 3.5px var(--sp-primary-soft);
}

.sp-jevent__who {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1 1 auto;
}

.sp-jevent__subject {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.0625rem;
  line-height: 1.25;
  color: var(--sp-ink);
  overflow-wrap: anywhere;
}

.sp-jevent__meta {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.8125rem;
  font-weight: 700;
  color: var(--sp-ink-muted);
}

.sp-jevent__menu {
  flex: none;
  margin-left: auto;
}

.sp-jevent__menu :deep(.v-btn) {
  width: 44px;
  height: 44px;
  color: var(--sp-ink-muted);
}

/* The recipe it's about: a photo and its name, opening the recipe */
.sp-jevent__recipe {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-right: 6px;
  padding: 6px 10px 6px 6px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  color: var(--sp-ink);
  text-decoration: none;
  transition:
    transform var(--sp-dur-fast) var(--sp-ease-pop),
    background-color var(--sp-dur) var(--sp-ease-out);
}

a.sp-jevent__recipe:active {
  transform: scale(var(--sp-press-scale));
}

@media (hover: hover) {
  a.sp-jevent__recipe:hover {
    background: color-mix(in srgb, var(--sp-foam) 70%, var(--sp-primary-soft));
  }

  a.sp-jevent__recipe:hover .sp-jevent__chevron {
    transform: translateX(3px);
  }
}

.sp-jevent__thumb {
  position: relative;
  flex: none;
  width: 64px;
  height: 64px;
  border-radius: 12px;
  overflow: hidden;
}

.sp-jevent__thumb :deep(.sp-recipe-image) {
  position: absolute;
  inset: 0;
  height: 100% !important;
}

.sp-jevent__recipe-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1 1 auto;
}

.sp-jevent__recipe-name {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1rem;
  line-height: 1.25;
}

.sp-jevent__recipe-desc {
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sp-jevent__chevron {
  flex: none;
  color: var(--sp-ink-muted);
  transition: transform var(--sp-dur) var(--sp-ease-out);
}

.sp-jevent__image {
  margin-right: 6px;
  border-radius: var(--sp-radius-md);
}

/* The note reads like a line in a notebook */
.sp-jevent__note {
  margin-right: 6px;
  padding-left: 12px;
  border-left: 3px solid var(--sp-primary-soft);
  font-size: 1rem;
  line-height: 1.6;
  color: var(--sp-ink);
  overflow-wrap: anywhere;
}

.sp-jevent--comment .sp-jevent__note {
  border-left-color: var(--sp-info-soft);
}

.sp-jevent__note :deep(p) {
  margin: 0;
}
</style>
