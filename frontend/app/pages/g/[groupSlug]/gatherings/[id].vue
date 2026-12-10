<template>
  <div class="gt-detail">
    <NuxtLink
      :to="`/g/${groupSlug}/gatherings`"
      class="gt-detail__back"
    >
      <v-icon
        :icon="$globals.icons.chevronLeft"
        size="20"
      />
      {{ $t("gathering.back-to-gatherings") }}
    </NuxtLink>

    <AppLoader v-if="loading" />

    <BaseEmptyState
      v-else-if="!gathering"
      doodle="search"
      :message="$t('gathering.not-found')"
    />

    <template v-else>
      <!-- Edit gathering -->
      <BaseDialog
        v-if="editDraft"
        v-model="editDialog"
        bottom-sheet
        :title="$t('gathering.edit-gathering')"
        :icon="$globals.icons.calendarEdit"
        :submit-text="$t('general.save')"
        :submit-disabled="!editDraft.name.trim() || !editDraft.date"
        can-submit
        can-delete
        disable-submit-on-enter
        @submit="saveGathering"
        @delete="deleteDialog = true"
      >
        <v-card-text>
          <GatheringEditor
            v-model="editDraft"
            :household-name="gathering.household.name"
            :narrowing-count="narrowingCount"
          />
        </v-card-text>
      </BaseDialog>

      <!-- Delete gathering -->
      <BaseDialog
        v-model="deleteDialog"
        bottom-sheet
        :title="$t('gathering.delete-gathering')"
        :icon="$globals.icons.alertCircle"
        color="error"
        can-confirm
        @confirm="deleteGathering"
      >
        <v-card-text>
          {{ $t("gathering.delete-confirmation", { name: gathering.name }) }}
        </v-card-text>
      </BaseDialog>

      <!-- Add or edit an item -->
      <GatheringItemDialog
        v-model="itemDialog"
        :item="editingItem"
        :members="members"
        @submit="saveItem"
      />

      <!-- Remove an item -->
      <BaseDialog
        v-model="removeDialog"
        bottom-sheet
        :title="$t('gathering.remove-item')"
        :icon="$globals.icons.alertCircle"
        color="error"
        can-confirm
        @confirm="removeItem"
      >
        <v-card-text>
          {{ $t("gathering.remove-item-confirmation", { name: removingItem?.title || "" }) }}
        </v-card-text>
      </BaseDialog>

      <GatheringShoppingListDialog
        v-model="shoppingDialog"
        :items="gathering.items"
        :current-user-id="currentUserId"
      />

      <header class="gt-detail__head">
        <BasePageTitle
          align="start"
          class="mt-0"
          :eyebrow="when?.date"
          :title="gathering.name"
        />
        <ul class="gt-detail__facts">
          <li v-if="when?.time">
            <v-icon
              :icon="$globals.icons.clockOutline"
              size="18"
            />
            {{ when.timeZoneLabel ? $t("gathering.timezone-label", { time: when.time, zone: when.timeZoneLabel }) : when.time }}
          </li>
          <li v-if="gathering.location">
            <v-icon
              :icon="$globals.icons.home"
              size="18"
            />
            {{ gathering.location }}
          </li>
          <li>
            <v-icon
              :icon="$globals.icons.household"
              size="18"
            />
            {{ gathering.audience === "group"
              ? $t("gathering.audience-group")
              : $t("gathering.audience-household-hint", { household: gathering.household.name }) }}
          </li>
        </ul>
        <p
          v-if="gathering.description"
          class="gt-detail__description"
        >
          {{ gathering.description }}
        </p>

        <div class="gt-detail__actions">
          <BaseButton
            create
            @click="openAddItem"
          >
            {{ $t("gathering.add-item") }}
          </BaseButton>
          <v-btn
            color="secondary"
            variant="tonal"
            :prepend-icon="$globals.icons.cartCheck"
            class="gt-detail__action"
            @click="shoppingDialog = true"
          >
            {{ $t("gathering.add-to-shopping-list") }}
          </v-btn>
          <v-btn
            v-if="canManage"
            color="secondary"
            variant="text"
            :prepend-icon="$globals.icons.edit"
            class="gt-detail__action"
            @click="openEdit"
          >
            {{ $t("gathering.edit-gathering") }}
          </v-btn>
        </div>
      </header>

      <BaseEmptyState
        v-if="!gathering.items.length"
        doodle="pot"
        :title="$t('gathering.no-items')"
        :message="$t('gathering.no-items-message')"
      />

      <template v-else>
        <section class="gt-detail__section">
          <h2 class="gt-detail__heading">
            {{ $t(GATHERING_LABELS.onTheMenu) }}
          </h2>
          <p
            v-if="!grouped.unclaimed.length"
            class="gt-detail__quiet"
          >
            {{ $t(GATHERING_LABELS.everythingHasSomeone) }}
          </p>
          <ul
            v-else
            class="gt-detail__items"
          >
            <GatheringItemRow
              v-for="item in grouped.unclaimed"
              :key="item.id"
              v-bind="rowProps(item)"
              @assign="assign(item, $event)"
              @edit="openEditItem(item)"
              @remove="openRemove(item)"
            />
          </ul>
        </section>

        <section
          v-if="grouped.bringers.length"
          class="gt-detail__section"
        >
          <h2 class="gt-detail__heading">
            {{ $t(GATHERING_LABELS.whoIsMakingWhat) }}
          </h2>
          <div
            v-for="bringer in grouped.bringers"
            :key="bringer.userId"
            class="gt-detail__bringer"
          >
            <h3 class="gt-detail__bringer-name">
              {{ bringer.name }}
            </h3>
            <ul class="gt-detail__items">
              <GatheringItemRow
                v-for="item in bringer.items"
                :key="item.id"
                v-bind="rowProps(item)"
                @assign="assign(item, $event)"
                @edit="openEditItem(item)"
                @remove="openRemove(item)"
              />
            </ul>
          </div>
        </section>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { useUserApi } from "~/composables/api";
import { useEventListener } from "@vueuse/core";
import GatheringEditor from "~/components/Domain/Gathering/GatheringEditor.vue";
import GatheringItemDialog from "~/components/Domain/Gathering/GatheringItemDialog.vue";
import GatheringItemRow from "~/components/Domain/Gathering/GatheringItemRow.vue";
import GatheringShoppingListDialog from "~/components/Domain/Gathering/GatheringShoppingListDialog.vue";
import {
  GATHERING_LABELS,
  browserTimeZone,
  duplicateRecipeIds,
  formatGatheringWhen,
  groupGatheringItems,
  type GatheringDraft,
} from "~/composables/use-gatherings";
import type {
  GatheringAudienceMember,
  GatheringItemCreate,
  GatheringItemOut,
  GatheringOut,
} from "~/lib/api/types/household";

definePageMeta({
  middleware: ["auth", "group-only"],
});

const i18n = useI18n();
const api = useUserApi();
const auth = useSporkAuth();
const route = useRoute();
const router = useRouter();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");
const gatheringId = computed(() => route.params.id as string);
const currentUserId = computed(() => auth.user.value?.id || "");

const gathering = ref<GatheringOut | null>(null);
const members = ref<GatheringAudienceMember[]>([]);
const loading = ref(true);

useSeoMeta({ title: () => gathering.value?.name || i18n.t("gathering.gathering") });

async function refresh() {
  const [{ data }, { data: audience }] = await Promise.all([
    api.gatherings.getOne(gatheringId.value),
    api.gatherings.getAudience(gatheringId.value),
  ]);
  gathering.value = data ?? null;
  members.value = audience ?? [];
  loading.value = false;
}
onMounted(refresh);
// Someone else may have claimed things while the tab was in the background
useEventListener(document, "visibilitychange", () => {
  if (document.visibilityState === "visible" && gathering.value) {
    refresh();
  }
});

const when = computed(() => gathering.value ? formatGatheringWhen(gathering.value, i18n.locale.value) : null);
const grouped = computed(() => groupGatheringItems(gathering.value?.items ?? []));
const duplicates = computed(() => duplicateRecipeIds(gathering.value?.items ?? []));

const canManage = computed(() => {
  const user = auth.user.value;
  const g = gathering.value;
  if (!user || !g) {
    return false;
  }
  return g.createdById === user.id || (!!user.canManageHousehold && g.householdId === user.householdId);
});

function canEditItem(item: GatheringItemOut) {
  const me = currentUserId.value;
  return [item.addedById, item.assignedUserId, gathering.value?.createdById].includes(me);
}

function rowProps(item: GatheringItemOut) {
  return {
    item,
    members: members.value,
    currentUserId: currentUserId.value,
    groupSlug: groupSlug.value,
    canEdit: canEditItem(item),
    duplicate: !!item.recipeId && duplicates.value.has(item.recipeId),
  };
}

// ================================================================
// Gathering

const editDialog = ref(false);
const deleteDialog = ref(false);
const editDraft = ref<GatheringDraft | null>(null);

function openEdit() {
  const g = gathering.value;
  if (!g) {
    return;
  }
  editDraft.value = {
    name: g.name,
    date: g.date,
    startTime: g.startTime?.slice(0, 5) ?? null,
    location: g.location,
    description: g.description,
    audience: g.audience,
  };
  editDialog.value = true;
}

/** Items that go back to unclaimed if the audience becomes the owning household */
const narrowingCount = computed(() => {
  const g = gathering.value;
  if (!g || g.audience !== "group") {
    return 0;
  }
  return g.items.filter(item => item.assignedUser && item.assignedUser.householdId !== g.householdId).length;
});

async function saveGathering() {
  const g = gathering.value;
  const draft = editDraft.value;
  if (!g || !draft) {
    return;
  }
  const startTime = draft.startTime || null;
  const timeChanged = draft.date !== g.date || (startTime?.slice(0, 5) ?? null) !== (g.startTime?.slice(0, 5) ?? null);
  const { data } = await api.gatherings.updateOne(g.id, {
    ...draft,
    name: draft.name.trim(),
    startTime,
    location: draft.location?.trim() || null,
    description: draft.description?.trim() || null,
    // The date and time are read on the clock of whoever last set them
    timezone: timeChanged ? browserTimeZone() : g.timezone,
  });
  if (data) {
    gathering.value = data;
    await refreshMembers();
  }
}

async function refreshMembers() {
  const { data } = await api.gatherings.getAudience(gatheringId.value);
  members.value = data ?? [];
}

async function deleteGathering() {
  const g = gathering.value;
  if (!g) {
    return;
  }
  const { data } = await api.gatherings.deleteOne(g.id);
  if (data) {
    editDialog.value = false;
    await router.push(`/g/${groupSlug.value}/gatherings`);
  }
}

// ================================================================
// Items

const shoppingDialog = ref(false);
const itemDialog = ref(false);
const editingItem = ref<GatheringItemOut | null>(null);
const removeDialog = ref(false);
const removingItem = ref<GatheringItemOut | null>(null);

function openAddItem() {
  editingItem.value = null;
  itemDialog.value = true;
}

function openEditItem(item: GatheringItemOut) {
  editingItem.value = item;
  itemDialog.value = true;
}

function openRemove(item: GatheringItemOut) {
  removingItem.value = item;
  removeDialog.value = true;
}

async function saveItem(payload: GatheringItemCreate) {
  const g = gathering.value;
  if (!g) {
    return;
  }
  const item = editingItem.value;
  const { data } = item
    ? await api.gatherings.updateItem(g.id, item.id, { recipeId: payload.recipeId, title: payload.title, note: payload.note })
    : await api.gatherings.addItem(g.id, payload);
  if (data) {
    await refresh();
  }
}

async function assign(item: GatheringItemOut, userId: string | null) {
  const g = gathering.value;
  if (!g || item.assignedUserId === userId) {
    return;
  }
  await api.gatherings.assignItem(g.id, item.id, userId);
  // Refetch even when it failed: if someone else got there first, this shows who has it now
  await refresh();
}

async function removeItem() {
  const g = gathering.value;
  const item = removingItem.value;
  if (!g || !item) {
    return;
  }
  await api.gatherings.deleteItem(g.id, item.id);
  removingItem.value = null;
  await refresh();
}
</script>

<style scoped>
.gt-detail {
  max-width: 900px;
  margin: 0 auto;
  padding: 16px var(--sp-gutter) 56px;
}

@media (min-width: 960px) {
  .gt-detail {
    padding: 16px 32px 64px;
  }
}

.gt-detail__back {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  min-height: 44px;
  margin-bottom: 8px;
  color: var(--sp-ink-muted);
  font-weight: 700;
  text-decoration: none;
}

.gt-detail__back:hover,
.gt-detail__back:focus-visible {
  color: var(--sp-ink);
}

.gt-detail__head {
  margin-bottom: 28px;
}

.gt-detail__facts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 20px;
  margin: 12px 0 0;
  padding: 0;
  list-style: none;
  color: var(--sp-ink);
}

.gt-detail__facts li {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.gt-detail__facts .v-icon {
  color: var(--sp-ink-muted);
}

.gt-detail__description {
  margin: 12px 0 0;
  max-width: 60ch;
  color: var(--sp-ink);
  white-space: pre-line;
}

.gt-detail__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  margin-top: 20px;
}

.gt-detail__action.v-btn {
  min-height: 44px;
}

@media (max-width: 599.98px) {
  .gt-detail__actions > * {
    flex: 1 1 100%;
  }
}

.gt-detail__section + .gt-detail__section {
  margin-top: 32px;
}

.gt-detail__heading {
  margin: 0 0 12px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.25rem;
  color: var(--sp-ink);
}

.gt-detail__bringer + .gt-detail__bringer {
  margin-top: 20px;
}

.gt-detail__bringer-name {
  margin: 0 0 8px;
  font-size: 1.0625rem;
  font-weight: 800;
  color: var(--sp-ink);
}

.gt-detail__items {
  display: grid;
  gap: 10px;
  margin: 0;
  padding: 0;
}

.gt-detail__quiet {
  color: var(--sp-ink-muted);
}
</style>
