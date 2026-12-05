<template>
  <v-container class="sp-admin-page">
    <UserInviteDialog v-model="inviteDialog" />
    <BaseDialog
      v-model="state.deleteDialog"
      bottom-sheet
      :title="$t('general.confirm')"
      :icon="$globals.icons.alertCircle"
      color="error"
      can-confirm
      @confirm="deleteUser(state.deleteTargetId)"
    >
      <template #activator />

      <v-card-text>
        <v-alert
          v-if="isUserOwnAccount"
          type="warning"
          :text="$t('general.confirm-delete-own-admin-account')"
          variant="tonal"
          class="mb-4"
        />
        {{ $t("general.confirm-delete-generic") }}
        <p
          v-if="deleteTargetName"
          class="sp-admin-target"
        >
          {{ deleteTargetName }}
        </p>
      </v-card-text>
    </BaseDialog>

    <SettingsPageHeader
      :eyebrow="$t('admin.eyebrow')"
      :title="$t('user.user-management')"
      image="/svgs/manage-members.svg"
      tint="lavender"
    >
      {{ $t('admin.users-description') }}
    </SettingsPageHeader>

    <SettingsSection
      class="mt-2"
      :icon="$globals.icons.user"
      :title="$t('user.users')"
    >
      <template #aside>
        <span class="sp-sticker sp-sticker--foam">
          {{ $t('data-pages.item-count', { count: (users || []).length }, (users || []).length) }}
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
        <div class="sp-admin-bar__tools">
          <v-btn
            v-if="$appInfo.allowPasswordLogin"
            variant="outlined"
            :prepend-icon="$globals.icons.link"
            @click="inviteDialog = true"
          >
            {{ $t("group.invite") }}
          </v-btn>
          <v-btn
            v-for="action in ACTIONS_OPTIONS"
            :key="action.event"
            variant="outlined"
            :prepend-icon="action.icon"
            @click="unlockAllUsers"
          >
            {{ action.text }}
          </v-btn>
          <BaseButton
            to="/admin/manage/users/create"
            class="sp-admin-bar__primary"
          >
            {{ $t("general.create") }}
          </BaseButton>
        </div>
      </div>
      <SettingsTable
        :headers="headers"
        :items="users || []"
        :search="state.search || ''"
        :items-per-page="-1"
        title-key="fullName"
        subtitle-key="email"
        :card-keys="['username', 'household']"
        :card-hidden-keys="['admin']"
        row-clickable
        empty-doodle="heart"
        @click:row="handleRowClick"
      >
        <template #[`item.id`]="{ item }">
          <SettingsIdChip :value="item.id" />
        </template>
        <template #[`item.fullName`]="{ item }">
          <span class="sp-admin-user">
            <UserAvatar
              :user-id="item.id"
              :tooltip="false"
              size="32"
            />
            {{ item.fullName }}
          </span>
        </template>
        <template #[`item.admin`]="{ item }">
          <span
            class="sp-sticker"
            :class="item.admin ? 'sp-sticker--lavender' : 'sp-sticker--foam'"
          >{{ item.admin ? $t("user.admin") : $t("user.user") }}</span>
        </template>
        <template #card-badge="{ item }">
          <span
            class="sp-sticker"
            :class="item.admin ? 'sp-sticker--lavender' : 'sp-sticker--foam'"
          >{{ item.admin ? $t("user.admin") : $t("user.user") }}</span>
        </template>
        <template #actions="{ item }">
          <v-menu location="bottom end">
            <template #activator="{ props: menuProps }">
              <v-btn
                v-bind="menuProps"
                variant="text"
                :icon="$globals.icons.dotsVertical"
                :aria-label="$t('data-pages.actions-for', { name: item.fullName || item.username })"
              />
            </template>
            <v-list density="comfortable">
              <v-list-item
                :prepend-icon="$globals.icons.edit"
                :title="$t('general.edit')"
                @click="handleRowClick(item)"
              />
              <v-divider class="my-1" />
              <v-list-item
                :prepend-icon="$globals.icons.delete"
                :title="$t('general.delete')"
                :disabled="+item.id == 1"
                base-color="error"
                @click="openDelete(item)"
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
import { useAdminApi } from "~/composables/api";
import { alert } from "~/composables/use-toast";
import { useUser, useAllUsers } from "~/composables/use-user";
import type { UserOut } from "~/lib/api/types/user";
import UserInviteDialog from "~/components/Domain/User/UserInviteDialog.vue";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import SettingsTable from "~/components/Domain/Settings/SettingsTable.vue";
import SettingsIdChip from "~/components/Domain/Settings/SettingsIdChip.vue";

definePageMeta({
  layout: "admin",
});
const i18n = useI18n();

useHead({
  title: i18n.t("sidebar.manage-users"),
});

const api = useAdminApi();
const inviteDialog = ref();
const auth = useSporkAuth();

const user = computed(() => auth.user.value);

const { $globals } = useNuxtApp();

const router = useRouter();

const isUserOwnAccount = computed(() => {
  return state.deleteTargetId === user.value?.id;
});

const ACTIONS_OPTIONS = [
  {
    text: i18n.t("user.reset-locked-users"),
    icon: $globals.icons.lock,
    event: "unlock-all-users",
  },
];

const state = reactive({
  deleteDialog: false,
  deleteTargetId: "",
  search: "",
  groups: [],
  households: [],
  sendTo: "",
});

const { users, refreshAllUsers } = useAllUsers();
const { deleteUser: deleteUserMixin } = useUser(refreshAllUsers);

function deleteUser(id: string) {
  deleteUserMixin(id);

  if (isUserOwnAccount.value) {
    auth.getSession();
  }
}

function handleRowClick(item: UserOut) {
  router.push(`/admin/manage/users/${item.id}`);
}

const deleteTargetName = computed(() => {
  const target = (users.value || []).find(u => u.id === state.deleteTargetId);
  return target ? `${target.fullName} (${target.username})` : "";
});

function openDelete(item: UserOut) {
  state.deleteTargetId = item.id;
  state.deleteDialog = true;
}

// ==========================================================
// Constants / Non-reactive

const headers = [
  { title: i18n.t("admin.col-id"), key: "id", sortable: false },
  { title: i18n.t("user.full-name"), key: "fullName" },
  { title: i18n.t("user.username"), key: "username" },
  { title: i18n.t("user.email"), key: "email" },
  { title: i18n.t("group.group"), key: "group" },
  { title: i18n.t("household.household"), key: "household" },
  { title: i18n.t("admin.col-sign-in"), key: "authMethod" },
  { title: i18n.t("admin.col-role"), key: "admin" },
];

async function unlockAllUsers(): Promise<void> {
  const { data } = await api.users.unlockAllUsers(true);

  if (data) {
    const unlocked = data.unlocked ?? 0;

    alert.success(`${unlocked} user(s) unlocked`);
    refreshAllUsers();
  }
}

useSeoMeta({
  title: i18n.t("sidebar.manage-users"),
});
</script>

<style scoped>
.sp-admin-page {
  max-width: 1180px;
}

.sp-admin-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 16px;
  padding-bottom: 14px;
}

.sp-admin-bar__search {
  flex: 1 1 260px;
  max-width: 380px;
}

.sp-admin-bar__tools {
  flex: 1 1 auto;
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.sp-admin-user {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}

.sp-admin-target {
  margin-top: 12px;
  font-weight: 800;
}

@media (max-width: 599.98px) {
  .sp-admin-bar__search {
    max-width: none;
    flex-basis: 100%;
  }

  .sp-admin-bar__tools {
    justify-content: flex-start;
  }

  .sp-admin-bar__primary {
    order: -1;
    flex: 1 0 100%;
  }
}
</style>
