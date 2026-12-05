<template>
  <BaseDialog
    v-model="inviteDialog"
    :title="$t('profile.get-invite-link')"
    :icon="$globals.icons.accountPlusOutline"
    color="primary"
    :loading="loading"
    disable-submit-on-enter
  >
    <v-form
      ref="inviteForm"
      class="sp-invite"
      @submit.prevent="submitInvite"
    >
      <template v-if="(groups && groups.length) || (households && households.length)">
        <v-select
          v-if="groups && groups.length"
          v-model="selectedGroup"
          :items="groups"
          item-title="name"
          item-value="id"
          :return-object="false"
          :label="$t('group.user-group')"
          :rules="[validators.required]"
        />
        <v-select
          v-if="households && households.length"
          v-model="selectedHousehold"
          :items="filteredHouseholds"
          item-title="name"
          item-value="id"
          :return-object="false"
          :label="$t('household.user-household')"
          :rules="[validators.required]"
        />
      </template>

      <section class="sp-invite__block">
        <p class="sp-invite__title">
          {{ $t('profile.share-the-link') }}
        </p>
        <p class="sp-invite__hint">
          {{ $t('profile.share-the-link-hint') }}
          <template v-if="!generatedSignupLink && groups && groups.length">
            {{ $t('profile.choose-group-for-link') }}
          </template>
        </p>
        <div class="sp-invite__link">
          <code class="sp-invite__code">{{ generatedSignupLink || '…' }}</code>
          <AppButtonCopy
            :icon="false"
            color="primary"
            :copy-text="generatedSignupLink"
          />
        </div>
      </section>

      <section class="sp-invite__block">
        <p class="sp-invite__title">
          {{ $t('profile.or-send-by-email') }}
        </p>
        <v-text-field
          v-model="sendTo"
          :label="$t('user.email')"
          :prepend-inner-icon="$globals.icons.email"
          :rules="[validators.email]"
          type="email"
        />
      </section>
      <!-- Lets Enter submit even when the selects make this a multi-field form; @submit.prevent keeps it in-page -->
      <button
        type="submit"
        class="d-sr-only"
        tabindex="-1"
        aria-hidden="true"
      />
    </v-form>
    <template #custom-card-action>
      <BaseButton
        :disabled="!validEmail"
        :loading="loading"
        :icon="$globals.icons.email"
        @click="sendInvite"
      >
        {{ $t("group.invite") }}
      </BaseButton>
    </template>
  </BaseDialog>
</template>

<script setup lang="ts">
import { useUserApi } from "@/composables/api";
import BaseDialog from "~/components/global/BaseDialog.vue";
import AppButtonCopy from "~/components/global/AppButtonCopy.vue";
import BaseButton from "~/components/global/BaseButton.vue";
import { validators } from "~/composables/use-validators";
import { alert } from "~/composables/use-toast";
import type { VForm } from "~/types/auto-forms";
import type { GroupOut } from "~/lib/api/types/user";
import type { HouseholdOut } from "~/lib/api/types/household";
import { useGroups } from "~/composables/use-groups";
import { useAdminHouseholds } from "~/composables/use-households";

const inviteDialog = defineModel<boolean>("modelValue", { type: Boolean, default: false });

const i18n = useI18n();
const auth = useSporkAuth();

const isAdmin = computed(() => auth.user.value?.admin);
const token = ref("");
const selectedGroup = ref<string | null>(null);
const selectedHousehold = ref<string | null>(null);
const groups = ref<GroupOut[]>([]);
const households = ref<HouseholdOut[]>([]);
const api = useUserApi();

const fetchGroupsAndHouseholds = () => {
  if (isAdmin.value) {
    const groupsResponse = useGroups();
    const householdsResponse = useAdminHouseholds();
    watchEffect(() => {
      groups.value = groupsResponse.groups.value || [];
      households.value = householdsResponse.households.value || [];
    });
  }
};

async function getSignupLink(group: string | null = null, household: string | null = null) {
  const payload = (group && household) ? { uses: 1, group_id: group, household_id: household } : { uses: 1 };
  const { data } = await api.households.createInvitation(payload);
  if (data) {
    token.value = data.token;
  }
}

const filteredHouseholds = computed(() => {
  if (!selectedGroup.value) return [];
  return households.value?.filter(household => household.groupId === selectedGroup.value);
});

function constructLink(tokenVal: string) {
  return tokenVal ? `${window.location.origin}/register?token=${tokenVal}` : "";
}

const generatedSignupLink = computed(() => constructLink(token.value));

// Email Invitation
const state = reactive({
  loading: false,
  sendTo: "",
});
const { loading, sendTo } = toRefs(state);

async function sendInvite() {
  state.loading = true;
  if (!token.value) {
    await getSignupLink(selectedGroup.value, selectedHousehold.value);
  }
  const { data } = await api.email.sendInvitation({
    email: state.sendTo,
    token: token.value,
  });

  if (data && data.success) {
    alert.success(i18n.t("profile.email-sent"));
  }
  else {
    alert.error(i18n.t("profile.error-sending-email"));
  }
  state.loading = false;
  inviteDialog.value = false;
}

const validEmail = computed(() => {
  if (sendTo.value === "") return false;
  const valid = validators.email(sendTo.value);
  return valid === true;
});

// Enter sends only when the whole form is valid, so an admin can't skip the group and household
const inviteForm = ref<VForm | null>(null);

async function submitInvite() {
  if (!validEmail.value || loading.value) return;
  const validation = await inviteForm.value?.validate();
  if (validation && !validation.valid) return;
  await sendInvite();
}

// Watchers (replacing options API watchers)
watch(inviteDialog, (val) => {
  if (val && !isAdmin.value) {
    getSignupLink();
  }
});

watch(selectedHousehold, (newVal) => {
  if (newVal && selectedGroup.value) {
    getSignupLink(selectedGroup.value, selectedHousehold.value);
  }
});

// initial fetch
fetchGroupsAndHouseholds();
</script>

<style scoped>
.sp-invite {
  padding: 4px 24px 8px;
}

.sp-invite__block + .sp-invite__block {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 2px dashed var(--sp-line);
}

.sp-invite__title {
  font-weight: 800;
}

.sp-invite__hint {
  margin: 2px 0 10px;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.sp-invite__title + .v-input {
  margin-top: 10px;
}

.sp-invite__link {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.sp-invite__code {
  flex: 1 1 220px;
  min-width: 0;
  padding: 10px 12px;
  border-radius: var(--sp-radius-sm);
  background: var(--sp-foam);
  border: 1px dashed var(--sp-line-strong);
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.8125rem;
  word-break: break-all;
  user-select: all;
}
</style>
