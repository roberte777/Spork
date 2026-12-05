<template>
  <div class="sp-setup">
    <div class="sp-setup__card">
      <BaseAwning :stripes="21" />

      <!-- Progress: dots with labels on wide screens, "step x of y" and a bar on phones -->
      <nav
        class="sp-steps"
        :aria-label="$t('admin.setup.progress')"
      >
        <ol class="sp-steps__list">
          <li
            v-for="step in steps"
            :key="step.value"
            class="sp-steps__item"
            :class="{
              'sp-steps__item--done': currentPage > step.value,
              'sp-steps__item--current': currentPage === step.value,
            }"
            :aria-current="currentPage === step.value ? 'step' : undefined"
          >
            <span class="sp-steps__dot">
              <v-icon
                v-if="currentPage > step.value"
                size="16"
                :icon="$globals.icons.check"
              />
              <template v-else>{{ step.value }}</template>
            </span>
            <span class="sp-steps__label">{{ step.title }}</span>
          </li>
        </ol>
        <p class="sp-steps__compact">
          {{ $t('admin.setup.step-of', { step: currentPage, total: steps.length }) }}
          <span class="sp-steps__compact-title">· {{ currentStep.title }}</span>
        </p>
        <div
          class="sp-steps__bar"
          aria-hidden="true"
        >
          <span
            class="sp-steps__bar-fill"
            :style="{ transform: `scaleX(${currentPage / steps.length})` }"
          />
        </div>
      </nav>

      <v-progress-linear
        v-if="isSubmitting && currentPage === Pages.CONFIRM"
        color="primary"
        indeterminate
      />

      <v-window
        v-model="currentPage"
        class="sp-setup__window"
        :touch="false"
      >
        <v-window-item
          v-for="step in steps"
          :key="step.value"
          :value="step.value"
          :eager="step.value === Pages.USER_INFO"
        >
          <section class="sp-setup__step">
            <header class="sp-setup__head">
              <div
                class="sp-setup__art"
                :class="[`sp-setup__art--${step.tint}`, { 'sp-setup__art--small': step.value !== Pages.LANDING }]"
              >
                <BaseDoodle
                  :name="step.doodle"
                  :size="step.value === Pages.LANDING ? 92 : 68"
                  animation="bob"
                />
                <BaseDoodle
                  name="sparkle"
                  :size="20"
                  tint="none"
                  animation="twinkle"
                  class="sp-setup__sparkle"
                />
              </div>
              <span class="sp-eyebrow">{{ step.eyebrow }}</span>
              <h1 class="sp-setup__title">
                {{ step.heading }}
              </h1>
              <BaseSquiggle
                class="sp-setup__squiggle"
                :width="92"
              />
              <p
                v-if="step.description"
                class="sp-setup__desc"
              >
                {{ step.description }}
              </p>
            </header>

            <!-- LANDING -->
            <div
              v-if="step.value === Pages.LANDING"
              class="sp-setup__landing"
            >
              <v-btn
                color="primary"
                variant="flat"
                size="large"
                class="sp-setup__begin"
                :append-icon="$globals.icons.arrowRightBold"
                @click="onNext"
              >
                {{ $t('admin.setup.lets-begin') }}
              </v-btn>
              <p class="sp-setup__or">
                {{ $t('admin.setup.previous-spork-instance') }}
              </p>
              <div class="sp-setup__alt">
                <v-btn
                  to="backups"
                  variant="outlined"
                  :prepend-icon="$globals.icons.backupRestore"
                >
                  {{ $t('settings.backup.restore-backup') }}
                </v-btn>
                <v-btn
                  :to="groupSlug ? `/g/${groupSlug}` : '/login'"
                  variant="text"
                >
                  {{ $t('admin.setup.already-set-up-bring-to-homepage') }}
                </v-btn>
              </div>
            </div>

            <!-- USER INFO -->
            <div
              v-else-if="step.value === Pages.USER_INFO"
              class="sp-setup__body"
            >
              <UserRegistrationForm hide-title />
            </div>

            <!-- COMMON SETTINGS -->
            <div
              v-else-if="step.value === Pages.PAGE_2"
              class="sp-setup__body"
            >
              <AutoForm
                v-model="commonSettings"
                :items="commonSettingsForm"
              />
            </div>

            <!-- AI PROVIDERS -->
            <div
              v-else-if="step.value === Pages.AI_PROVIDERS"
              class="sp-setup__body"
            >
              <GroupAIProviderSettingsEditor
                v-if="group?.aiProviderSettings"
                v-model="group.aiProviderSettings"
                hide-header
                @create="handleCreateProvider"
                @update="handleUpdateProvider"
                @delete="handleDeleteProvider"
              />
            </div>

            <!-- CONFIRMATION -->
            <div
              v-else-if="step.value === Pages.CONFIRM"
              class="sp-setup__body"
            >
              <dl class="sp-setup__summary">
                <template
                  v-for="(item, idx) in confirmationData"
                  :key="idx"
                >
                  <div
                    v-if="item.display"
                    class="sp-setup__summary-row"
                  >
                    <dt>{{ item.text }}</dt>
                    <dd>{{ item.value || '—' }}</dd>
                  </div>
                </template>
              </dl>
            </div>

            <!-- END -->
            <div
              v-else-if="step.value === Pages.END"
              class="sp-setup__body"
            >
              <EndPageContent />
            </div>
          </section>
        </v-window-item>
      </v-window>

      <!-- Back / next. Stays in reach at the bottom of the screen on phones. -->
      <footer
        v-if="currentPage !== Pages.LANDING"
        class="sp-setup__actions"
      >
        <v-btn
          variant="text"
          size="large"
          :disabled="isSubmitting"
          :prepend-icon="$globals.icons.backArrow"
          @click="onPrev"
        >
          {{ $t('general.back') }}
        </v-btn>
        <v-spacer />
        <v-btn
          v-if="currentPage === Pages.END"
          color="primary"
          variant="flat"
          size="large"
          :disabled="isSubmitting"
          :loading="isSubmitting"
          :prepend-icon="$globals.icons.home"
          @click="onFinish"
        >
          {{ $t('general.home') }}
        </v-btn>
        <v-btn
          v-else-if="currentPage === Pages.CONFIRM"
          color="primary"
          variant="flat"
          size="large"
          :disabled="isSubmitting"
          :loading="isSubmitting"
          :prepend-icon="$globals.icons.check"
          @click="onNext"
        >
          {{ $t('general.submit') }}
        </v-btn>
        <v-btn
          v-else
          color="primary"
          variant="flat"
          size="large"
          :disabled="isSubmitting"
          :loading="isSubmitting"
          :append-icon="$globals.icons.arrowRightBold"
          @click="onNext"
        >
          {{ $t('general.next') }}
        </v-btn>
      </footer>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useAdminApi, useUserApi } from "~/composables/api";
import { useLocales } from "~/composables/use-locales";
import { alert } from "~/composables/use-toast";
import { useUserRegistrationForm } from "~/composables/use-users/user-registration-form";
import { useCommonSettingsForm } from "~/composables/use-setup/common-settings-form";
import { useGroupSelf } from "~/composables/use-groups";
import { useAIProviders } from "~/composables/use-ai-providers";
import UserRegistrationForm from "~/components/Domain/User/UserRegistrationForm.vue";
import GroupAIProviderSettingsEditor from "~/components/Domain/Group/GroupAIProviderSettingsEditor.vue";
import EndPageContent from "~/components/Domain/Admin/Setup/EndPageContent.vue";
import type { DoodleName } from "~/lib/doodles";
import type { AIProviderCreate, AIProviderUpdate } from "~/lib/api/types/group";

definePageMeta({
  layout: "blank",
  middleware: ["admin-only"],
});

// ================================================================
// Setup
const i18n = useI18n();
const auth = useSporkAuth();
const userApi = useUserApi();
const adminApi = useAdminApi();

const groupSlug = computed(() => auth.user.value?.groupSlug);

const { group, actions: groupActions } = useGroupSelf();
const { createOne, updateOne, deleteOne } = useAIProviders();

async function handleCreateProvider(data: AIProviderCreate) {
  const result = await createOne(data);
  if (result.data) {
    await groupActions.refresh();
    alert.success(i18n.t("group.ai-provider-settings.provider-created"));
  }
  else {
    alert.error(i18n.t("group.ai-provider-settings.provider-create-failed"));
  }
}

async function handleUpdateProvider(id: string, data: AIProviderUpdate) {
  const result = await updateOne(id, data);
  if (result.data) {
    await groupActions.refresh();
    alert.success(i18n.t("group.ai-provider-settings.provider-updated"));
  }
  else {
    alert.error(i18n.t("group.ai-provider-settings.provider-update-failed"));
  }
}

async function handleDeleteProvider(id: string) {
  const result = await deleteOne(id);
  if (result.data) {
    await groupActions.refresh();
    alert.success(i18n.t("group.ai-provider-settings.provider-deleted"));
  }
  else {
    alert.error(i18n.t("group.ai-provider-settings.provider-delete-failed"));
  }
}
const { locale } = useLocales();
const router = useRouter();
const isSubmitting = ref(false);

useSeoMeta({
  title: i18n.t("admin.setup.first-time-setup"),
});

enum Pages {
  LANDING = 1,
  USER_INFO = 2,
  PAGE_2 = 3,
  AI_PROVIDERS = 4,
  CONFIRM = 5,
  END = 6,
}

// One entry per step: what the progress bar calls it and how the step introduces itself
interface SetupStep {
  value: Pages;
  title: string;
  eyebrow: string;
  heading: string;
  description: string;
  doodle: DoodleName;
  tint: "blush" | "matcha" | "caramel" | "lavender";
}

const steps = computed<SetupStep[]>(() => [
  {
    value: Pages.LANDING,
    title: i18n.t("general.start"),
    eyebrow: i18n.t("admin.setup.eyebrow-landing"),
    heading: i18n.t("admin.setup.welcome-heading"),
    description: i18n.t("admin.setup.landing-description"),
    doodle: "cup",
    tint: "caramel",
  },
  {
    value: Pages.USER_INFO,
    title: i18n.t("user-registration.account-details"),
    eyebrow: i18n.t("admin.setup.eyebrow-account"),
    heading: i18n.t("user-registration.account-details"),
    description: i18n.t("admin.setup.account-description"),
    doodle: "heart",
    tint: "blush",
  },
  {
    value: Pages.PAGE_2,
    title: i18n.t("settings.site-settings"),
    eyebrow: i18n.t("admin.setup.eyebrow-settings"),
    heading: i18n.t("admin.setup.common-settings-for-new-sites"),
    description: i18n.t("admin.setup.settings-description"),
    doodle: "sprig",
    tint: "matcha",
  },
  {
    value: Pages.AI_PROVIDERS,
    title: i18n.t("group.ai-provider-settings.ai-providers"),
    eyebrow: i18n.t("admin.setup.eyebrow-ai"),
    heading: i18n.t("group.ai-provider-settings.ai-providers"),
    description: i18n.t("group.ai-provider-settings.ai-providers-description"),
    doodle: "sparkle",
    tint: "lavender",
  },
  {
    value: Pages.CONFIRM,
    title: i18n.t("admin.maintenance.summary-title"),
    eyebrow: i18n.t("admin.setup.eyebrow-confirm"),
    heading: i18n.t("general.confirm-how-does-everything-look"),
    description: i18n.t("admin.setup.confirm-description"),
    doodle: "list",
    tint: "matcha",
  },
  {
    value: Pages.END,
    title: i18n.t("admin.setup.step-done"),
    eyebrow: i18n.t("admin.setup.eyebrow-done"),
    heading: i18n.t("admin.setup.all-done"),
    description: i18n.t("admin.setup.here-are-a-few-things-to-help-you-get-started"),
    doodle: "croissant",
    tint: "caramel",
  },
]);

const currentStep = computed(() => steps.value.find(step => step.value === currentPage.value) ?? steps.value[0]!);

// ================================================================
// Forms
const { accountDetails, credentials } = useUserRegistrationForm();
const { commonSettingsForm } = useCommonSettingsForm();
const commonSettings = ref({
  makeGroupRecipesPublic: false,
  useSeedData: true,
});

const confirmationData = computed(() => {
  return [
    {
      display: true,
      text: i18n.t("user.email"),
      value: accountDetails.email.value,
    },
    {
      display: true,
      text: i18n.t("user.username"),
      value: accountDetails.username.value,
    },
    {
      display: true,
      text: i18n.t("user.full-name"),
      value: accountDetails.fullName.value,
    },
    {
      display: true,
      text: i18n.t("user.enable-advanced-content"),
      value: accountDetails.advancedOptions.value ? i18n.t("general.yes") : i18n.t("general.no"),
    },
    {
      display: true,
      text: i18n.t("group.enable-public-access"),
      value: commonSettings.value.makeGroupRecipesPublic ? i18n.t("general.yes") : i18n.t("general.no"),
    },
    {
      display: true,
      text: i18n.t("user-registration.use-seed-data"),
      value: commonSettings.value.useSeedData ? i18n.t("general.yes") : i18n.t("general.no"),
    },
  ];
});

// ================================================================
// Page Navigation
const currentPage = ref(Pages.LANDING);

// ================================================================
// Page Submission

async function updateUser() {
  // Note: auth.user is now a ref
  const { response } = await userApi.users.updateOne(auth.user.value!.id, {
    ...auth.user.value,
    email: accountDetails.email.value,
    username: accountDetails.username.value,
    fullName: accountDetails.fullName.value,
    advanced: accountDetails.advancedOptions.value,
  });

  if (!response || response.status !== 200) {
    alert.error(i18n.t("events.something-went-wrong"));
  }
  else {
    auth.getSession();
  }
}

async function updatePassword() {
  // Read before updateUser can change it: the account is still identified by its current email at
  // the point we have to sign back in.
  const currentEmail = auth.user.value!.email;
  const newPassword = credentials.password1.value;

  const { response } = await userApi.users.changePassword({
    currentPassword: "MyPassword",
    newPassword,
  });

  if (!response || response.status !== 200) {
    alert.error(i18n.t("events.something-went-wrong"));
    return;
  }

  // Changing the password invalidates this session, and setup has several authenticated steps left,
  // so sign straight back in rather than letting the rest of the wizard 401.
  const formData = new FormData();
  formData.append("username", currentEmail);
  formData.append("password", newPassword);
  formData.append("remember_me", "true");

  try {
    await auth.signIn(formData);
  }
  catch {
    alert.error(i18n.t("events.something-went-wrong"));
  }
}

async function submitRegistration() {
  // we update the password first, then update the user's details
  await updatePassword().then(updateUser);
}

async function updateGroup() {
  // Note: auth.user is now a ref
  const { data } = await userApi.groups.getOne(auth.user.value!.groupId);
  if (!data || !data.preferences) {
    alert.error(i18n.t("events.something-went-wrong"));
    return;
  }

  const preferences = {
    ...data.preferences,
    privateGroup: !commonSettings.value.makeGroupRecipesPublic,
  };

  const payload = {
    ...data,
    preferences,
  };

  // Note: auth.user is now a ref
  const { response } = await userApi.groups.updateOne(auth.user.value!.groupId, payload);
  if (!response || response.status !== 200) {
    alert.error(i18n.t("events.something-went-wrong"));
  }
}

async function updateHousehold() {
  // Note: auth.user is now a ref
  const { data } = await adminApi.households.getOne(auth.user.value!.householdId);
  if (!data || !data.preferences) {
    alert.error(i18n.t("events.something-went-wrong"));
    return;
  }

  const preferences = {
    ...data.preferences,
    privateHousehold: !commonSettings.value.makeGroupRecipesPublic,
    recipePublic: commonSettings.value.makeGroupRecipesPublic,
  };

  const payload = {
    ...data,
    preferences,
  };

  // Note: auth.user is now a ref
  const { response } = await adminApi.households.updateOne(auth.user.value!.householdId, payload);
  if (!response || response.status !== 200) {
    alert.error(i18n.t("events.something-went-wrong"));
  }
}

async function seedFoods() {
  const { response } = await userApi.seeders.foods({ locale: locale.value });
  if (!response || response.status !== 200) {
    alert.error(i18n.t("events.something-went-wrong"));
  }
}

async function seedUnits() {
  const { response } = await userApi.seeders.units({ locale: locale.value });
  if (!response || response.status !== 200) {
    alert.error(i18n.t("events.something-went-wrong"));
  }
}

async function seedData() {
  if (!commonSettings.value.useSeedData) {
    return;
  }

  await Promise.all([seedFoods(), seedUnits()]);
}

async function submitCommonSettings() {
  const tasks = [
    updateGroup(),
    updateHousehold(),
    seedData(),
  ];

  await Promise.all(tasks);
}

async function submitAll() {
  // Not part of the parallel batch: changing the password invalidates the session and establishes a
  // new one, and any request landing in that window would 401 and bounce the admin out of setup.
  await submitRegistration();

  const tasks = [
    submitCommonSettings(),
    groupActions.updateAIProviderSettings(),
  ];

  await Promise.all(tasks);
}

async function handleSubmit(page: number) {
  if (isSubmitting.value) {
    return;
  }

  isSubmitting.value = true;
  switch (page) {
    case Pages.USER_INFO:
      if (await accountDetails.validate()) {
        currentPage.value += 1;
      }
      else {
        revealFirstError();
      }
      break;
    case Pages.CONFIRM:
      await submitAll();
      currentPage.value += 1;
      break;
    case Pages.END:
      router.push(groupSlug.value ? `/g/${groupSlug.value}` : "/login");
      break;
  }
  isSubmitting.value = false;
}

// Bring the first field with a problem into view (clear of the Back/Next bar) and put the cursor in it
function revealFirstError() {
  nextTick(() => {
    const field = document.querySelector<HTMLElement>(".v-window-item--active .v-input--error");
    if (!field) {
      return;
    }
    field.scrollIntoView({ block: "center", behavior: "smooth" });
    field.querySelector<HTMLInputElement>("input")?.focus({ preventScroll: true });
  });
}

// ================================================================
// Stepper Navigation Handlers
function onPrev() {
  if (isSubmitting.value) return;
  if (currentPage.value > Pages.LANDING) currentPage.value -= 1;
}

async function onNext() {
  if (isSubmitting.value) return;
  if (currentPage.value === Pages.USER_INFO) {
    await handleSubmit(Pages.USER_INFO);
    return;
  }
  if (currentPage.value === Pages.CONFIRM) {
    await handleSubmit(Pages.CONFIRM);
    return;
  }
  currentPage.value += 1;
}

async function onFinish() {
  if (isSubmitting.value) return;
  await handleSubmit(Pages.END);
}
</script>

<style scoped>
.sp-setup {
  display: flex;
  justify-content: center;
  min-height: 100vh;
  min-height: 100dvh;
  padding: 40px 16px 48px;
}

.sp-setup__card {
  position: relative;
  width: 100%;
  max-width: 880px;
  align-self: flex-start;
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-xl);
  box-shadow: var(--sp-shadow-lg);
  overflow: clip;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

/* ---- Progress ---- */
.sp-steps {
  padding: 18px 28px 0;
}

.sp-steps__list {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  list-style: none;
  margin: 0;
  padding: 0;
  counter-reset: none;
}

.sp-steps__item {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  text-align: center;
  color: var(--sp-ink-muted);
}

/* The line joining each dot to the next */
.sp-steps__item:not(:last-child)::after {
  content: "";
  position: absolute;
  top: 15px;
  left: calc(50% + 20px);
  right: calc(-50% + 20px);
  border-top: 2px dashed var(--sp-line-strong);
}

.sp-steps__item--done:not(:last-child)::after {
  border-top-style: solid;
  border-top-color: var(--sp-secondary);
}

.sp-steps__dot {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--sp-foam);
  font-weight: 800;
  font-size: 0.875rem;
  transition:
    background-color var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur) var(--sp-ease-pop);
}

.sp-steps__item--done .sp-steps__dot {
  background: var(--sp-secondary-soft);
  color: var(--sp-secondary-ink);
}

.sp-steps__item--current .sp-steps__dot {
  background: var(--sp-primary);
  color: rgb(var(--v-theme-on-primary));
  box-shadow: 0 0 0 4px var(--sp-primary-soft);
  transform: scale(1.08);
}

.sp-steps__label {
  font-size: 0.8125rem;
  font-weight: 700;
  line-height: 1.25;
  max-width: 13ch;
}

.sp-steps__item--current .sp-steps__label {
  color: var(--sp-ink);
}

.sp-steps__compact,
.sp-steps__bar {
  display: none;
}

/* ---- Steps ---- */
.sp-setup__window {
  overflow: visible;
}

.sp-setup__step {
  padding: 28px 40px 8px;
}

.sp-setup__head {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  margin-bottom: 24px;
}

.sp-setup__art {
  --sp-blob: var(--sp-primary-soft);
  position: relative;
  display: grid;
  place-items: center;
  width: 136px;
  height: 112px;
  margin-bottom: 6px;
  color: var(--sp-ink);
}

.sp-setup__art::before {
  content: "";
  position: absolute;
  inset: 6% 8% 4% 8%;
  border-radius: 46% 54% 52% 48% / 55% 45% 55% 45%;
  background: var(--sp-blob);
  transform: rotate(-6deg);
  z-index: 0;
}

.sp-setup__art > * {
  position: relative;
}

.sp-setup__art--matcha {
  --sp-blob: var(--sp-secondary-soft);
}

.sp-setup__art--caramel {
  --sp-blob: var(--sp-caramel-soft);
}

.sp-setup__art--lavender {
  --sp-blob: var(--sp-info-soft);
}

.sp-setup__sparkle {
  position: absolute;
  top: 2px;
  right: 6px;
  color: var(--sp-primary);
}

.sp-setup__head .sp-eyebrow {
  color: var(--sp-primary-ink);
}

.sp-setup__title {
  margin: 2px 0 0;
  max-width: 24ch;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: clamp(1.6rem, 1.2rem + 1.4vw, 2.2rem);
  line-height: 1.15;
  letter-spacing: -0.02em;
}

.sp-setup__squiggle {
  margin-top: 2px;
  color: var(--sp-primary);
}

.sp-setup__desc {
  margin-top: 10px;
  max-width: 56ch;
  color: var(--sp-ink-muted);
  line-height: 1.55;
}

.sp-setup__body {
  max-width: 640px;
  margin: 0 auto;
}

.sp-setup__landing {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding-bottom: 28px;
  text-align: center;
}

.sp-setup__begin {
  min-width: 220px;
}

.sp-setup__or {
  margin-top: 18px;
  font-size: 0.9375rem;
  color: var(--sp-ink-muted);
}

.sp-setup__alt {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
}

.sp-setup__summary {
  margin: 0;
  padding: 4px 18px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}

.sp-setup__summary-row {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 0;
}

.sp-setup__summary-row + .sp-setup__summary-row {
  border-top: 1px dashed var(--sp-line-strong);
}

.sp-setup__summary-row dt {
  font-weight: 700;
  color: var(--sp-ink-muted);
}

.sp-setup__summary-row dd {
  margin: 0;
  font-weight: 800;
  text-align: end;
  overflow-wrap: anywhere;
}

/* ---- Back / next ---- */
.sp-setup__actions {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 20px;
  padding: 16px 28px 20px;
  border-top: 2px dashed var(--sp-line);
}

@media (max-width: 759.98px) {
  .sp-setup {
    padding: 0;
  }

  .sp-setup__card {
    min-height: 100vh;
    min-height: 100dvh;
    border-radius: 0;
    border: 0;
    box-shadow: none;
    overflow: visible;
  }

  .sp-steps {
    padding: 14px 16px 0;
  }

  .sp-steps__list {
    display: none;
  }

  .sp-steps__compact {
    display: block;
    font-size: 0.875rem;
    font-weight: 800;
    color: var(--sp-ink-muted);
    margin-bottom: 8px;
  }

  .sp-steps__compact-title {
    color: var(--sp-ink);
  }

  .sp-steps__bar {
    display: block;
    height: 6px;
    border-radius: var(--sp-radius-pill);
    background: var(--sp-foam);
    overflow: hidden;
  }

  .sp-steps__bar-fill {
    display: block;
    height: 100%;
    border-radius: inherit;
    background: var(--sp-primary);
    transform-origin: left center;
    transition: transform var(--sp-dur-slow) var(--sp-ease-out);
  }

  .sp-setup__step {
    padding: 20px 16px 8px;
  }

  .sp-setup__art {
    width: 112px;
    height: 92px;
  }

  /* The form steps keep their doodle small so the fields start higher */
  .sp-setup__art--small {
    width: 84px;
    height: 68px;
    margin-bottom: 2px;
  }

  .sp-setup__art--small :deep(.sp-doodle:not(.sp-setup__sparkle)) {
    width: 48px;
    height: 48px;
  }

  .sp-setup__head {
    margin-bottom: 18px;
  }

  .sp-setup__actions {
    position: sticky;
    bottom: 0;
    z-index: 3;
    margin-top: 12px;
    padding: 12px 16px calc(12px + env(safe-area-inset-bottom, 0px));
    border-top: 1px solid var(--sp-line);
    background: var(--sp-glass);
    backdrop-filter: blur(14px) saturate(1.3);
    -webkit-backdrop-filter: blur(14px) saturate(1.3);
  }

  .sp-setup__actions .v-btn:last-child {
    flex: 1 1 auto;
  }
}
</style>

<style>
/* Phones: focusing or scrolling to a field keeps it clear of the sticky Back/Next bar */
@media (max-width: 759.98px) {
  html:has(.sp-setup) {
    scroll-padding-bottom: 112px;
  }
}
</style>
