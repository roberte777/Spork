<template>
  <v-container class="sp-site">
    <SettingsPageHeader
      :eyebrow="$t('admin.eyebrow')"
      :title="$t('settings.site-settings')"
      image="/svgs/admin-site-settings.svg"
      tint="lavender"
    >
      {{ $t('admin.site-settings-description') }}
      <template #actions>
        <v-btn
          variant="outlined"
          class="sp-site__bug"
          :prepend-icon="$globals.icons.github"
          @click="bugReportDialog = true"
        >
          {{ $t('settings.bug-report') }}
        </v-btn>
      </template>
    </SettingsPageHeader>

    <!-- Bug Report -->
    <BaseDialog
      v-model="bugReportDialog"
      bottom-sheet
      :title="$t('settings.bug-report')"
      :width="800"
      :icon="$globals.icons.github"
    >
      <v-card-text>
        <div class="pb-4">
          {{ $t('settings.bug-report-information') }}
        </div>
        <v-textarea
          v-model="bugReportText"
          class="sp-site__mono"
          rows="14"
          readonly
        />
        <div
          class="d-flex justify-end flex-wrap"
          style="gap: 8px"
        >
          <v-btn
            variant="outlined"
            target="_blank"
            href="https://github.com/roberte777/Spork/issues/new/choose"
            :prepend-icon="$globals.icons.github"
          >
            {{ $t('settings.tracker') }}
          </v-btn>
          <AppButtonCopy
            :copy-text="bugReportText"
            color="primary"
            :icon="false"
          />
        </div>
      </v-card-text>
    </BaseDialog>

    <!-- Configuration checks -->
    <SettingsSection
      :icon="$globals.icons.cog"
      tint="lavender"
      :title="$t('settings.configuration')"
      :description="$t('admin.configuration-description')"
    >
      <ul class="sp-checks">
        <li
          v-for="(check, idx) in simpleChecks"
          :key="check.id"
          class="sp-check sp-stagger-item"
          :class="`sp-check--${checkState(check)}`"
          :style="{ '--i': idx }"
        >
          <span class="sp-check__icon">
            <v-icon
              :icon="check.icon"
              size="20"
            />
          </span>
          <div class="sp-check__text">
            <p class="sp-check__title">
              {{ check.text }}
            </p>
            <p class="sp-check__desc">
              {{ check.status ? check.successText : check.errorText }}
            </p>
          </div>
          <span class="sp-check__state">{{ stateLabel(checkState(check)) }}</span>
        </li>
      </ul>
    </SettingsSection>

    <!-- Email -->
    <SettingsSection
      :icon="$globals.icons.email"
      tint="caramel"
      :title="$t('user.email')"
      :description="$t('admin.email-description')"
    >
      <div
        class="sp-check sp-check--solo"
        :class="`sp-check--${appConfig.emailReady ? 'good' : 'attention'}`"
      >
        <span class="sp-check__icon">
          <v-icon
            :icon="appConfig.emailReady ? $globals.icons.checkboxMarkedCircle : $globals.icons.alertCircle"
            size="20"
          />
        </span>
        <div class="sp-check__text">
          <p class="sp-check__title">
            {{ $t('settings.email-configuration-status') }}
          </p>
          <p class="sp-check__desc">
            {{ appConfig.emailReady ? $t('settings.ready') : $t('settings.not-ready') }}
          </p>
        </div>
        <span class="sp-check__state">{{ stateLabel(appConfig.emailReady ? 'good' : 'attention') }}</span>
      </div>

      <div class="sp-mailtest">
        <p class="sp-mailtest__title">
          {{ $t('admin.send-test-email') }}
        </p>
        <p class="sp-mailtest__hint">
          {{ $t('admin.send-test-email-hint') }}
        </p>
        <div class="sp-mailtest__row">
          <v-text-field
            v-model="state.address"
            class="sp-mailtest__field"
            :label="$t('user.email')"
            :rules="[validators.email]"
            :prepend-inner-icon="$globals.icons.email"
            type="email"
            :disabled="!appConfig.emailReady"
          />
          <v-btn
            color="primary"
            variant="flat"
            size="large"
            class="sp-mailtest__btn"
            :disabled="!appConfig.emailReady || !validEmail"
            :loading="state.loading"
            :prepend-icon="$globals.icons.email"
            @click="testEmail"
          >
            {{ $t("admin.send-test") }}
          </v-btn>
        </div>
        <p
          v-if="state.tested"
          class="sp-mailtest__result"
          :class="state.success ? 'sp-mailtest__result--ok' : 'sp-mailtest__result--bad'"
          role="status"
        >
          <v-icon
            size="18"
            :icon="state.success ? $globals.icons.checkboxMarkedCircle : $globals.icons.alertCircle"
          />
          {{ $t("settings.email-test-results") }}:
          {{ state.success ? $t('settings.succeeded') : $t('settings.failed') }}
          <span
            v-if="!state.success && state.error"
            class="sp-mailtest__error"
          >{{ state.error }}</span>
        </p>
      </div>
    </SettingsSection>

    <!-- Site Statistics -->
    <SettingsSection
      :icon="$globals.icons.chart"
      tint="matcha"
      :title="$t('settings.site-statistics')"
    >
      <div class="sp-site__stats">
        <StatsCards
          v-for="(value, key, i) in adminStats"
          :key="`${key}-${value}`"
          class="sp-stagger-item"
          :style="{ '--i': i }"
          :icon="getAdminStatsIcon(key)"
          :tint="getAdminStatsTint(key)"
          :to="getAdminStatsTo(key)"
        >
          <template #title>
            {{ getAdminStatsTitle(key) }}
          </template>
          <template #value>
            {{ value }}
          </template>
        </StatsCards>
      </div>
    </SettingsSection>

    <!-- General App Info -->
    <SettingsSection
      :icon="$globals.icons.information"
      tint="foam"
      :title="$t('settings.general-about')"
    >
      <dl
        v-if="appInfo && appInfo.length"
        class="sp-about"
      >
        <div
          v-for="property in appInfo"
          :key="property.name"
          class="sp-about__row"
        >
          <dt>
            <v-icon
              size="18"
              :icon="property.icon || $globals.icons.information"
            />
            {{ property.name }}
          </dt>
          <dd :class="{ 'sp-site__mono': property.mono }">
            <a
              v-if="property.slot === 'recipe-scraper'"
              target="_blank"
              rel="noopener"
              :href="`https://github.com/hhursev/recipe-scrapers/releases/tag/${property.value}`"
            >{{ property.value }}</a>
            <a
              v-else-if="property.slot === 'build'"
              target="_blank"
              rel="noopener"
              :href="`https://github.com/roberte777/Spork/commit/${property.value}`"
            >{{ property.value }}</a>
            <a
              v-else-if="property.slot === 'version' && property.value !== 'develop' && property.value !== 'nightly'"
              target="_blank"
              rel="noopener"
              :href="`https://github.com/roberte777/Spork/releases/tag/${property.value}`"
            >{{ property.value }}</a>
            <template v-else>
              {{ property.value }}
            </template>
          </dd>
        </div>
      </dl>
      <AppLoader v-else />
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import { useAdminApi, useUserApi } from "~/composables/api";
import { validators } from "~/composables/use-validators";
import { useAsyncKey } from "~/composables/use-utils";
import StatsCards from "~/components/global/StatsCards.vue";
import type { AppStatistics, CheckAppConfig } from "~/lib/api/types/admin";
import AppLoader from "~/components/global/AppLoader.vue";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";

interface SimpleCheck {
  id: string;
  text: string;
  status: boolean | undefined;
  successText: string;
  errorText: string;
  color: string;
  icon: string;
}

interface CheckApp extends CheckAppConfig {
  isSiteSecure?: boolean;
}

definePageMeta({
  layout: "admin",
});

// For some reason the layout is not set automatically, so we set it here,
// even though it's defined above in the page meta.
onMounted(() => {
  setPageLayout("admin");
});

const { $globals } = useNuxtApp();
const i18n = useI18n();

const state = reactive({
  loading: false,
  address: "",
  success: false,
  error: "",
  tested: false,
});

// Set page title
useSeoMeta({
  title: i18n.t("settings.site-settings"),
});

const appConfig = ref<CheckApp>({
  emailReady: true,
  baseUrlSet: true,
  isSiteSecure: true,
  isUpToDate: false,
  oidcReady: false,
  oidcDisabled: false,
  reverseProxyAuthReady: false,
  reverseProxyAuthDisabled: false,
});
const adminStats = ref<AppStatistics>({
  totalRecipes: 0,
  totalUsers: 0,
  totalHouseholds: 0,
  totalGroups: 0,
  uncategorizedRecipes: 0,
  untaggedRecipes: 0,
});
function isLocalHostOrHttps() {
  return window.location.hostname === "localhost" || window.location.protocol === "https:";
}
const api = useUserApi();
const adminApi = useAdminApi();

const adminStatsText: { [key: string]: string } = {
  totalRecipes: i18n.t("general.recipes"),
  totalUsers: i18n.t("user.users"),
  totalHouseholds: i18n.t("household.households"),
  totalGroups: i18n.t("group.groups"),
  uncategorizedRecipes: i18n.t("settings.uncategorized-recipes"),
  untaggedRecipes: i18n.t("settings.untagged-recipes"),
};

function getAdminStatsTitle(key: string) {
  return adminStatsText[key] ?? key;
}

const adminStatsIcon: { [key: string]: string } = {
  totalRecipes: $globals.icons.primary,
  totalUsers: $globals.icons.user,
  totalHouseholds: $globals.icons.household,
  totalGroups: $globals.icons.group,
  uncategorizedRecipes: $globals.icons.categories,
  untaggedRecipes: $globals.icons.tags,
};

function getAdminStatsIcon(key: string) {
  return adminStatsIcon[key] ?? $globals.icons.primary;
}

const adminStatsTint: { [key: string]: "blush" | "matcha" | "caramel" | "lavender" | "foam" } = {
  totalRecipes: "blush",
  totalUsers: "lavender",
  totalHouseholds: "matcha",
  totalGroups: "caramel",
  uncategorizedRecipes: "foam",
  untaggedRecipes: "foam",
};

function getAdminStatsTint(key: string) {
  return adminStatsTint[key] ?? "blush";
}

// Each check reads as good, worth a look, needs attention or switched off: an icon and words, not colour alone
type CheckState = "good" | "warning" | "attention" | "off";

function checkState(check: SimpleCheck): CheckState {
  switch (check.color) {
    case goodColor: return "good";
    case warningColor: return "warning";
    case badColor: return "attention";
    default: return "off";
  }
}

function stateLabel(stateName: CheckState) {
  return {
    good: i18n.t("admin.status-good"),
    warning: i18n.t("admin.status-warning"),
    attention: i18n.t("admin.status-attention"),
    off: i18n.t("admin.status-off"),
  }[stateName];
}

const adminStatsTo = computed<{ [key: string]: string }>(() => {
  return {
    totalUsers: "/admin/manage/users",
    totalHouseholds: "/admin/manage/households",
    totalGroups: "/admin/manage/groups",
  };
});

function getAdminStatsTo(key: string) {
  return adminStatsTo.value[key] ?? undefined;
}

onMounted(async () => {
  const { data } = await adminApi.about.checkApp();
  if (data) {
    appConfig.value = { ...data, isSiteSecure: false };
  }
  appConfig.value.isSiteSecure = isLocalHostOrHttps();
  const { data: adminData } = await adminApi.about.statistics();
  if (adminData) {
    adminStats.value = adminData;
  }
});
const goodIcon = $globals.icons.checkboxMarkedCircle;
const badIcon = $globals.icons.alert;
const warningIcon = $globals.icons.alertCircle;
const disabledIcon = $globals.icons.minusCircle;
const goodColor = "success";
const badColor = "error";
const warningColor = "warning";
const disabledColor = "grey";

// Auth providers (OIDC, reverse proxy) have three states rather than two: turned off
// entirely, enabled and fully configured, or enabled but missing configuration.
// When a provider is disabled its incomplete configuration isn't a problem, so
// it's reported neutrally instead of as a warning.
interface AuthProvider {
  id: string;
  // Acronyms such as OIDC are shown as-is. Other names are translated.
  name: string;
  // Used in the check title when the name alone does not say that the check is about authentication
  title?: string;
  // The environment variable that turns the provider on
  envVar: string;
  ready: boolean;
  disabled: boolean;
}

function authCheckText({ name, title, ready, disabled }: AuthProvider): string {
  const provider = title ?? name;
  if (disabled) {
    return i18n.t("settings.auth-provider-disabled", { provider });
  }
  return ready
    ? i18n.t("settings.auth-provider-ready", { provider })
    : i18n.t("settings.auth-provider-not-ready", { provider });
}

function authCheckColor({ ready, disabled }: AuthProvider): string {
  if (disabled) {
    return disabledColor;
  }
  return ready ? goodColor : warningColor;
}

function authCheckIcon({ ready, disabled }: AuthProvider): string {
  if (disabled) {
    return disabledIcon;
  }
  return ready ? goodIcon : warningIcon;
}

function authProviderCheck(provider: AuthProvider): SimpleCheck {
  return {
    id: provider.id,
    text: authCheckText(provider),
    status: provider.ready,
    errorText: provider.disabled
      ? i18n.t("settings.auth-provider-disabled-text", { envVar: provider.envVar })
      : i18n.t("settings.auth-provider-error-text", { provider: provider.name }),
    successText: i18n.t("settings.auth-provider-success-text", { provider: provider.name }),
    color: authCheckColor(provider),
    icon: authCheckIcon(provider),
  };
}

const simpleChecks = computed<SimpleCheck[]>(() => {
  const data: SimpleCheck[] = [
    {
      id: "application-version",
      text: i18n.t("settings.application-version"),
      status: appConfig.value.isUpToDate,
      errorText: i18n.t("settings.application-version-error-text", [rawAppInfo.value.version, rawAppInfo.value.versionLatest]),
      successText: i18n.t("settings.spork-is-up-to-date"),
      color: appConfig.value.isUpToDate ? goodColor : warningColor,
      icon: appConfig.value.isUpToDate ? goodIcon : warningIcon,
    },
    {
      id: "secure-site",
      text: i18n.t("settings.secure-site"),
      status: appConfig.value.isSiteSecure,
      errorText: i18n.t("settings.secure-site-error-text"),
      successText: i18n.t("settings.secure-site-success-text"),
      color: appConfig.value.isSiteSecure ? goodColor : badColor,
      icon: appConfig.value.isSiteSecure ? goodIcon : badIcon,
    },
    {
      id: "server-side-base-url",
      text: i18n.t("settings.server-side-base-url"),
      status: appConfig.value.baseUrlSet,
      errorText: i18n.t("settings.server-side-base-url-error-text"),
      successText: i18n.t("settings.server-side-base-url-success-text"),
      color: appConfig.value.baseUrlSet ? goodColor : badColor,
      icon: appConfig.value.baseUrlSet ? goodIcon : badIcon,
    },
    authProviderCheck({
      id: "oidc-ready",
      name: "OIDC",
      envVar: "OIDC_AUTH_ENABLED",
      ready: appConfig.value.oidcReady,
      disabled: appConfig.value.oidcDisabled,
    }),
    authProviderCheck({
      id: "reverse-proxy-auth-ready",
      name: i18n.t("settings.reverse-proxy"),
      title: i18n.t("settings.reverse-proxy-authentication"),
      envVar: "REVERSE_PROXY_AUTH_ENABLED",
      ready: appConfig.value.reverseProxyAuthReady,
      disabled: appConfig.value.reverseProxyAuthDisabled,
    }),
  ];
  return data;
});
async function testEmail() {
  state.loading = true;
  state.tested = false;
  const { data } = await api.email.test({ email: state.address });
  if (data) {
    if (data.success) {
      state.success = true;
    }
    else {
      state.error = data.error ?? "";
      state.success = false;
    }
  }
  state.loading = false;
  state.tested = true;
}
const validEmail = computed(() => {
  if (state.address === "") {
    return false;
  }
  const valid = validators.email(state.address);
  // Explicit bool check because validators.email sometimes returns a string
  if (valid === true) {
    return true;
  }
  return false;
});
// ============================================================
// General About Info
const rawAppInfo = ref({
  version: "null",
  versionLatest: "null",
});
function getAppInfo() {
  const { data: statistics } = useAsyncData(useAsyncKey(), async () => {
    const { data } = await adminApi.about.about();
    if (data) {
      rawAppInfo.value.version = data.version;
      rawAppInfo.value.versionLatest = data.versionLatest;
      const prettyInfo = [
        {
          slot: "version",
          name: i18n.t("about.version"),
          mono: true,
          icon: $globals.icons.information,
          value: data.version,
        },
        {
          slot: "build",
          name: i18n.t("settings.build"),
          mono: true,
          icon: $globals.icons.information,
          value: data.buildId,
        },
        {
          name: i18n.t("about.application-mode"),
          icon: $globals.icons.devTo,
          value: data.production ? i18n.t("about.production") : i18n.t("about.development"),
        },
        {
          name: i18n.t("about.demo-status"),
          icon: $globals.icons.testTube,
          value: data.demoStatus ? i18n.t("about.demo") : i18n.t("about.not-demo"),
        },
        {
          name: i18n.t("about.api-port"),
          mono: true,
          icon: $globals.icons.api,
          value: data.apiPort,
        },
        {
          name: i18n.t("about.api-docs"),
          icon: $globals.icons.file,
          value: data.apiDocs ? i18n.t("general.enabled") : i18n.t("general.disabled"),
        },
        {
          name: i18n.t("about.database-type"),
          mono: true,
          icon: $globals.icons.database,
          value: data.dbType,
        },
        {
          name: i18n.t("about.database-url"),
          mono: true,
          icon: $globals.icons.database,
          value: data.dbUrl,
        },
        {
          name: i18n.t("about.default-group"),
          icon: $globals.icons.group,
          value: data.defaultGroup,
        },
        {
          name: i18n.t("about.default-household"),
          icon: $globals.icons.household,
          value: data.defaultHousehold,
        },
        {
          slot: "recipe-scraper",
          name: i18n.t("settings.recipe-scraper-version"),
          mono: true,
          icon: $globals.icons.primary,
          value: data.recipeScraperVersion,
        },
      ];
      return prettyInfo;
    }
    return data;
  });
  return statistics;
}
const appInfo = getAppInfo();
const bugReportDialog = ref(false);
const bugReportText = computed(() => {
  const ignore = {
    [i18n.t("about.database-url")]: true,
    [i18n.t("about.default-group")]: true,
  };
  let text = "**Details**\n";
  appInfo.value?.forEach((item) => {
    if (ignore[item.name as string]) {
      return;
    }
    text += `${item.name as string}: ${item.value as string}\n`;
  });
  const ignoreChecks: {
    [key: string]: boolean;
  } = {
    "application-version": true,
  };
  text += "\n**Checks**\n";
  simpleChecks.value.forEach((item) => {
    if (ignoreChecks[item.id]) {
      return;
    }
    const status = item.status ? i18n.t("general.yes") : i18n.t("general.no");
    text += `${item.text.toString()}: ${status}\n`;
  });
  text += `${i18n.t("settings.email-configured")}: ${appConfig.value.emailReady ? i18n.t("general.yes") : i18n.t("general.no")}\n`;
  return text;
});
</script>

<style scoped>
.sp-site {
  max-width: 920px;
  padding-bottom: 40px;
}

.sp-site > :deep(.sp-set + .sp-set),
.sp-site > .sp-set + .sp-set {
  margin-top: 20px;
}

.sp-site__mono,
.sp-site__mono :deep(textarea) {
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.875rem;
}

/* ---- Checks ---- */
.sp-checks {
  list-style: none;
  margin: 0;
  padding: 0;
}

.sp-check {
  --sp-check: var(--sp-ink-muted);
  --sp-check-soft: var(--sp-foam);
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 0;
}

.sp-check + .sp-check {
  border-top: 1px solid var(--sp-line);
}

.sp-check--good {
  --sp-check: var(--sp-success);
  --sp-check-soft: var(--sp-success-soft);
}

.sp-check--warning {
  --sp-check: var(--sp-warning);
  --sp-check-soft: var(--sp-warning-soft);
}

.sp-check--attention {
  --sp-check: var(--sp-error);
  --sp-check-soft: var(--sp-error-soft);
}

.sp-check--solo {
  padding-top: 4px;
}

.sp-check__icon {
  flex: none;
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: var(--sp-check-soft);
  color: color-mix(in srgb, var(--sp-check) var(--sp-ink-mix), var(--sp-ink));
}

.sp-check__text {
  flex: 1 1 auto;
  min-width: 0;
}

.sp-check__title {
  font-weight: 800;
}

.sp-check__desc {
  margin-top: 2px;
  font-size: 0.875rem;
  line-height: 1.45;
  color: var(--sp-ink-muted);
  overflow-wrap: anywhere;
}

.sp-check__state {
  flex: none;
  padding: 3px 10px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-check-soft);
  color: color-mix(in srgb, var(--sp-check) var(--sp-ink-mix), var(--sp-ink));
  font-size: 0.8125rem;
  font-weight: 800;
  white-space: nowrap;
}

/* ---- Email test: a paper card inside the section ---- */
.sp-mailtest {
  margin-top: 8px;
  padding: 16px 18px 12px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  border: 1px dashed var(--sp-line-strong);
}

.sp-mailtest__title {
  font-weight: 800;
}

.sp-mailtest__hint {
  margin: 2px 0 12px;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.sp-mailtest__row {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 4px 12px;
}

.sp-mailtest__field {
  flex: 1 1 240px;
}

.sp-mailtest__field :deep(.v-field--variant-filled) {
  background: var(--sp-surface);
}

.sp-mailtest__btn {
  flex: none;
  margin-top: 4px;
}

.sp-mailtest__result {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 4px;
  font-weight: 800;
}

.sp-mailtest__result--ok {
  color: color-mix(in srgb, var(--sp-success) var(--sp-ink-mix), var(--sp-ink));
}

.sp-mailtest__result--bad {
  color: color-mix(in srgb, var(--sp-error) var(--sp-ink-mix), var(--sp-ink));
}

.sp-mailtest__error {
  flex-basis: 100%;
  font-weight: 600;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

/* ---- Stats ---- */
.sp-site__stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 12px;
}

/* ---- About ---- */
.sp-about {
  margin: 0;
}

.sp-about__row {
  display: grid;
  grid-template-columns: minmax(160px, 0.8fr) 1.2fr;
  gap: 4px 16px;
  align-items: baseline;
  padding: 10px 0;
}

.sp-about__row + .sp-about__row {
  border-top: 1px solid var(--sp-line);
}

.sp-about__row dt {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  color: var(--sp-ink-muted);
}

.sp-about__row dd {
  margin: 0;
  overflow-wrap: anywhere;
}

.sp-about__row dd a {
  color: var(--sp-primary-ink);
  font-weight: 700;
}

@media (max-width: 599.98px) {
  .sp-check {
    flex-wrap: wrap;
    align-items: flex-start;
  }

  .sp-check__text {
    flex-basis: calc(100% - 52px);
  }

  .sp-check__state {
    margin-inline-start: 52px;
    margin-top: -4px;
  }

  .sp-mailtest__btn {
    flex: 1 1 100%;
  }

  .sp-site__stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .sp-site__stats :deep(.sp-stat__go) {
    display: none;
  }

  .sp-about__row {
    grid-template-columns: 1fr;
  }
}
</style>
