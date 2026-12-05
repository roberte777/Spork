<template>
  <section
    class="rp-comments"
    aria-labelledby="rp-comments-title"
  >
    <span class="sp-eyebrow rp-comments__eyebrow">{{ $t("recipe-page.from-the-table") }}</span>
    <h2
      id="rp-comments-title"
      class="rp-comments__title"
    >
      {{ $t("recipe.comments") }}
      <span
        v-if="recipe.comments.length"
        class="rp-comments__count"
      >{{ recipe.comments.length }}</span>
    </h2>

    <ol
      v-if="recipe.comments.length"
      class="rp-comments__list"
    >
      <li
        v-for="(recipeComment, index) in recipe.comments"
        :key="recipeComment.id"
        v-reveal="index"
        class="rp-comment"
        :class="{ 'rp-comment--mine': recipeComment.userId === user.id }"
      >
        <UserAvatar
          :tooltip="false"
          size="40"
          :user-id="recipeComment.userId"
          class="rp-comment__avatar"
        />
        <div class="rp-comment__bubble">
          <p class="rp-comment__meta">
            <span class="rp-comment__name">{{ recipeComment.user.fullName }}</span>
            <time
              class="rp-comment__date"
              :datetime="recipeComment.createdAt"
            >{{ $d(Date.parse(recipeComment.createdAt), { month: "short", day: "numeric", year: "numeric" }) }}</time>
          </p>
          <SafeMarkdown
            class="rp-comment__text"
            :source="recipeComment.text"
          />
          <v-btn
            v-if="user.id == recipeComment.user.id || user.admin"
            class="rp-comment__delete"
            variant="text"
            size="small"
            :prepend-icon="$globals.icons.delete"
            :aria-label="$t('recipe-page.delete-comment')"
            @click="deleteComment(recipeComment.id)"
          >
            {{ $t("general.delete") }}
          </v-btn>
        </div>
      </li>
    </ol>
    <BaseEmptyState
      v-else
      compact
      doodle="cup"
      :message="$t('recipe-page.comments-empty')"
      class="rp-comments__empty"
    />

    <form
      v-if="user.id"
      class="rp-composer"
      @submit.prevent="submitComment"
    >
      <UserAvatar
        :tooltip="false"
        size="40"
        :user-id="user.id"
        class="rp-composer__avatar"
      />
      <div class="rp-composer__box">
        <v-textarea
          v-model="comment"
          hide-details
          auto-grow
          rows="2"
          :label="$t('recipe-page.comment-label')"
          :placeholder="$t('recipe.join-the-conversation')"
          @keydown.ctrl.enter="submitComment"
          @keydown.meta.enter="submitComment"
        />
        <div class="rp-composer__actions">
          <v-btn
            type="submit"
            color="primary"
            variant="flat"
            :disabled="!comment.trim()"
            :prepend-icon="$globals.icons.check"
          >
            {{ $t("recipe-page.post-comment") }}
          </v-btn>
        </div>
      </div>
    </form>
  </section>
</template>

<script setup lang="ts">
import { useUserApi } from "~/composables/api";
import type { RecipeOut } from "~/lib/api/types/recipe";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import { usePageUser } from "~/composables/recipe-page/shared-state";
import SafeMarkdown from "~/components/global/SafeMarkdown.vue";

const recipe = defineModel<RecipeOut>({ required: true });
const api = useUserApi();
const { user } = usePageUser();
const comment = ref("");

async function submitComment() {
  const text = comment.value.trim();
  if (!text) {
    return;
  }
  const { data } = await api.recipes.comments.createOne({
    recipeId: recipe.value.id,
    text,
  });

  if (data) {
    recipe.value.comments.push(data);
  }

  comment.value = "";
}

async function deleteComment(id: string) {
  const { response } = await api.recipes.comments.deleteOne(id);

  if (response?.status === 200) {
    recipe.value.comments = recipe.value.comments.filter(comment => comment.id !== id);
  }
}
</script>

<style scoped>
.rp-comments {
  max-width: 760px;
  margin-top: 52px;
}

.rp-comments__eyebrow {
  font-size: 1.3rem;
}

.rp-comments__title {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0 0 18px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.75rem;
  line-height: 1.1;
  letter-spacing: -0.02em;
}

.rp-comments__count {
  display: inline-grid;
  place-items: center;
  min-width: 28px;
  height: 28px;
  padding: 0 8px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-primary-soft);
  color: var(--sp-primary-ink);
  font-family: var(--sp-font-body);
  font-size: 0.875rem;
  font-weight: 800;
  letter-spacing: 0;
}

.rp-comments__list {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.rp-comment {
  display: flex;
  align-items: flex-end;
  gap: 10px;
}

.rp-comment__avatar {
  flex: none;
  box-shadow:
    0 0 0 2px var(--sp-surface),
    var(--sp-shadow-xs);
}

.rp-comment__bubble {
  position: relative;
  flex: 1;
  min-width: 0;
  max-width: 600px;
  padding: 12px 16px 8px;
  border-radius: 20px 20px 20px 6px;
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-xs);
}

.rp-comment--mine .rp-comment__bubble {
  background: color-mix(in srgb, var(--sp-primary-soft) 70%, var(--sp-surface));
  border-color: transparent;
}

.rp-comment__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 2px 10px;
  margin-bottom: 4px;
}

.rp-comment__name {
  font-weight: 800;
  font-size: 0.9375rem;
}

.rp-comment__date {
  font-size: 0.8125rem;
  color: var(--sp-ink-muted);
}

.rp-comment__text {
  font-size: 1rem;
  line-height: 1.55;
  overflow-wrap: anywhere;
}

.rp-comment__delete.v-btn {
  display: flex;
  margin: 2px -8px 0 auto;
  color: var(--sp-ink-muted);
}

@media (hover: hover) {
  .rp-comment__delete.v-btn:hover {
    color: var(--sp-error);
  }
}

.rp-comments__empty {
  padding-block: 8px 16px;
}

/* ---- Composer ---- */
.rp-composer {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-top: 22px;
}

.rp-composer__avatar {
  flex: none;
  margin-top: 6px;
}

.rp-composer__box {
  flex: 1;
  min-width: 0;
}

.rp-composer__actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 8px;
}
</style>
