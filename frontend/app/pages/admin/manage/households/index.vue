<template>
  <v-container class="sp-admin-page">
    <BaseDialog
      v-model="createDialog"
      bottom-sheet
      :title="$t('household.create-household')"
      :icon="$globals.icons.household"
    >
      <template #activator />
      <v-card-text>
        <v-form ref="refNewHouseholdForm" @keydown.enter.prevent="handleCreateSubmit">
          <v-select
            v-if="groups"
            v-model="createHouseholdForm.data.groupId"
            :items="groups"
            item-title="name"
            item-value="id"
            :label="$t('household.household-group')"
            :rules="[validators.required]"
          />
          <AutoForm
            v-model="createHouseholdForm.data"
            :update-mode="updateMode"
            :items="createHouseholdForm.items"
          />
        </v-form>
      </v-card-text>
      <template #custom-card-action>
        <BaseButton
          type="submit"
          @click="handleCreateSubmit"
        >
          {{ $t("general.create") }}
        </BaseButton>
      </template>
    </BaseDialog>

    <BaseDialog
      v-model="confirmDialog"
      bottom-sheet
      :title="$t('general.confirm')"
      :icon="$globals.icons.alertCircle"
      color="error"
      can-confirm
      @confirm="deleteHousehold(deleteTarget)"
    >
      <template #activator />
      <v-card-text>
        {{ $t("general.confirm-delete-generic") }}
      </v-card-text>
    </BaseDialog>

    <SettingsPageHeader
      :eyebrow="$t('admin.eyebrow')"
      :title="$t('household.household-management')"
      image="/svgs/manage-group-settings.svg"
      tint="matcha"
    >
      {{ $t('admin.households-description') }}
    </SettingsPageHeader>

    <SettingsSection
      :icon="$globals.icons.household"
      tint="matcha"
      :title="$t('household.households')"
    >
      <template #aside>
        <span class="sp-sticker sp-sticker--foam">
          {{ $t('data-pages.item-count', { count: (households || []).length }, (households || []).length) }}
        </span>
      </template>
      <div class="sp-admin-bar">
        <v-text-field
          v-model="search"
          class="sp-admin-bar__search"
          :prepend-inner-icon="$globals.icons.search"
          :placeholder="$t('search.search')"
          :aria-label="$t('search.search')"
          variant="solo-filled"
          flat
          density="comfortable"
          hide-details
          clearable
          rounded
        />
        <BaseButton
          class="sp-admin-bar__primary"
          @click="openDialog"
        >
          {{ $t("general.create") }}
        </BaseButton>
      </div>
      <SettingsTable
        :headers="headers"
        :items="householdRows"
        :search="search || ''"
        :items-per-page="-1"
        title-key="name"
        row-clickable
        empty-doodle="pot"
        @click:row="handleRowClick"
      >
        <template #[`item.id`]="{ item }">
          <SettingsIdChip :value="item.id" />
        </template>
        <template #[`item.users`]="{ item }">
          {{ item.users?.length }}
        </template>
        <template #[`item.webhookEnable`]="{ item }">
          <GroupDataBoolean :value="item.webhookEnable" />
        </template>
        <template #actions="{ item }">
          <v-menu location="bottom end">
            <template #activator="{ props: menuProps }">
              <v-btn
                v-bind="menuProps"
                variant="text"
                :icon="$globals.icons.dotsVertical"
                :aria-label="$t('data-pages.actions-for', { name: item.name })"
              />
            </template>
            <v-list
              density="comfortable"
              max-width="300"
            >
              <v-list-item
                :prepend-icon="$globals.icons.edit"
                :title="$t('general.edit')"
                @click="handleRowClick(item)"
              />
              <v-divider class="my-1" />
              <v-list-item
                :prepend-icon="$globals.icons.delete"
                :title="$t('general.delete')"
                :subtitle="item.users!.length > 0 ? $t('admin.household-delete-note') : undefined"
                :disabled="item.users!.length > 0"
                base-color="error"
                @click="confirmDialog = true; deleteTarget = item.id"
              />
            </v-list>
          </v-menu>
        </template>
      </SettingsTable>
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import { fieldTypes } from "~/composables/forms";
import { useGroups } from "~/composables/use-groups";
import { useAdminHouseholds } from "~/composables/use-households";
import { validators } from "~/composables/use-validators";
import type { HouseholdOut } from "~/lib/api/types/household";
import type { VForm } from "~/types/auto-forms";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import SettingsTable from "~/components/Domain/Settings/SettingsTable.vue";
import SettingsIdChip from "~/components/Domain/Settings/SettingsIdChip.vue";
import GroupDataBoolean from "~/components/Domain/Group/GroupDataBoolean.vue";

definePageMeta({
  layout: "admin",
});

const i18n = useI18n();

useSeoMeta({
  title: i18n.t("household.manage-households"),
});

const { groups } = useGroups();
const { households, deleteHousehold, createHousehold } = useAdminHouseholds();

// One row per household, with whether it has webhooks worked out so it can be shown and sorted
const householdRows = computed(() =>
  (households.value || []).map(h => ({ ...h, webhookEnable: (h.webhooks?.length ?? 0) > 0 })),
);

const refNewHouseholdForm = ref<VForm | null>(null);

const createDialog = ref(false);
const confirmDialog = ref(false);
const deleteTarget = ref<string>("");
const search = ref("");
const updateMode = ref(false);

const headers = [
  { title: i18n.t("admin.col-id"), key: "id", sortable: false },
  { title: i18n.t("general.name"), key: "name" },
  { title: i18n.t("group.group"), key: "group" },
  { title: i18n.t("admin.col-members"), key: "users", sort: (a: unknown[] | null, b: unknown[] | null) => (a?.length ?? 0) - (b?.length ?? 0) },
  { title: i18n.t("admin.col-webhooks"), key: "webhookEnable" },
];

const createHouseholdForm = reactive({
  items: [
    {
      label: i18n.t("household.household-name"),
      varName: "name",
      type: fieldTypes.TEXT,
      rules: [validators.required],
    },
  ],
  data: {
    groupId: "",
    name: "",
  },
});

function openDialog() {
  createDialog.value = true;
  createHouseholdForm.data.name = "";
  createHouseholdForm.data.groupId = "";
}

const router = useRouter();

function handleRowClick(item: HouseholdOut) {
  router.push(`/admin/manage/households/${item.id}`);
}

async function handleCreateSubmit() {
  if (!refNewHouseholdForm.value?.validate()) {
    return;
  }
  createDialog.value = false;
  await createHousehold(createHouseholdForm.data);
}
</script>

<style scoped>
.sp-admin-page {
  max-width: 1180px;
}

.sp-admin-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px 16px;
  padding-bottom: 14px;
}

.sp-admin-bar__search {
  flex: 1 1 260px;
  max-width: 380px;
}

@media (max-width: 599.98px) {
  .sp-admin-bar__search {
    max-width: none;
    flex-basis: 100%;
  }

  .sp-admin-bar__primary {
    order: -1;
    flex: 1 0 100%;
  }
}
</style>
