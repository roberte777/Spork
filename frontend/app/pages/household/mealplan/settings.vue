<template>
  <v-container class="mp-rules-page">
    <BasePageTitle
      :eyebrow="$t('meal-plan.rules-eyebrow')"
      :title="$t('meal-plan.meal-plan-rules')"
    >
      <template #header>
        <BaseDoodle
          name="whisk"
          :size="72"
          animation="bob"
        />
      </template>
      {{ $t("meal-plan.rules-intro") }}
    </BasePageTitle>

    <div class="mp-rules-page__bar">
      <h2 class="mp-rules-page__heading">
        {{ $t("meal-plan.your-rules") }}
        <span
          v-if="allRules.length"
          class="mp-rules-page__count"
        >{{ allRules.length }}</span>
      </h2>
      <v-btn
        v-if="!creating"
        color="primary"
        :prepend-icon="$globals.icons.createAlt"
        @click="creating = true"
      >
        {{ $t("meal-plan.add-rule") }}
      </v-btn>
    </div>

    <!-- New rule -->
    <v-expand-transition>
      <section
        v-if="creating"
        class="mp-rule mp-rule--new sp-pop-in"
      >
        <header class="mp-rule__head">
          <span class="sp-icon-tile">
            <v-icon :icon="$globals.icons.createAlt" />
          </span>
          <h3 class="mp-rule__title">
            {{ $t("meal-plan.new-rule") }}
          </h3>
        </header>
        <p class="mp-rule__hint">
          {{ $t("meal-plan.new-rule-description") }}
        </p>
        <GroupMealPlanRuleForm
          :key="createDataFormKey"
          v-model:day="createData.day"
          v-model:entry-type="createData.entryType"
          v-model:query-filter-string="createData.queryFilterString"
          class="mt-4"
        />
        <div class="mp-rule__actions">
          <v-btn
            variant="text"
            @click="cancelCreate"
          >
            {{ $t("general.cancel") }}
          </v-btn>
          <v-btn
            color="primary"
            :prepend-icon="$globals.icons.createAlt"
            :disabled="!createData.queryFilterString"
            @click="createRule"
          >
            {{ $t("meal-plan.add-rule") }}
          </v-btn>
        </div>
      </section>
    </v-expand-transition>

    <BaseEmptyState
      v-if="!allRules.length && !creating"
      doodle="whisk"
      tint="lavender"
      compact
      :message="$t('meal-plan.no-rules-yet')"
    />

    <TransitionGroup
      name="mp-rule-list"
      tag="div"
      class="mp-rules-page__list"
    >
      <section
        v-for="(rule, idx) in allRules"
        :key="rule.id"
        class="mp-rule sp-stagger-item"
        :style="{ '--i': idx }"
      >
        <header class="mp-rule__head">
          <div class="mp-rule__stickers">
            <span
              class="sp-sticker"
              :class="rule.day === 'unset' ? 'sp-sticker--foam' : 'sp-sticker--lavender'"
            >
              <v-icon
                :icon="$globals.icons.calendar"
                size="15"
              />
              {{ rule.day === "unset" ? $t("meal-plan.rule-any-day") : $t(`general.${rule.day}`) }}
            </span>
            <MealPlanTypeSticker
              v-if="rule.entryType !== 'unset'"
              :type="rule.entryType as PlanEntryType"
            />
            <span
              v-else
              class="sp-sticker sp-sticker--foam"
            >{{ $t("meal-plan.rule-any-meal") }}</span>
          </div>
          <div class="mp-rule__tools">
            <v-btn
              variant="text"
              size="small"
              :prepend-icon="drafts[rule.id] ? $globals.icons.close : $globals.icons.edit"
              @click="drafts[rule.id] ? stopEditing(rule.id) : startEditing(rule)"
            >
              {{ drafts[rule.id] ? $t("general.cancel") : $t("general.edit") }}
            </v-btn>
            <v-btn
              variant="text"
              size="small"
              color="error"
              :prepend-icon="$globals.icons.delete"
              @click="deleteRule(rule.id)"
            >
              {{ $t("general.delete") }}
            </v-btn>
          </div>
        </header>

        <div class="mp-rule__body">
          <template v-if="drafts[rule.id]">
            <GroupMealPlanRuleForm
              v-model:day="drafts[rule.id]!.day"
              v-model:entry-type="drafts[rule.id]!.entryType"
              v-model:query-filter-string="drafts[rule.id]!.queryFilterString"
              :query-filter="drafts[rule.id]!.queryFilter"
            />
            <div class="mp-rule__actions">
              <BaseButton
                update
                :disabled="!drafts[rule.id]!.queryFilterString"
                @click="updateRule(drafts[rule.id]!)"
              />
            </div>
          </template>
          <template v-else>
            <p class="mp-rule__label">
              {{ $t("meal-plan.rule-recipes-it-can-pick") }}
            </p>
            <div class="sp-inset mp-rule__filter">
              <GroupMealPlanRuleForm
                :query-filter="rule.queryFilter"
                readonly
              />
            </div>
          </template>
        </div>
      </section>
    </TransitionGroup>
  </v-container>
</template>

<script setup lang="ts">
import { useUserApi } from "~/composables/api";
import type { PlanEntryType, PlanRulesCreate, PlanRulesOut } from "~/lib/api/types/meal-plan";
import GroupMealPlanRuleForm from "~/components/Domain/Household/GroupMealPlanRuleForm.vue";
import MealPlanTypeSticker from "~/components/Domain/Mealplan/MealPlanTypeSticker.vue";
import { useAsyncKey } from "~/composables/use-utils";

definePageMeta({
  middleware: ["auth"],
});

const api = useUserApi();
const i18n = useI18n();

useSeoMeta({
  title: i18n.t("meal-plan.meal-plan-settings"),
});

// ======================================================
// Manage All
const allRules = ref<PlanRulesOut[]>([]);

// The form edits a copy of the rule, so Cancel leaves the saved rule as it was
const drafts = ref<Record<string, PlanRulesOut>>({});

function startEditing(rule: PlanRulesOut) {
  drafts.value[rule.id] = JSON.parse(JSON.stringify(rule)) as PlanRulesOut;
}

function stopEditing(id: string) {
  drafts.value = Object.fromEntries(Object.entries(drafts.value).filter(([key]) => key !== id));
}

async function refreshAll() {
  const { data } = await api.mealplanRules.getAll();

  if (data) {
    allRules.value = data.items ?? [];
  }
}

useAsyncData(useAsyncKey(), async () => {
  await refreshAll();
});

// ======================================================
// Creating Rules

const creating = ref(false);
const createDataFormKey = ref(0);
const createData = ref<PlanRulesCreate>({
  entryType: "unset",
  day: "unset",
  queryFilterString: "",
});

function resetCreateData() {
  createData.value = {
    entryType: "unset",
    day: "unset",
    queryFilterString: "",
  };
  createDataFormKey.value++;
}

function cancelCreate() {
  creating.value = false;
  resetCreateData();
}

async function createRule() {
  const { data } = await api.mealplanRules.createOne(createData.value);
  if (data) {
    refreshAll();
    resetCreateData();
    creating.value = false;
  }
}

async function deleteRule(ruleId: string) {
  const { data } = await api.mealplanRules.deleteOne(ruleId);
  if (data) {
    refreshAll();
  }
}

async function updateRule(rule: PlanRulesOut) {
  const { data } = await api.mealplanRules.updateOne(rule.id, rule);
  if (data) {
    // refresh first, so the closed card shows the saved rule rather than the old one
    await refreshAll();
    stopEditing(rule.id);
  }
}
</script>

<style scoped>
.mp-rules-page {
  max-width: 880px;
  padding-bottom: 48px;
}

.mp-rules-page__bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin: 28px 0 14px;
}

.mp-rules-page__heading {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0;
  font-size: 1.35rem;
}

.mp-rules-page__count {
  display: inline-grid;
  place-items: center;
  min-width: 26px;
  height: 26px;
  padding: 0 8px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  font-family: var(--sp-font-body);
  font-size: 0.875rem;
  font-weight: 800;
}

.mp-rules-page__list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.mp-rule {
  padding: 16px 18px 18px;
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-lg);
  box-shadow: var(--sp-shadow-sm);
}

.mp-rule--new {
  margin-bottom: 18px;
  border: 2px dashed color-mix(in srgb, var(--sp-primary) 45%, transparent);
  box-shadow: var(--sp-shadow-md);
}

.mp-rule__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.mp-rule--new .mp-rule__head {
  justify-content: flex-start;
}

.mp-rule__title {
  margin: 0;
  font-size: 1.2rem;
}

.mp-rule__stickers {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.mp-rule__stickers .sp-sticker {
  font-size: 0.875rem;
}

/* stays at the right edge, also when it wraps under the stickers */
.mp-rule__tools {
  display: flex;
  gap: 2px;
  margin-inline: auto -6px;
}

.mp-rule__hint {
  margin-top: 10px;
  color: var(--sp-ink-muted);
  font-size: 0.9375rem;
  line-height: 1.55;
}

.mp-rule__body {
  margin-top: 14px;
}

.mp-rule__label {
  margin: 0 0 6px;
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.mp-rule__filter {
  padding: 8px 14px;
}

.mp-rule__actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 12px;
}

.mp-rule-list-leave-active {
  transition:
    opacity var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur) var(--sp-ease-out);
}

.mp-rule-list-leave-to {
  opacity: 0;
  transform: scale(0.97);
}

.mp-rule-list-move {
  transition: transform var(--sp-dur-slow) var(--sp-ease-out);
}
</style>
