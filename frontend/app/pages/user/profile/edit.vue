<template>
  <v-container class="sp-profile-edit">
    <SettingsPageHeader
      :eyebrow="$t('profile.about-you')"
      :title="$t('profile.user-settings')"
      image="/svgs/manage-profile.svg"
    >
      {{ $t('profile.user-settings-description') }}
    </SettingsPageHeader>

    <!-- Profile -->
    <SettingsSection
      class="mt-2"
      :icon="$globals.icons.user"
      :title="$t('profile.personal-information')"
      :description="$t('profile.personal-information-description')"
    >
      <div class="sp-photo">
        <div class="sp-photo__frame">
          <UserAvatar
            :tooltip="false"
            size="88"
            :user-id="userCopy.id!"
          />
        </div>
        <div class="sp-photo__text">
          <p class="sp-photo__title">
            {{ $t('profile.profile-photo') }}
          </p>
          <p class="sp-photo__hint">
            {{ $t('profile.profile-photo-hint') }}
          </p>
          <AppButtonUpload
            file-name="profile"
            accept="image/*"
            :url="`/api/users/${userCopy.id}/image`"
            @uploaded="auth.getSession()"
          >
            <template #default="{ isSelecting, onButtonClick }">
              <v-btn
                variant="tonal"
                color="primary"
                class="mt-2"
                :loading="isSelecting"
                :prepend-icon="$globals.icons.upload"
                @click="onButtonClick"
              >
                {{ $t('profile.change-photo') }}
              </v-btn>
            </template>
          </AppButtonUpload>
        </div>
      </div>

      <v-form
        ref="userUpdate"
        class="sp-fields"
        @submit.prevent="updateUser"
      >
        <v-text-field
          v-model="userCopy.username"
          :label="$t('user.username')"
          :prepend-inner-icon="$globals.icons.user"
          autocomplete="username"
          required
          validate-on="blur"
        />
        <v-text-field
          v-model="userCopy.fullName"
          :label="$t('user.full-name')"
          autocomplete="name"
          required
          validate-on="blur"
        />
        <v-text-field
          v-model="userCopy.email"
          :label="$t('user.email')"
          :prepend-inner-icon="$globals.icons.email"
          :rules="[validators.required, validators.email]"
          autocomplete="email"
          type="email"
          validate-on="blur"
          required
        />
      </v-form>
      <template #actions>
        <v-btn
          color="primary"
          variant="flat"
          :prepend-icon="$globals.icons.save"
          @click="updateUser"
        >
          {{ $t('profile.save-profile') }}
        </v-btn>
      </template>
    </SettingsSection>

    <!-- Password -->
    <SettingsSection
      v-if="$appInfo.allowPasswordLogin"
      :icon="$globals.icons.lock"
      tint="lavender"
      :title="$t('settings.change-password')"
      :description="$t('profile.change-password-description')"
    >
      <v-form
        ref="passChange"
        class="sp-fields"
        @submit.prevent="updatePassword"
      >
        <v-text-field
          v-model="password.current"
          :label="$t('user.current-password')"
          validate-on="blur"
          autocomplete="current-password"
          :type="showPassword ? 'text' : 'password'"
          :rules="[validators.minLength(1)]"
        />
        <v-text-field
          v-model="password.newOne"
          :label="$t('user.new-password')"
          autocomplete="new-password"
          :type="showPassword ? 'text' : 'password'"
          :rules="[validators.minLength(8)]"
        />
        <v-text-field
          v-model="password.newTwo"
          :label="$t('user.confirm-password')"
          :rules="[password.newOne === password.newTwo || $t('user.password-must-match')]"
          autocomplete="new-password"
          validate-on="blur"
          :type="showPassword ? 'text' : 'password'"
        />
        <UserPasswordStrength v-model="password.newOne" />
        <v-checkbox
          v-model="showPassword"
          :label="$t('profile.show-passwords')"
          density="compact"
          hide-details
          class="mt-1"
        />
      </v-form>
      <template #actions>
        <v-btn
          color="primary"
          variant="flat"
          :prepend-icon="$globals.icons.lock"
          :disabled="!passwordsMatch || password.current.length < 1"
          @click="updatePassword"
        >
          {{ $t('settings.change-password') }}
        </v-btn>
      </template>
    </SettingsSection>

    <!-- Preferences -->
    <SettingsSection
      :icon="$globals.icons.cog"
      tint="matcha"
      :title="$t('profile.preferences')"
      :description="$t('profile.preferences-description')"
    >
      <v-combobox
        v-model="selectedDefaultActivity"
        :label="$t('user.default-activity')"
        :items="activityOptions"
        :hint="$t('user.default-activity-hint')"
        validate-on="blur"
        persistent-hint
        class="mb-2"
      />
      <SettingsSwitchRow
        v-model="userCopy.showAnnouncements"
        :label="$t('announcements.show-announcements-from-spork')"
        :description="$t('profile.show-announcements-description')"
        @update:model-value="updateUser"
      />
      <SettingsSwitchRow
        v-model="userCopy.advanced"
        :label="$t('profile.show-advanced')"
        :description="$t('profile.show-advanced-hint')"
        @update:model-value="updateUser"
      />
    </SettingsSection>

    <nav class="sp-profile-edit__links">
      <NuxtLink
        to="/group"
        class="sp-profile-edit__link"
      >
        {{ $t('profile.looking-for-privacy-settings') }}
      </NuxtLink>
      <v-btn
        variant="text"
        :prepend-icon="$globals.icons.backArrow"
        to="/user/profile"
        exact
      >
        {{ $t('profile.back-to-profile') }}
      </v-btn>
    </nav>
  </v-container>
</template>

<script setup lang="ts">
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import { useUserApi } from "~/composables/api";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import UserPasswordStrength from "~/components/Domain/User/UserPasswordStrength.vue";
import { validators } from "~/composables/use-validators";
import { useUserActivityPreferences } from "~/composables/use-users/preferences";
import useDefaultActivity from "~/composables/use-default-activity";
import { ActivityKey } from "~/lib/api/types/activity";
import type { UserBase } from "~/lib/api/types/user";
import type { VForm } from "~/types/auto-forms";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import SettingsSwitchRow from "~/components/Domain/Settings/SettingsSwitchRow.vue";

definePageMeta({
  middleware: ["auth"],
});

const i18n = useI18n();
const auth = useSporkAuth();
const { getDefaultActivityLabels, getActivityLabel, getActivityKey } = useDefaultActivity();
const user = computed(() => auth.user.value);

useSeoMeta({
  title: i18n.t("settings.profile"),
});

const activityPreferences = useUserActivityPreferences();
const activityOptions = getDefaultActivityLabels(i18n);
const selectedDefaultActivity = ref(getActivityLabel(i18n, activityPreferences.value.defaultActivity));
watch(selectedDefaultActivity, () => {
  activityPreferences.value.defaultActivity = getActivityKey(i18n, selectedDefaultActivity.value) ?? ActivityKey.RECIPES;
});

const userCopy = ref({ ...user.value });
watch(user, () => {
  userCopy.value = { ...user.value };
});

const api = useUserApi();
const showPassword = ref(false);
const password = reactive({
  current: "",
  newOne: "",
  newTwo: "",
});

const passwordsMatch = computed(() => password.newOne === password.newTwo && password.newOne.length > 0);

const userUpdate = ref<VForm | null>(null);

async function updateUser() {
  const { valid } = (await userUpdate.value?.validate()) ?? { valid: false };
  if (!valid) return;

  const userData = userCopy.value;
  if (!userData?.id || !userData.email) return;

  const updatePayload: UserBase = {
    id: userData.id,
    username: userData.username,
    fullName: userData.fullName,
    email: userData.email,
    authMethod: userData.authMethod,
    admin: userData.admin,
    group: userData.group,
    household: userData.household,
    showAnnouncements: userData.showAnnouncements,
    advanced: userData.advanced,
    canInvite: userData.canInvite,
    canManage: userData.canManage,
    canManageHousehold: userData.canManageHousehold,
    canOrganize: userData.canOrganize,
  };

  const { response } = await api.users.updateOne(userData.id, updatePayload);
  if (response?.status === 200) {
    auth.getSession();
  }
}

async function updatePassword() {
  if (!userCopy.value?.id || !passwordsMatch.value || password.current.length < 1) {
    return;
  }
  const { response } = await api.users.changePassword({
    currentPassword: password.current,
    newPassword: password.newOne,
  });

  if (response?.status === 200) {
    // The new password invalidates this session server-side, so end it here rather than letting the
    // next request fail its way to the login page.
    await auth.signOut();
  }
}
</script>

<style scoped>
.sp-profile-edit {
  max-width: 760px;
  padding-bottom: 40px;
}

.sp-photo {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 22px;
  padding: 16px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}

.sp-photo__frame {
  flex: none;
  border-radius: 50%;
  box-shadow:
    0 0 0 4px var(--sp-surface),
    0 0 0 9px var(--sp-primary-soft);
  margin: 9px;
}

.sp-photo__text {
  min-width: 0;
}

.sp-photo__title {
  font-weight: 800;
}

.sp-photo__hint {
  margin-top: 2px;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.sp-fields {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.sp-profile-edit__links {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 24px;
}

.sp-profile-edit__link {
  font-weight: 700;
  color: var(--sp-primary-ink);
  text-decoration-thickness: 1.5px;
  text-underline-offset: 0.2em;
}

@media (max-width: 599.98px) {
  .sp-photo {
    gap: 14px;
    padding: 12px;
  }

  .sp-profile-edit__links {
    flex-direction: column-reverse;
  }
}
</style>
