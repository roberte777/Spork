<template>
  <div class="sp-timeline-page">
    <BasePageTitle
      align="start"
      class="mt-0"
      :eyebrow="$t('recipe.kitchen-journal')"
      :title="$t('recipe.timeline')"
    >
      <template v-if="groupName">
        {{ $t("recipe.timeline-description", { groupName }) }}
      </template>
    </BasePageTitle>
    <RecipeTimeline
      v-if="queryFilter"
      v-model="ready"
      class="mt-4"
      show-recipe-cards
      :query-filter="queryFilter"
    />
  </div>
</template>

<script setup lang="ts">
import { useUserApi } from "~/composables/api";
import RecipeTimeline from "~/components/Domain/Recipe/RecipeTimeline.vue";

definePageMeta({
  middleware: ["auth", "group-only"],
});

const i18n = useI18n();
const api = useUserApi();
const ready = ref<boolean>(false);

useSeoMeta({
  title: i18n.t("recipe.timeline"),
});

const groupName = ref<string>("");
const queryFilter = ref<string>("");
async function fetchHousehold() {
  const { data } = await api.households.getCurrentUserHousehold();
  if (data) {
    queryFilter.value = `recipe.group_id="${data.groupId}"`;
    groupName.value = data.group;
  }

  ready.value = true;
}

useAsyncData("house-hold", fetchHousehold);
</script>

<style scoped>
.sp-timeline-page {
  max-width: 1100px;
  margin: 0 auto;
  padding: 16px var(--sp-gutter) 56px;
}

@media (min-width: 960px) {
  .sp-timeline-page {
    padding: 16px 32px 64px;
  }
}
</style>
