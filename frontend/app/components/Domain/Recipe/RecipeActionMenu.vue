<template>
  <div class="rp-action-menu">
    <BaseDialog
      v-model="deleteDialog"
      bottom-sheet
      :title="$t('recipe.delete-recipe')"
      color="error"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="emitDelete()"
    >
      <v-card-text>
        {{ $t("recipe.delete-confirmation") }}
        <p
          v-if="gatheringCount"
          class="mt-3"
        >
          {{ $t("gathering.recipe-on-gatherings", gatheringCount) }}
        </p>
      </v-card-text>
    </BaseDialog>

    <!-- Reading: one pill of actions, labelled -->
    <div
      v-if="!open"
      class="rp-actions"
      role="toolbar"
      :aria-label="$t('recipe-page.recipe-actions')"
    >
      <v-btn
        v-if="loggedIn"
        class="rp-act"
        :class="{ 'rp-act--on': isFavorite, 'rp-act--pop': popping }"
        variant="text"
        :stacked="compact"
        :aria-pressed="isFavorite ? 'true' : 'false'"
        @click="toggleFavorite"
      >
        <span class="rp-act__heart">
          <v-icon
            :icon="isFavorite ? $globals.icons.heart : $globals.icons.heartOutline"
            size="22"
          />
          <span
            class="rp-act__burst"
            aria-hidden="true"
          >
            <i
              v-for="n in 6"
              :key="n"
              :style="{ '--a': `${n * 60}deg` }"
            />
          </span>
        </span>
        <span class="rp-act__label">{{ isFavorite ? $t("recipe-page.favorited") : $t("recipe-page.favorite") }}</span>
      </v-btn>

      <v-btn
        v-if="loggedIn"
        class="rp-act"
        variant="text"
        :stacked="compact"
        @click="timelineDialog = true"
      >
        <v-icon
          :icon="$globals.icons.timelineText"
          size="22"
        />
        <span class="rp-act__label">{{ $t("recipe-page.timeline") }}</span>
      </v-btn>

      <v-btn
        v-if="loggedIn && canEdit"
        class="rp-act"
        variant="text"
        :stacked="compact"
        @click="$emit('edit', true)"
      >
        <v-icon
          :icon="$globals.icons.edit"
          size="22"
        />
        <span class="rp-act__label">{{ $t("general.edit") }}</span>
      </v-btn>

      <v-menu
        :eager="moreLoaded"
        location="bottom end"
        offset="8"
        content-class="d-print-none"
        @update:model-value="onMoreToggle"
      >
        <template #activator="{ props: menuProps }">
          <v-btn
            class="rp-act"
            variant="text"
            :stacked="compact"
            :aria-label="$t('recipe-page.more-actions')"
            v-bind="menuProps"
          >
            <v-icon
              :icon="$globals.icons.dotsHorizontal"
              size="22"
            />
            <span class="rp-act__label">{{ $t("recipe-page.more") }}</span>
          </v-btn>
        </template>
        <RecipeContextMenuContent
          v-if="moreLoaded"
          :name="recipe.name"
          :slug="recipe.slug"
          :recipe="recipe"
          :recipe-id="recipe.id"
          :recipe-scale="recipeScale"
          :use-items="{
            edit: false,
            download: loggedIn,
            downloadPdf: loggedIn,
            duplicate: loggedIn,
            mealplanner: loggedIn,
            shoppingList: loggedIn,
            print: true,
            printPreferences: true,
            share: loggedIn,
            recipeActions: true,
            delete: loggedIn,
          }"
          @print="$emit('print')"
        />
      </v-menu>
    </div>
    <BaseDialog
      v-if="!open && loggedIn"
      v-model="timelineDialog"
      :title="$t('recipe.timeline')"
      :icon="$globals.icons.timelineText"
      width="70%"
    >
      <RecipeTimeline
        v-model="timelineDialog"
        :query-filter="timelineFilter"
      />
    </BaseDialog>

    <!-- Editing: a floating bar; save is the one rose action, delete sits apart -->
    <div
      v-if="open"
      class="rp-editbar"
      role="toolbar"
      :aria-label="$t('recipe-page.editor-actions')"
    >
      <v-btn
        class="rp-editbar__delete"
        color="error"
        variant="text"
        :icon="compact"
        :aria-label="compact ? $t('general.delete') : undefined"
        @click="deleteDialog = true"
      >
        <v-icon
          :icon="$globals.icons.delete"
          :start="!compact"
        />
        <template v-if="!compact">
          {{ $t("general.delete") }}
        </template>
      </v-btn>
      <span
        class="rp-editbar__sep"
        aria-hidden="true"
      />
      <v-btn
        variant="text"
        :prepend-icon="$globals.icons.codeBraces"
        @click="$emit('json')"
      >
        {{ $t("general.json") }}
      </v-btn>
      <v-btn
        variant="text"
        :prepend-icon="$globals.icons.close"
        @click="emitClose"
      >
        {{ $t("general.close") }}
      </v-btn>
      <v-btn
        class="rp-editbar__save"
        color="primary"
        variant="flat"
        :prepend-icon="$globals.icons.save"
        @click="$emit('save')"
      >
        {{ $t("general.save") }}
      </v-btn>
    </div>
  </div>
</template>

<script setup lang="ts">
import RecipeTimeline from "./RecipeTimeline.vue";
import type { RecipeOut } from "~/lib/api/types/recipe";
import { useUserApi } from "~/composables/api";
import { useUserSelfRatings } from "~/composables/use-users";
import { useRecipeGatheringUsage } from "~/composables/use-gatherings";

interface Props {
  recipe: RecipeOut;
  slug: string;
  recipeScale?: number;
  open: boolean;
  name: string;
  loggedIn?: boolean;
  recipeId: string;
  canEdit?: boolean;
}
const props = withDefaults(defineProps<Props>(), {
  recipeScale: 1,
  loggedIn: false,
  canEdit: false,
});

const emit = defineEmits(["print", "input", "save", "delete", "close", "json", "edit"]);

// The menu's items (and the dialogs they open) load the first time the menu opens, then stay
const RecipeContextMenuContent = defineAsyncComponent(
  () => import("./RecipeContextMenu/RecipeContextMenuContent.vue"),
);

const display = useDisplay();
// Phones get icon-over-label buttons that share the width evenly
const compact = computed(() => display.xs.value);

const deleteDialog = ref(false);
const { count: gatheringCount } = useRecipeGatheringUsage(() => props.recipeId, deleteDialog);
const timelineDialog = ref(false);
const timelineFilter = computed(() => `recipe.slug="${props.slug}"`);
const moreLoaded = ref(false);

function onMoreToggle(isOpen: boolean) {
  if (isOpen) {
    moreLoaded.value = true;
  }
}

// ---- Favorite ----
const auth = useSporkAuth();
const { userRatings, refreshUserRatings } = useUserSelfRatings();
// Shown straight away when tapped, while the change is saved; taps in the meantime are ignored
const optimisticFavorite = ref<boolean | null>(null);
const isFavorite = computed(() => optimisticFavorite.value
  ?? !!userRatings.value.find(r => r.recipeId === props.recipeId)?.isFavorite);
const popping = ref(false);

async function toggleFavorite() {
  const user = auth.user.value;
  if (!user || optimisticFavorite.value !== null) {
    return;
  }

  const api = useUserApi();
  const next = !isFavorite.value;
  optimisticFavorite.value = next;
  if (next) {
    popping.value = true;
    setTimeout(() => (popping.value = false), 700);
  }
  try {
    if (next) {
      await api.users.addFavorite(user.id, props.recipeId);
    }
    else {
      await api.users.removeFavorite(user.id, props.recipeId);
    }
    await refreshUserRatings();
  }
  finally {
    optimisticFavorite.value = null;
  }
}

// ---- Editor ----
function emitClose() {
  emit("close");
  emit("input", false);
}

function emitDelete() {
  emit("delete");
  emit("input", false);
}
</script>

<style scoped>
/* ---- Reading actions ---- */
.rp-actions {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  max-width: 100%;
  padding: 4px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-sm);
}

.rp-act.v-btn {
  height: 44px;
  padding: 0 16px 0 13px;
  color: var(--sp-ink);
  font-weight: 800;
  font-size: 0.9375rem;
  letter-spacing: 0;
}

.rp-act.v-btn :deep(.v-btn__content) {
  gap: 7px;
}

.rp-act.v-btn :deep(.v-btn__overlay) {
  background: var(--sp-ink);
}

.rp-act--on.v-btn {
  color: var(--sp-primary-ink);
}

.rp-act--on .rp-act__heart .v-icon {
  color: var(--sp-primary);
}

/* Phones: the buttons share the full width evenly, icon above label */
@media (max-width: 599.98px) {
  .rp-actions:has(.rp-act + .rp-act) {
    display: flex;
    width: 100%;
  }

  .rp-act.v-btn {
    flex: 1 1 0;
    min-width: 0;
    height: 58px;
    padding: 0 4px;
    font-size: 0.8125rem;
  }

  .rp-actions:not(:has(.rp-act + .rp-act)) .rp-act.v-btn {
    min-width: 88px;
    padding: 0 18px;
  }

  .rp-act.v-btn :deep(.v-btn__content) {
    gap: 2px;
  }
}

.rp-act__label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* Favoriting pops the heart with a little burst */
.rp-act__heart {
  position: relative;
  display: inline-grid;
  place-items: center;
}

.rp-act--pop .rp-act__heart .v-icon {
  animation: rp-heart-pop 520ms var(--sp-ease-pop);
}

.rp-act__burst {
  position: absolute;
  inset: 50% auto auto 50%;
  pointer-events: none;
}

.rp-act__burst i {
  position: absolute;
  left: -2.5px;
  top: -2.5px;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--sp-primary);
  opacity: 0;
}

.rp-act__burst i:nth-child(even) {
  background: var(--sp-caramel);
}

.rp-act--pop .rp-act__burst i {
  animation: rp-burst 620ms var(--sp-ease-out) both;
}

@keyframes rp-heart-pop {
  0% {
    transform: scale(1);
  }
  35% {
    transform: scale(1.35);
  }
  100% {
    transform: scale(1);
  }
}

@keyframes rp-burst {
  0% {
    opacity: 1;
    transform: rotate(var(--a)) translateY(-6px) scale(1);
  }
  100% {
    opacity: 0;
    transform: rotate(var(--a)) translateY(-19px) scale(0.3);
  }
}

@media (prefers-reduced-motion: reduce) {
  .rp-act--pop .rp-act__heart .v-icon,
  .rp-act--pop .rp-act__burst i {
    animation: none;
  }
}

/* ---- Editor bar ---- */
.rp-editbar {
  position: fixed;
  z-index: 5;
  bottom: calc(var(--sp-bottom-inset) + 16px + env(safe-area-inset-bottom, 0px));
  /* centred on the content area, not the window (the sidebar takes the left) */
  left: calc(var(--v-layout-left, 0px) + (100vw - var(--v-layout-left, 0px) - var(--v-layout-right, 0px)) / 2);
  display: flex;
  align-items: center;
  gap: 4px;
  max-width: calc(100vw - 24px);
  padding: 6px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-glass);
  backdrop-filter: blur(16px) saturate(1.3);
  -webkit-backdrop-filter: blur(16px) saturate(1.3);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-lg);
  transform: translateX(-50%);
  animation: rp-bar-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.rp-editbar .v-btn {
  height: 44px;
}

.rp-editbar .v-btn--icon {
  width: 44px;
}

.rp-editbar__sep {
  width: 1px;
  height: 26px;
  margin: 0 6px;
  background: var(--sp-line-strong);
}

.rp-editbar__save.v-btn {
  padding-inline: 20px;
}

@keyframes rp-bar-in {
  from {
    opacity: 0;
    transform: translate(-50%, 16px);
  }
  to {
    opacity: 1;
    transform: translate(-50%, 0);
  }
}

@media (prefers-reduced-motion: reduce) {
  @keyframes rp-bar-in {
    from {
      opacity: 0;
      transform: translate(-50%, 0);
    }
    to {
      opacity: 1;
      transform: translate(-50%, 0);
    }
  }
}

@media (max-width: 599.98px) {
  .rp-editbar .v-btn:not(.v-btn--icon) {
    padding-inline: 12px;
  }

  .rp-editbar__sep {
    margin: 0 2px;
  }
}
</style>
