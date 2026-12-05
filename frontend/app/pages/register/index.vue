<template>
  <AppAuthCard
    wide
    :eyebrow="$t('user-registration.welcome-eyebrow')"
    :title="$t('user-registration.user-registration')"
  >
    <div class="sp-register">
      <template v-if="state.ctx.state === States.Initial">
        <div class="sp-register__choices">
          <button
            type="button"
            class="sp-choice sp-stagger-item"
            style="--i: 0"
            @click="initial.joinGroup"
          >
            <span class="sp-icon-tile sp-choice__tile">
              <v-icon
                :icon="$globals.icons.group"
                size="26"
              />
            </span>
            <span class="sp-choice__title">{{ $t("user-registration.join-a-group") }}</span>
          </button>
          <button
            type="button"
            class="sp-choice sp-stagger-item"
            style="--i: 1"
            @click="initial.createGroup"
          >
            <span class="sp-icon-tile sp-icon-tile--matcha sp-choice__tile">
              <v-icon
                :icon="$globals.icons.user"
                size="26"
              />
            </span>
            <span class="sp-choice__title">{{ $t("user-registration.create-a-new-group") }}</span>
          </button>
        </div>
      </template>

      <template v-else-if="state.ctx.state === States.ProvideToken">
        <div class="sp-register__step">
          <v-card-title>
            <v-icon
              size="large"
              class="mr-3"
            >
              {{ $globals.icons.group }}
            </v-icon>
            <span> {{ $t("user-registration.join-a-group") }} </span>
          </v-card-title>
          <v-divider />
          <v-card-text>
            {{ $t("user-registration.provide-registration-token-description") }}
            <v-form
              ref="domTokenForm"
              class="mt-4"
              @submit.prevent
            >
              <v-text-field
                v-model="token"
                v-bind="inputAttrs"
                :label="$t('group.group-token')"
                :rules="[validators.required]"
              />
            </v-form>
          </v-card-text>
          <v-card-actions class="mt-auto justify-space-between">
            <BaseButton
              cancel
              @click="state.back"
            >
              <template #icon>
                {{ $globals.icons.back }}
              </template>
              {{ $t("general.back") }}
            </BaseButton>
            <BaseButton
              icon-right
              :disabled="!isTokenValid"
              @click="provideToken.next"
            >
              <template #icon>
                {{ $globals.icons.forward }}
              </template>
              {{ $t("general.next") }}
            </BaseButton>
          </v-card-actions>
        </div>
      </template>

      <template v-else-if="state.ctx.state === States.ProvideGroupDetails">
        <div class="sp-register__step">
          <v-card-title>
            <v-icon
              size="large"
              class="mr-3"
            >
              {{ $globals.icons.group }}
            </v-icon>
            <span> {{ $t("user-registration.group-details") }}</span>
          </v-card-title>
          <v-card-text>
            {{ $t("user-registration.group-details-description") }}
          </v-card-text>
          <v-divider />
          <v-card-text>
            <v-form
              ref="domGroupForm"
              v-model="isGroupFormValid"
              @submit.prevent
            >
              <v-text-field
                v-model="groupDetails.groupName.value"
                v-bind="inputAttrs"
                :label="$t('group.group-name')"
                :rules="[validators.required]"
                :error-messages="groupErrorMessages"
                @blur="validGroupName"
              />
              <div class="mt-n4 px-2">
                <v-checkbox
                  v-model="groupDetails.groupPrivate.value"
                  hide-details
                  :label="$t('group.settings.keep-my-recipes-private')"
                />
                <p class="text-caption mt-1">
                  {{ $t("group.settings.keep-my-recipes-private-description") }}
                </p>
                <v-checkbox
                  v-model="groupDetails.groupSeed.value"
                  hide-details
                  :label="$t('data-pages.seed-data')"
                />
                <p class="text-caption mt-1">
                  {{ $t("user-registration.use-seed-data-description") }}
                </p>
              </div>
            </v-form>
          </v-card-text>
          <v-card-actions class="justify-space-between">
            <BaseButton
              cancel
              @click="state.back"
            >
              <template #icon>
                {{ $globals.icons.back }}
              </template>
              {{ $t("general.back") }}
            </BaseButton>
            <BaseButton
              icon-right
              :disabled="!isGroupFormValid || !groupNameValid"
              @click="groupDetails.next"
            >
              <template #icon>
                {{ $globals.icons.forward }}
              </template>
              {{ $t("general.next") }}
            </BaseButton>
          </v-card-actions>
        </div>
      </template>

      <template v-else-if="state.ctx.state === States.ProvideAccountDetails">
        <div class="sp-register__step">
          <UserRegistrationForm v-model="isAccountFormValid" />
          <v-card-actions class="justify-space-between">
            <BaseButton
              cancel
              @click="state.back"
            >
              <template #icon>
                {{ $globals.icons.back }}
              </template>
              {{ $t("general.back") }}
            </BaseButton>
            <BaseButton
              icon-right
              :disabled="!isAccountFormValid"
              @click="accountDetailsNext"
            >
              <template #icon>
                {{ $globals.icons.forward }}
              </template>
              {{ $t("general.next") }}
            </BaseButton>
          </v-card-actions>
        </div>
      </template>

      <template v-else-if="state.ctx.state === States.Confirmation">
        <div class="sp-register__step">
          <v-card-title class="mb-0 pb-0">
            <v-icon
              size="large"
              class="mr-3"
            >
              {{ $globals.icons.user }}
            </v-icon>
            <span>{{ $t("general.confirm") }}</span>
          </v-card-title>
          <v-list>
            <template v-for="(item, idx) in confirmationData">
              <v-list-item
                v-if="item.display"
                :key="idx"
              >
                <v-list-item-title> {{ item.text }} </v-list-item-title>
                <v-list-item-subtitle> {{ item.value }} </v-list-item-subtitle>
              </v-list-item>
              <v-divider
                v-if="idx !== confirmationData.length - 1"
                :key="`divider-${idx}`"
              />
            </template>
          </v-list>

          <v-card-actions class="justify-space-between">
            <BaseButton
              cancel
              @click="state.back"
            >
              <template #icon>
                {{ $globals.icons.back }}
              </template>
              {{ $t("general.back") }}
            </BaseButton>
            <BaseButton @click="submitRegistration">
              <template #icon>
                {{ $globals.icons.check }}
              </template>
              {{ $t("general.submit") }}
            </BaseButton>
          </v-card-actions>
        </div>
      </template>
    </div>

    <template #footer>
      <v-btn
        variant="text"
        :prepend-icon="$globals.icons.arrowLeftBold"
        to="/login"
      >
        {{ $t("user.login") }}
      </v-btn>
    </template>
  </AppAuthCard>
</template>

<script setup lang="ts">
import { States, RegistrationType, useRegistration } from "./states";
import { useUserRegistrationForm } from "~/composables/use-users/user-registration-form";
import { useRouteQuery } from "~/composables/use-router";
import { validators, useAsyncValidator } from "~/composables/use-validators";
import { useUserApi } from "~/composables/api";
import { alert } from "~/composables/use-toast";
import type { UserRegistrationCreate } from "~/lib/api/types/user";
import { usePublicApi } from "~/composables/api/api-client";
import { useLocales } from "~/composables/use-locales";
import UserRegistrationForm from "~/components/Domain/User/UserRegistrationForm.vue";
import type { VForm } from "~/types/auto-forms";

definePageMeta({
  layout: "blank",
});

const inputAttrs = {
  variant: "filled",
  validateOnBlur: true,
};

const i18n = useI18n();

// Registration Context
const state = useRegistration();

// Handle Token URL / Initialization
const token = useRouteQuery("token");
function initialUser() {
  return false;
}
onMounted(() => {
  if (token.value) {
    state.setState(States.ProvideAccountDetails);
    state.setType(RegistrationType.JoinGroup);
  }
  if (initialUser()) {
    state.setState(States.ProvideGroupDetails);
    state.setType(RegistrationType.InitialGroup);
  }
});

// Initial
const initial = {
  createGroup: () => {
    state.setState(States.ProvideGroupDetails);
    state.setType(RegistrationType.CreateGroup);
    if (token.value != null) {
      token.value = null;
    }
  },
  joinGroup: () => {
    state.setState(States.ProvideToken);
    state.setType(RegistrationType.JoinGroup);
  },
};

// Provide Token
const domTokenForm = ref<VForm | null>(null);
function validateToken() {
  return Boolean(token.value && token.value.trim());
}
const isTokenValid = computed(() => validateToken());
const provideToken = {
  next: async () => {
    if (!await safeValidate(domTokenForm as Ref<VForm>)) {
      return;
    }
    if (validateToken()) {
      state.setState(States.ProvideAccountDetails);
    }
  },
};

// Provide Group Details
const publicApi = usePublicApi();
const domGroupForm = ref<VForm | null>(null);
const isGroupFormValid = ref(false);
const groupName = ref("");
const groupSeed = ref(false);
const groupPrivate = ref(false);
const groupErrorMessages = ref<string[]>([]);
const { validate: validGroupName, valid: groupNameValid } = useAsyncValidator(
  groupName,
  (v: string) => publicApi.validators.group(v),
  i18n.t("validation.group-name-is-taken"),
  groupErrorMessages,
);
async function validateGroup() {
  if (!groupName.value || !groupName.value.trim()) {
    groupErrorMessages.value = [i18n.t("validators.required")];
    return false;
  }
  groupErrorMessages.value = [];
  await validGroupName();

  if (!groupNameValid.value) {
    return false;
  }

  return true;
}
const groupDetails = {
  groupName,
  groupSeed,
  groupPrivate,
  next: async () => {
    if (!await validateGroup()) {
      return;
    }
    state.setState(States.ProvideAccountDetails);
  },
};

const isAccountFormValid = ref(false);
const {
  accountDetails,
  credentials,
  safeValidate,
} = useUserRegistrationForm();
async function accountDetailsNext() {
  if (!await accountDetails.validate()) {
    return;
  }
  state.setState(States.Confirmation);
}

// Locale
const { locale } = useLocales();

// Confirmation
const confirmationData = computed(() => {
  return [
    {
      display: state.ctx.type === RegistrationType.CreateGroup,
      text: i18n.t("group.group"),
      value: groupName.value,
    },
    {
      display: state.ctx.type === RegistrationType.CreateGroup,
      text: i18n.t("data-pages.seed-data"),
      value: groupSeed.value ? i18n.t("general.yes") : i18n.t("general.no"),
    },
    {
      display: state.ctx.type === RegistrationType.CreateGroup,
      text: i18n.t("group.settings.keep-my-recipes-private"),
      value: groupPrivate.value ? i18n.t("general.yes") : i18n.t("general.no"),
    },
    {
      display: true,
      text: i18n.t("user.email"),
      value: accountDetails.email.value,
    },
    {
      display: true,
      text: i18n.t("user.full-name"),
      value: accountDetails.fullName.value,
    },
    {
      display: true,
      text: i18n.t("user.username"),
      value: accountDetails.username.value,
    },
    {
      display: true,
      text: i18n.t("user.enable-advanced-content"),
      value: accountDetails.advancedOptions.value ? i18n.t("general.yes") : i18n.t("general.no"),
    },
  ];
});

const api = useUserApi();
const router = useRouter();
async function submitRegistration() {
  const payload: UserRegistrationCreate = {
    email: accountDetails.email.value,
    username: accountDetails.username.value,
    fullName: accountDetails.fullName.value,
    password: credentials.password1.value,
    passwordConfirm: credentials.password2.value,
    locale: locale.value,
    advanced: accountDetails.advancedOptions.value,
  };
  if (state.ctx.type === RegistrationType.CreateGroup) {
    payload.group = groupName.value;
    payload.private = groupPrivate.value;
    payload.seedData = groupSeed.value;
  }
  else {
    payload.groupToken = token.value;
  }
  const { response, error } = await api.register.register(payload);
  if (response?.status === 201) {
    accountDetails.reset();
    credentials.reset();
    alert.success(i18n.t("user-registration.registration-success"));
    router.push("/login");
  }
  // The Axios interceptor already shows detail.message errors.
  else if (!error?.response?.data?.detail?.message) {
    alert.error(i18n.t("events.something-went-wrong"));
  }
}
</script>

<style lang="css" scoped>
.sp-register__choices {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 14px;
  padding: 4px 0 8px;
}

.sp-choice {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  min-height: 150px;
  padding: 22px 16px;
  border-radius: var(--sp-radius-lg);
  border: 1.5px dashed var(--sp-line-strong);
  background: var(--sp-bg);
  color: var(--sp-ink);
  font: inherit;
  cursor: pointer;
  transition:
    transform var(--sp-dur) var(--sp-ease-pop),
    border-color var(--sp-dur) var(--sp-ease-out),
    background-color var(--sp-dur) var(--sp-ease-out);
}

.sp-choice:hover,
.sp-choice:focus-visible {
  border-color: var(--sp-primary);
  border-style: solid;
  background: var(--sp-surface);
  transform: translateY(var(--sp-lift)) rotate(var(--sp-tilt));
}

.sp-choice:active {
  transform: scale(var(--sp-press-scale));
}

.sp-choice__tile {
  width: 56px;
  height: 56px;
  border-radius: 18px;
}

.sp-choice__title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.25rem;
}

.sp-register__step :deep(.v-card-title) {
  display: flex;
  align-items: center;
  padding-inline: 0;
  white-space: normal;
}

.sp-register__step :deep(.v-card-text) {
  padding-inline: 0;
}

.sp-register__step :deep(.v-card-actions) {
  padding-inline: 0;
}
</style>
