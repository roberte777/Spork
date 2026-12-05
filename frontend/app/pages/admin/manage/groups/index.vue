<template>
  <v-container class="sp-admin-page">
    <BaseDialog
      v-model="state.createDialog"
      bottom-sheet
      :title="$t('group.create-group')"
      :icon="$globals.icons.group"
      can-submit
      @submit="createGroup(state.createGroupForm.data)"
    >
      <template #activator />
      <v-card-text>
        <AutoForm
          v-model="state.createGroupForm.data"
          :update-mode="state.updateMode"
          :items="state.createGroupForm.items"
        />
      </v-card-text>
    </BaseDialog>

    <BaseDialog
      v-model="state.confirmDialog"
      bottom-sheet
      :title="$t('general.confirm')"
      :icon="$globals.icons.alertCircle"
      color="error"
      can-confirm
      @confirm="deleteGroup(state.deleteTarget)"
    >
      <template #activator />
      <v-card-text>
        {{ $t("general.confirm-delete-generic") }}
      </v-card-text>
    </BaseDialog>

    <SettingsPageHeader
      :eyebrow="$t('admin.eyebrow')"
      :title="$t('group.group-management')"
      image="/svgs/manage-members.svg"
      tint="caramel"
    >
      {{ $t('admin.groups-description') }}
    </SettingsPageHeader>

    <SettingsSection
      :icon="$globals.icons.group"
      tint="caramel"
      :title="$t('group.groups')"
    >
      <template #aside>
        <span class="sp-sticker sp-sticker--foam">
          {{ $t('data-pages.item-count', { count: (groups || []).length }, (groups || []).length) }}
        </span>
      </template>
      <div class="sp-admin-bar">
        <v-text-field
          v-model="state.search"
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
        :items="groups || []"
        :search="state.search || ''"
        :items-per-page="-1"
        title-key="name"
        row-clickable
        empty-doodle="pot"
        @click:row="handleRowClick"
      >
        <template #[`item.id`]="{ item }">
          <SettingsIdChip :value="item.id" />
        </template>
        <template #[`item.households`]="{ item }">
          {{ item.households!.length }}
        </template>
        <template #[`item.users`]="{ item }">
          {{ item.users!.length }}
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
                :subtitle="item.households!.length > 0 || item.users!.length > 0 ? $t('admin.group-delete-note') : undefined"
                :disabled="item.households!.length > 0 || item.users!.length > 0"
                base-color="error"
                @click="state.confirmDialog = true; state.deleteTarget = item.id"
              />
            </v-list>
          </v-menu>
        </template>
      </SettingsTable>
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import SettingsTable from "~/components/Domain/Settings/SettingsTable.vue";
import SettingsIdChip from "~/components/Domain/Settings/SettingsIdChip.vue";
import { fieldTypes } from "~/composables/forms";
import { useGroups } from "~/composables/use-groups";
import { validators } from "~/composables/use-validators";
import type { GroupOut } from "~/lib/api/types/user";

definePageMeta({
  layout: "admin",
});

const i18n = useI18n();

useHead({
  title: i18n.t("group.manage-groups"),
});

// Set page title
useSeoMeta({
  title: i18n.t("group.manage-groups"),
});

const { groups, deleteGroup, createGroup } = useGroups();

const headers = [
  { title: i18n.t("admin.col-id"), key: "id", sortable: false },
  { title: i18n.t("general.name"), key: "name" },
  { title: i18n.t("household.households"), key: "households", sort: (a: unknown[] | null, b: unknown[] | null) => (a?.length ?? 0) - (b?.length ?? 0) },
  { title: i18n.t("admin.col-members"), key: "users", sort: (a: unknown[] | null, b: unknown[] | null) => (a?.length ?? 0) - (b?.length ?? 0) },
];

const state = reactive({
  createDialog: false,
  confirmDialog: false,
  deleteTarget: "",
  search: "",
  headers: [
    {
      title: i18n.t("group.group"),
      align: "start",
      sortable: false,
      value: "id",
    },
    { title: i18n.t("general.name"), value: "name" },
    { title: i18n.t("group.total-households"), value: "households" },
    { title: i18n.t("user.total-users"), value: "users" },
    { title: i18n.t("general.delete"), value: "actions" },
  ],
  updateMode: false,
  createGroupForm: {
    items: [
      {
        label: i18n.t("group.group-name"),
        varName: "name",
        type: fieldTypes.TEXT,
        rules: [validators.required],
      },
    ],
    data: {
      name: "",
    },
  },
});

function openDialog() {
  state.createDialog = true;
  state.createGroupForm.data.name = "";
}

function handleRowClick(item: GroupOut) {
  navigateTo(`/admin/manage/groups/${item.id}`);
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
