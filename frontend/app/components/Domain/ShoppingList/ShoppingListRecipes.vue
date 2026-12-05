<template>
  <section class="sl-recipes">
    <h2 class="sl-recipes__title">
      {{ $t("shopping-list.recipes-on-this-list") }}
      <span class="sl-recipes__count">{{ references.length }}</span>
    </h2>
    <div class="sl-recipes__grid">
      <article
        v-for="(reference, i) in references"
        :key="reference.recipeId"
        class="sl-recipe sp-stagger-item"
        :style="{ '--i': i }"
      >
        <span
          class="sl-recipe__thumb"
          aria-hidden="true"
        >
          <img
            v-if="reference.recipe.image && !failed[reference.recipeId]"
            :src="recipeTinyImage(reference.recipeId, reference.recipe.image)"
            alt=""
            loading="lazy"
            @error="failed[reference.recipeId] = true"
          >
          <BaseDoodle
            v-else
            name="plate"
            :size="30"
          />
        </span>
        <NuxtLink
          :to="`/g/${groupSlug}/r/${reference.recipe.slug}`"
          class="sl-recipe__name"
        >
          {{ reference.recipe.name }}
        </NuxtLink>
        <div
          class="sl-recipe__qty"
          role="group"
          :aria-label="reference.recipe.name"
        >
          <button
            type="button"
            class="sl-recipe__btn"
            :disabled="disabled"
            :aria-label="$t('shopping-list.remove-recipe-once', { recipe: reference.recipe.name })"
            @click="$emit('remove', reference.recipeId)"
          >
            <v-icon
              :icon="$globals.icons.minus"
              size="16"
            />
          </button>
          <span
            :key="reference.recipeQuantity"
            class="sl-recipe__num"
          >{{ $t("shopping-list.recipe-quantity", { count: $n(reference.recipeQuantity, { maximumFractionDigits: 2 }) }) }}</span>
          <button
            type="button"
            class="sl-recipe__btn"
            :disabled="disabled"
            :aria-label="$t('shopping-list.add-recipe-again', { recipe: reference.recipe.name })"
            @click="$emit('add', reference.recipeId)"
          >
            <v-icon
              :icon="$globals.icons.createAlt"
              size="16"
            />
          </button>
        </div>
      </article>
    </div>
  </section>
</template>

<script setup lang="ts">
/**
 * The recipes this list was built from, as small cards. Each can be added again (its ingredients go
 * on the list once more) or taken off once.
 */
import { useStaticRoutes } from "~/composables/api";
import type { ShoppingListRecipeRefOut } from "~/lib/api/types/household";

defineProps<{
  references: ShoppingListRecipeRefOut[];
  disabled?: boolean;
}>();

defineEmits<{
  add: [recipeId: string];
  remove: [recipeId: string];
}>();

const { recipeTinyImage } = useStaticRoutes();
const auth = useSporkAuth();
const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug || auth.user.value?.groupSlug || "");
const failed = reactive<Record<string, boolean>>({});
</script>

<style scoped>
.sl-recipes__title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0 0 12px;
  font-size: 1.25rem;
}

.sl-recipes__count {
  display: inline-grid;
  place-items: center;
  min-width: 24px;
  height: 24px;
  padding: 0 7px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  font-family: var(--sp-font-body);
  font-size: 0.8125rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.sl-recipes__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 280px), 1fr));
  gap: 10px;
}

.sl-recipe {
  position: relative;
  display: grid;
  grid-template-columns: 52px minmax(0, 1fr);
  grid-template-areas:
    "thumb name"
    "thumb qty";
  column-gap: 12px;
  row-gap: 4px;
  align-items: center;
  padding: 10px 12px 10px 10px;
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-md);
  box-shadow: var(--sp-shadow-xs);
  transition:
    box-shadow var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .sl-recipe:hover {
    transform: translateY(var(--sp-lift));
    box-shadow: var(--sp-shadow-md);
  }
}

.sl-recipe:has(.sl-recipe__name:focus-visible) {
  box-shadow: var(--sp-focus-ring);
}

.sl-recipe__thumb {
  grid-area: thumb;
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  overflow: hidden;
  border-radius: 14px;
  background: var(--sp-foam);
  color: var(--sp-ink);
}

.sl-recipe__thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.sl-recipe__name {
  grid-area: name;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  overflow: hidden;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1rem;
  line-height: 1.25;
  color: var(--sp-ink);
  text-decoration: none;
  outline: none;
}

.sl-recipe__name::after {
  content: "";
  position: absolute;
  inset: 0;
  border-radius: inherit;
}

.sl-recipe__qty {
  grid-area: qty;
  position: relative;
  z-index: 1;
  justify-self: start;
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 2px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
}

.sl-recipe__btn {
  position: relative;
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--sp-ink-muted);
  transition:
    transform var(--sp-dur-fast) var(--sp-ease-pop),
    background-color var(--sp-dur-fast) var(--sp-ease-out);
}

.sl-recipe__btn::before {
  content: "";
  position: absolute;
  inset: -9px;
}

.sl-recipe__btn:not(:disabled):active {
  transform: scale(0.86);
}

@media (hover: hover) {
  .sl-recipe__btn:not(:disabled):hover {
    background: var(--sp-surface);
    color: var(--sp-primary);
  }
}

.sl-recipe__btn:disabled {
  opacity: 0.4;
}

.sl-recipe__num {
  min-width: 2.2em;
  text-align: center;
  font-weight: 800;
  font-size: 0.875rem;
  animation: sp-pop-in var(--sp-dur) var(--sp-ease-out);
}
</style>
