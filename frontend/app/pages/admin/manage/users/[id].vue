<template>
  <v-container
    v-if="user"
    class="sp-admin-detail"
  >
    <SettingsPageHeader
      :eyebrow="$t('admin.eyebrow')"
      :title="user.fullName || user.username"
      tint="lavender"
    >
      {{ $t("user.changes-reflected-immediately") }}
      <template #art>
        <UserAvatar
          :user-id="user.id"
          :tooltip="false"
          size="84"
          class="sp-admin-detail__avatar"
        />
      </template>
      <template #actions>
        <v-btn
          variant="text"
          class="ml-n3"
          :prepend-icon="$globals.icons.backArrow"
          to="/admin/manage/users"
        >
          {{ $t("admin.back-to-users") }}
        </v-btn>
      </template>
    </SettingsPageHeader>

    <v-form
      v-if="!userError"
      ref="refNewUserForm"
      @submit.prevent="handleSubmit"
    >
      <SettingsSection
        :icon="$globals.icons.user"
        :title="$t('admin.account')"
        :description="$t('admin.account-description')"
        sticky-actions
      >
        <dl class="sp-admin-detail__facts">
          <div>
            <dt>{{ $t("user.user-id") }}</dt>
            <dd>
              <SettingsIdChip
                :value="user.id"
                full
              />
            </dd>
          </div>
        </dl>
        <!-- The group can't be changed here: most data can't follow a user to another group -->
        <v-row dense>
          <v-col
            cols="12"
            sm="6"
          >
            <v-select
              v-if="groups"
              v-model="user.group"
              disabled
              :items="groups"
              item-title="name"
              item-value="name"
              :return-object="false"
              :label="$t('group.user-group')"
              :rules="[validators.required]"
            />
          </v-col>
          <v-col
            cols="12"
            sm="6"
          >
            <v-select
              v-if="households"
              v-model="user.household"
              :items="households"
              item-title="name"
              item-value="name"
              :return-object="false"
              :label="$t('household.user-household')"
              :rules="[validators.required]"
            />
          </v-col>
        </v-row>

        <AutoForm
          v-model="user"
          :items="userForm"
          update-mode
          :disabled-fields="disabledFields"
        />
        <template #actions>
          <v-btn
            type="submit"
            color="primary"
            variant="flat"
            :prepend-icon="$globals.icons.save"
          >
            {{ $t("admin.save-user") }}
          </v-btn>
        </template>
      </SettingsSection>
    </v-form>

    <SettingsSection
      v-if="!userError"
      class="mt-5"
      :icon="$globals.icons.lock"
      tint="lavender"
      :title="$t('user.reset-password')"
      :description="$t('admin.password-reset-description')"
    >
      <v-btn
        v-if="!resetUrl"
        variant="tonal"
        color="primary"
        :loading="generatingToken"
        :prepend-icon="$globals.icons.link"
        @click.prevent="handlePasswordReset"
      >
        {{ $t("user.generate-password-reset-link") }}
      </v-btn>
      <div
        v-else
        class="sp-admin-detail__reset"
      >
        <code class="sp-admin-detail__link">{{ resetUrl }}</code>
        <div class="sp-admin-detail__reset-actions">
          <v-btn
            variant="text"
            @click="resetUrl = ''"
          >
            {{ $t("general.close") }}
          </v-btn>
          <v-spacer />
          <v-btn
            v-if="user.email"
            variant="outlined"
            :prepend-icon="$globals.icons.email"
            @click="sendResetEmail"
          >
            {{ $t("admin.email-it") }}
          </v-btn>
          <AppButtonCopy
            :icon="false"
            color="primary"
            :copy-text="resetUrl"
          />
        </div>
      </div>
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import { useAdminApi, useUserApi } from "~/composables/api";
import { useGroups } from "~/composables/use-groups";
import { useAdminHouseholds } from "~/composables/use-households";
import { alert } from "~/composables/use-toast";
import { useUserForm } from "~/composables/use-users";
import { validators } from "~/composables/use-validators";
import type { UserOut } from "~/lib/api/types/user";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import SettingsIdChip from "~/components/Domain/Settings/SettingsIdChip.vue";

definePageMeta({
  layout: "admin",
});

const { userForm } = useUserForm();
const { groups } = useGroups();
const { useHouseholdsInGroup } = useAdminHouseholds();
const i18n = useI18n();
const route = useRoute();

const userId = route.params.id as string;

// ==============================================
// New User Form

const refNewUserForm = ref<VForm | null>(null);

const adminApi = useAdminApi();

const user = ref<UserOut | null>(null);
const households = useHouseholdsInGroup(computed(() => user.value?.groupId || ""));

const disabledFields = computed(() => {
  const fields: string[] = [];
  if (user.value?.authMethod !== "Spork") {
    fields.push("admin");
  }
  if (user.value?.admin) {
    fields.push("canManageHousehold", "canManage", "advanced");
  }
  if (user.value?.admin) {
    fields.push("canOrganize", "canInvite");
  }
  return fields;
});

watch(
  () => user.value?.admin,
  (isAdmin, wasAdmin) => {
    if (!user.value) {
      return;
    }
    if (isAdmin && !wasAdmin) {
      user.value.canManageHousehold = true;
      user.value.canManage = true;
      user.value.canOrganize = true;
      user.value.canInvite = true;
      user.value.advanced = true;
    }
    else if (!isAdmin && wasAdmin) {
      user.value.canManageHousehold = false;
      user.value.canManage = false;
      user.value.canOrganize = false;
      user.value.canInvite = false;
      user.value.advanced = false;
    }
  },
);

const userError = ref(false);

const resetUrl = ref<string | null>(null);
const generatingToken = ref(false);

onMounted(async () => {
  const { data, error } = await adminApi.users.getOne(userId);

  if (error?.response?.status === 404) {
    alert.error(i18n.t("user.user-not-found"));
    userError.value = true;
  }

  if (data) {
    user.value = data;
  }
});

async function handleSubmit() {
  if (!refNewUserForm.value?.validate() || user.value === null) return;

  const { response, data } = await adminApi.users.updateOne(user.value.id, user.value);

  if (response?.status === 200 && data) {
    user.value = data;
  }
}

async function handlePasswordReset() {
  if (user.value === null) return;
  generatingToken.value = true;

  const { response, data } = await adminApi.users.generatePasswordResetToken({ email: user.value.email });

  if (response?.status === 201 && data) {
    const token: string = data.token;
    resetUrl.value = `${window.location.origin}/reset-password/?token=${token}`;
  }

  generatingToken.value = false;
}

const userApi = useUserApi();
async function sendResetEmail() {
  if (!user.value?.email) return;
  const { response } = await userApi.email.sendForgotPassword({ email: user.value.email });
  if (response && response.status === 200) {
    alert.success(i18n.t("profile.email-sent"));
  }
  else {
    alert.error(i18n.t("profile.error-sending-email"));
  }
}
</script>

<style scoped>
.sp-admin-detail {
  max-width: 860px;
  padding-bottom: 40px;
}

.sp-admin-detail__avatar {
  box-shadow:
    0 0 0 4px var(--sp-surface),
    var(--sp-shadow-md);
}

.sp-admin-detail__facts {
  margin: 0 0 16px;
}

.sp-admin-detail__facts dt {
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.sp-admin-detail__facts dd {
  margin: 4px 0 0;
}

.sp-admin-detail__link {
  display: block;
  padding: 12px 14px;
  border-radius: var(--sp-radius-sm);
  background: var(--sp-foam);
  border: 1px dashed var(--sp-line-strong);
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.8125rem;
  word-break: break-all;
  user-select: all;
}

.sp-admin-detail__reset-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
}

@media (max-width: 599.98px) {
  .sp-admin-detail__avatar {
    width: 60px !important;
    height: 60px !important;
  }
}
</style>
