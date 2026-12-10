<template>
  <div class="gt-page">
    <BaseDialog
      v-model="createDialog"
      bottom-sheet
      :title="$t('gathering.new-gathering')"
      :icon="$globals.icons.calendar"
      :submit-text="$t('general.create')"
      :submit-disabled="!draft.name.trim() || !draft.date"
      can-submit
      disable-submit-on-enter
      @submit="createGathering"
    >
      <v-card-text>
        <GatheringEditor
          v-model="draft"
          :household-name="auth.user.value?.household || ''"
        />
      </v-card-text>
    </BaseDialog>

    <header class="gt-page__head">
      <BasePageTitle
        align="start"
        class="mt-0"
        :eyebrow="$t('gathering.eyebrow')"
        :title="$t('gathering.gatherings')"
      >
        {{ $t("gathering.page-description") }}
      </BasePageTitle>
      <BaseButton
        create
        class="gt-page__create"
        @click="openCreate"
      >
        {{ $t("gathering.new-gathering") }}
      </BaseButton>
    </header>

    <AppLoader v-if="loading" />

    <template v-else>
      <BaseEmptyState
        v-if="!gatherings.length"
        doodle="plate"
        :title="$t('gathering.no-gatherings-yet')"
        :message="$t('gathering.no-gatherings-yet-message')"
      >
        <template #actions>
          <BaseButton
            create
            @click="openCreate"
          >
            {{ $t("gathering.new-gathering") }}
          </BaseButton>
        </template>
      </BaseEmptyState>

      <section
        v-if="split.upcoming.length"
        class="gt-page__section"
      >
        <h2 class="gt-page__heading">
          {{ $t("gathering.upcoming") }}
        </h2>
        <div class="gt-page__grid">
          <GatheringCard
            v-for="(gathering, i) in split.upcoming"
            :key="gathering.id"
            class="sp-stagger-item"
            :style="{ '--i': i }"
            :gathering="gathering"
            :group-slug="groupSlug"
            :current-household-id="auth.user.value?.householdId || ''"
          />
        </div>
      </section>

      <section
        v-if="split.past.length"
        class="gt-page__section"
      >
        <v-btn
          variant="text"
          class="gt-page__past-toggle"
          :append-icon="showPast ? $globals.icons.chevronDown : $globals.icons.chevronRight"
          :aria-expanded="showPast"
          @click="showPast = !showPast"
        >
          {{ $t("gathering.past-count", split.past.length) }}
        </v-btn>
        <v-expand-transition>
          <div
            v-if="showPast"
            class="gt-page__grid"
          >
            <GatheringCard
              v-for="gathering in split.past"
              :key="gathering.id"
              :gathering="gathering"
              :group-slug="groupSlug"
              :current-household-id="auth.user.value?.householdId || ''"
            />
          </div>
        </v-expand-transition>
      </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { useUserApi } from "~/composables/api";
import GatheringCard from "~/components/Domain/Gathering/GatheringCard.vue";
import GatheringEditor from "~/components/Domain/Gathering/GatheringEditor.vue";
import { browserTimeZone, splitGatherings, type GatheringDraft } from "~/composables/use-gatherings";
import type { GatheringSummary } from "~/lib/api/types/household";

definePageMeta({
  middleware: ["auth", "group-only"],
});

const i18n = useI18n();
useSeoMeta({ title: i18n.t("gathering.gatherings") });

const api = useUserApi();
const auth = useSporkAuth();
const route = useRoute();
const router = useRouter();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");

const gatherings = ref<GatheringSummary[]>([]);
const loading = ref(true);
const showPast = ref(false);
const split = computed(() => splitGatherings(gatherings.value));

async function refresh() {
  const { data } = await api.gatherings.getAll();
  gatherings.value = data ?? [];
  loading.value = false;
}
onMounted(refresh);

function emptyDraft(): GatheringDraft {
  return { name: "", date: "", startTime: null, location: null, description: null, audience: "household" };
}
const draft = ref<GatheringDraft>(emptyDraft());
const createDialog = ref(false);

function openCreate() {
  draft.value = emptyDraft();
  createDialog.value = true;
}

async function createGathering() {
  const { data } = await api.gatherings.createOne({
    ...draft.value,
    name: draft.value.name.trim(),
    startTime: draft.value.startTime || null,
    location: draft.value.location?.trim() || null,
    description: draft.value.description?.trim() || null,
    timezone: browserTimeZone(),
  });
  if (data) {
    await router.push(`/g/${groupSlug.value}/gatherings/${data.id}`);
  }
}
</script>

<style scoped>
.gt-page {
  max-width: 1100px;
  margin: 0 auto;
  padding: 16px var(--sp-gutter) 56px;
}

@media (min-width: 960px) {
  .gt-page {
    padding: 16px 32px 64px;
  }
}

.gt-page__head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px 24px;
  margin-bottom: 28px;
}

.gt-page__head :deep(.sp-page-title__subtitle) {
  max-width: 52ch;
}

.gt-page__create {
  margin-bottom: 6px;
}

@media (max-width: 599.98px) {
  .gt-page__create {
    width: 100%;
    height: 48px !important;
  }
}

.gt-page__section + .gt-page__section {
  margin-top: 32px;
}

.gt-page__heading {
  margin: 0 0 12px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.25rem;
  color: var(--sp-ink);
}

.gt-page__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr));
  gap: 16px;
}

.gt-page__past-toggle {
  margin: 0 0 12px -12px;
  min-height: 44px;
  font-weight: 700;
}
</style>
