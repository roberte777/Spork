<template>
  <v-container class="sp-admin-detail">
    <SettingsPageHeader
      :eyebrow="$t('admin.eyebrow')"
      :title="$t('user.admin-user-creation')"
      image="/svgs/manage-profile.svg"
      tint="lavender"
    >
      {{ $t('admin.create-user-description') }}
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
      ref="refNewUserForm"
      @submit.prevent="handleSubmit"
    >
      <SettingsSection
        :icon="$globals.icons.accountPlusOutline"
        tint="lavender"
        :title="$t('admin.new-user')"
        :description="$t('admin.new-user-description')"
        sticky-actions
      >
        <v-row dense>
          <v-col
            cols="12"
            sm="6"
          >
            <v-select
              v-model="selectedGroup"
              :items="groups || []"
              item-title="name"
              return-object
              :label="$t('group.user-group')"
              :rules="[validators.required]"
            />
          </v-col>
          <v-col
            cols="12"
            sm="6"
          >
            <v-select
              v-model="newUserData.household"
              :disabled="!selectedGroup"
              :items="households"
              item-title="name"
              item-value="name"
              :label="$t('household.user-household')"
              :hint="selectedGroup ? '' : $t('group.you-must-select-a-group-before-selecting-a-household')"
              persistent-hint
              :rules="[validators.required]"
            />
          </v-col>
        </v-row>
        <AutoForm
          v-model="newUserData"
          :items="userForm"
          :disabled-fields="disabledFields"
        />
        <template #actions>
          <v-btn
            type="submit"
            color="primary"
            variant="flat"
            :prepend-icon="$globals.icons.createAlt"
          >
            {{ $t("admin.create-user") }}
          </v-btn>
        </template>
      </SettingsSection>
    </v-form>
  </v-container>
</template>

<script setup lang="ts">
import { useAdminApi } from "~/composables/api";
import { useGroups } from "~/composables/use-groups";
import { useUserForm } from "~/composables/use-users";
import { validators } from "~/composables/use-validators";
import type { GroupOut, UserIn } from "~/lib/api/types/user";
import type { VForm } from "~/types/auto-forms";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";

definePageMeta({
  layout: "admin",
});
const { userForm } = useUserForm();
const { groups } = useGroups();
const router = useRouter();

const refNewUserForm = ref<VForm | null>(null);
const adminApi = useAdminApi();

const selectedGroup = ref<GroupOut | undefined>(undefined);
const households = computed(() => selectedGroup.value?.households || []);

const newUserData = ref({
  username: "",
  fullName: "",
  email: "",
  admin: false,
  group: computed(() => selectedGroup.value?.name || ""),
  household: "",
  advanced: false,
  canInvite: false,
  canManage: false,
  canOrganize: false,
  password: "",
  authMethod: "Spork",
});

const disabledFields = computed(() => {
  const fields: string[] = [];
  if (newUserData.value.admin) {
    fields.push("canManageHousehold", "canManage", "advanced");
  }
  if (newUserData.value.admin) {
    fields.push("canOrganize", "canInvite");
  }
  return fields;
});

watch(
  () => newUserData.value.admin,
  (isAdmin, wasAdmin) => {
    if (isAdmin && !wasAdmin) {
      newUserData.value.canManageHousehold = true;
      newUserData.value.canManage = true;
      newUserData.value.canOrganize = true;
      newUserData.value.canInvite = true;
      newUserData.value.advanced = true;
    }
    else if (!isAdmin && wasAdmin) {
      newUserData.value.canManageHousehold = false;
      newUserData.value.canManage = false;
      newUserData.value.canOrganize = false;
      newUserData.value.canInvite = false;
      newUserData.value.advanced = false;
    }
  },
);

async function handleSubmit() {
  const { valid } = (await refNewUserForm.value?.validate()) ?? {
    valid: false,
  };

  if (!valid) return;

  const { response } = await adminApi.users.createOne(
    newUserData.value as UserIn,
  );

  if (response?.status === 201) {
    router.push("/admin/manage/users");
  }
}
</script>

<style lang="scss" scoped></style>
