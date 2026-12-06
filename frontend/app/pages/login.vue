<template>
  <div
    v-if="reverseProxyLoggingIn"
    class="d-flex justify-center align-center fill-height"
  >
    <AppLoader large />
  </div>
  <AppAuthCard
    v-else
    :eyebrow="$t('user.welcome-back')"
    :title="$t('user.sign-in')"
    :subtitle="$t('user.sign-in-subtitle')"
  >
    <template
      v-if="isFirstLogin"
      #above
    >
      <aside class="sp-note">
        <p class="sp-note__heading">
          {{ $t('user.it-looks-like-this-is-your-first-time-logging-in') }}
        </p>
        <p class="sp-note__line">
          <span><strong>{{ $t('user.username') }}:</strong> changeme@example.com</span>
          <AppButtonCopy
            copy-text="changeme@example.com"
            btn-class="sp-note__copy"
          />
        </p>
        <p class="sp-note__line">
          <span><strong>{{ $t('user.password') }}:</strong> MyPassword</span>
          <AppButtonCopy
            copy-text="MyPassword"
            btn-class="sp-note__copy"
          />
        </p>
        <p class="sp-note__small">
          {{ $t('user.dont-want-to-see-this-anymore-be-sure-to-change-your-email') }}
        </p>
      </aside>
    </template>

    <v-form
      class="sp-login-form"
      @submit.prevent="authenticate"
    >
      <template v-if="$appInfo.allowPasswordLogin">
        <v-text-field
          id="username"
          ref="usernameField"
          v-model="form.email"
          :prepend-inner-icon="$globals.icons.email"
          autocomplete="username"
          name="username"
          :label="$t('user.email-or-username')"
          type="text"
        />
        <v-text-field
          id="password"
          v-model="form.password"
          :prepend-inner-icon="$globals.icons.lock"
          :append-inner-icon="passwordIcon"
          autocomplete="current-password"
          name="password"
          :label="$t('user.password')"
          :type="inputType"
          @click:append-inner="togglePasswordShow"
        />
        <div class="sp-login-form__row">
          <v-checkbox
            v-model="form.remember"
            :label="$t('user.remember-me')"
            hide-details
            density="comfortable"
          />
          <v-btn
            variant="text"
            size="small"
            to="/forgot-password"
            class="sp-login-form__forgot"
          >
            {{ $t("user.forgot-password") }}
          </v-btn>
        </div>
        <v-btn
          :loading="loggingIn"
          :disabled="oidcLoggingIn"
          variant="flat"
          color="primary"
          type="submit"
          size="large"
          block
          class="sp-login-form__submit"
        >
          {{ $t("user.login") }}
        </v-btn>
      </template>

      <div
        v-if="$appInfo.enableOidc && $appInfo.allowPasswordLogin"
        class="sp-or"
      >
        <span>{{ $t("user.or") }}</span>
      </div>
      <v-btn
        v-if="$appInfo.enableOidc"
        :loading="oidcLoggingIn"
        :color="$appInfo.allowPasswordLogin ? undefined : 'primary'"
        size="large"
        :variant="$appInfo.allowPasswordLogin ? 'outlined' : 'flat'"
        block
        @click="() => oidcAuthenticate()"
      >
        {{ $t("user.login-oidc") }} {{ $appInfo.oidcProviderName }}
      </v-btn>
    </v-form>

    <div class="sp-login-links">
      <template v-if="$appInfo.allowSignup && $appInfo.allowPasswordLogin">
        <span>{{ $t("user.new-here") }}</span>
        <v-btn
          variant="text"
          color="primary"
          size="small"
          to="/register"
        >
          {{ $t("user.register") }}
        </v-btn>
      </template>
      <span
        v-else
        class="sp-sticker sp-sticker--foam"
      >
        {{ $t("user.invite-only") }}
      </span>
    </div>

    <template #footer>
      <v-btn
        v-for="link in [
          {
            text: $t('about.github'),
            icon: $globals.icons.github,
            href: 'https://github.com/roberte777/Spork',
          },
          {
            text: $t('about.docs'),
            icon: $globals.icons.folderOutline,
            href: 'https://roberte777.github.io/Spork/',
          },
        ]"
        :key="link.text"
        variant="text"
        size="small"
        :href="link.href"
        target="_blank"
        :prepend-icon="link.icon"
      >
        {{ link.text }}
      </v-btn>
    </template>
  </AppAuthCard>
</template>

<script setup lang="ts">
import { useSessionStorage, whenever } from "@vueuse/core";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { usePasswordField } from "~/composables/use-passwords";
import { alert } from "~/composables/use-toast";
import { useAsyncKey } from "~/composables/use-utils";
import { isSafeRedirectTarget } from "~/lib/validators/redirect";
import type { AppStartupInfo } from "~/lib/api/types/admin";
import { useUserActivityPreferences } from "~/composables/use-users/preferences";

definePageMeta({
  layout: "blank",
});

const router = useRouter();
const route = useRoute();
const i18n = useI18n();
const auth = useSporkAuth();
const { $appInfo, $axios } = useNuxtApp();
const { loggedIn } = useLoggedInState();
const groupSlug = computed(() => auth.user.value?.groupSlug);
const isDemo = ref(false);
const isFirstLogin = ref(false);
const activityPreferences = useUserActivityPreferences();
const { getDefaultActivityRoute } = useDefaultActivity();

// Survives the page reload that happens during OIDC redirect
const pendingShareRedirect = useSessionStorage<string | null>("pwa_share_redirect", null);

useSeoMeta({
  title: i18n.t("user.login"),
});

const form = reactive({
  email: "",
  password: "",
  // Defaults on: this is a self-hosted app people mostly reach from their own devices, and an
  // unticked box now ends the session when the browser closes.
  // Ideally this is off by default, but we've trained users for years to ignore this checkbox,
  // so turning it off would cause a headache for the majority of users.
  // Maybe we can revisit this in the future.
  remember: true,
});

// Awaited so the page renders only once this is known. Otherwise the form is usable before the
// response lands: the prefill below would overwrite what the user is typing, and a login finishing
// first would skip the first-login redirect to /admin/setup.
await useAsyncData(useAsyncKey(), async () => {
  const data = await $axios.get<AppStartupInfo>("/api/app/about/startup-info");
  isDemo.value = data.data.isDemo;
  isFirstLogin.value = data.data.isFirstLogin;

  if (data.data.isFirstLogin) {
    form.email = "changeme@example.com";
    form.password = "MyPassword";
  }
});

// Focused here instead of with Vuetify's `autofocus`, which focuses about 50ms after the field
// renders and so can pull focus back from the password field mid-typing.
const usernameField = ref<{ focus: () => void } | null>(null);
watch(usernameField, field => field?.focus(), { once: true, flush: "post" });

whenever(
  () => loggedIn.value && groupSlug.value,
  () => {
    // First-login setup always takes priority
    if (!isDemo.value && isFirstLogin.value && auth.user.value?.admin) {
      router.push("/admin/setup");
      return;
    }

    // After login, honour a pending PWA share redirect.
    // The redirect param can arrive via the URL query string (password login)
    // or via sessionStorage (OIDC login, where the OIDC provider reload clears
    // the query string).
    const redirectFromQuery = route.query.redirect as string | undefined;
    const redirectTarget = redirectFromQuery ?? pendingShareRedirect.value;
    if (isSafeRedirectTarget(redirectTarget)) {
      pendingShareRedirect.value = null;
      router.push(redirectTarget);
      return;
    }

    const defaultActivityRoute = getDefaultActivityRoute(
      activityPreferences.value.defaultActivity,
      groupSlug.value,
    );
    if (defaultActivityRoute) {
      router.push(defaultActivityRoute);
    }
    else {
      router.push(`/g/${groupSlug.value || ""}`);
    }
  },
  { immediate: true },
);

const loggingIn = ref(false);
const oidcLoggingIn = ref(false);
const reverseProxyLoggingIn = ref($appInfo.enableReverseProxyAuth && !isDirectLogin());

const { passwordIcon, inputType, togglePasswordShow } = usePasswordField();

whenever(
  () => $appInfo.enableOidc && $appInfo.oidcRedirect && !isCallback() && !isDirectLogin() /* && !auth.check().valid */,
  () => oidcAuthenticate(),
  { immediate: true },
);

onBeforeMount(async () => {
  if (isCallback()) {
    await oidcAuthenticate(true);
    // Failed callback redirects to ?direct=1 without reloading, so clear the spinner ourselves
    reverseProxyLoggingIn.value = false;
    return;
  }

  if ($appInfo.enableReverseProxyAuth && !isDirectLogin() && !loggedIn.value) {
    try {
      const signedIn = await auth.reverseProxySignIn();
      setReverseProxyReloadAttempted(false);
      if (signedIn) {
        // Keep the spinner up; the loggedIn watcher redirects once the session state propagates
        return;
      }
    }
    catch (error: any) {
      // No HTTP response means the proxy answered with a redirect to its login portal, which the browser
      // blocks for an XHR. Reloading /login as a full page load lets the proxy gate it and run its flow.
      // Only once per attempt, so a misbehaving proxy can't put us in a reload loop.
      if (!error?.response && !getReverseProxyReloadAttempted() && setReverseProxyReloadAttempted(true)) {
        window.location.reload();
        return;
      }
      // Header missing/invalid (or the reload didn't help) - fall back to the regular login form
      setReverseProxyReloadAttempted(false);
    }
  }
  reverseProxyLoggingIn.value = false;
});

// Read and written synchronously (not via useSessionStorage) so the flag is stored before the reload
const REVERSE_PROXY_RELOAD_KEY = "reverse_proxy_reload_attempted";

function getReverseProxyReloadAttempted() {
  try {
    return sessionStorage.getItem(REVERSE_PROXY_RELOAD_KEY) === "1";
  }
  catch {
    return false;
  }
}

/** Returns false if storage is unavailable, in which case the reload must not happen (no loop guard) */
function setReverseProxyReloadAttempted(value: boolean) {
  try {
    if (value) {
      sessionStorage.setItem(REVERSE_PROXY_RELOAD_KEY, "1");
    }
    else {
      sessionStorage.removeItem(REVERSE_PROXY_RELOAD_KEY);
    }
    return true;
  }
  catch {
    return false;
  }
}

function isCallback() {
  const params = new URLSearchParams(window.location.search);
  return params.has("code") || params.has("error");
}

function isDirectLogin() {
  const params = new URLSearchParams(window.location.search);
  return params.has("direct") && params.get("direct") === "1";
}

async function oidcAuthenticate(callback = false) {
  if (callback) {
    oidcLoggingIn.value = true;
    try {
      await auth.oauthSignIn();
    }
    catch (error) {
      await router.replace("/login?direct=1");
      alertOnError(error);
    }
    oidcLoggingIn.value = false;
  }
  else {
    // Save any pending PWA share redirect before leaving for the OIDC provider.
    // The OIDC callback reloads the page, which clears the query string, so we
    // persist the target in sessionStorage and restore it after login.
    const redirectTarget = route.query.redirect as string | undefined;
    if (isSafeRedirectTarget(redirectTarget)) {
      pendingShareRedirect.value = redirectTarget;
    }
    navigateTo("/api/auth/oauth", { external: true }); // start the redirect process
  }
}

async function authenticate() {
  if (form.email.length === 0 || form.password.length === 0) {
    alert.error(i18n.t("user.please-enter-your-email-and-password"));
    return;
  }

  loggingIn.value = true;
  const formData = new FormData();
  formData.append("username", form.email);
  formData.append("password", form.password);
  formData.append("remember_me", String(form.remember));

  try {
    await auth.signIn(formData);
  }
  catch (error) {
    console.log(error);
    alertOnError(error);
  }
  loggingIn.value = false;
}

function alertOnError(error: any) {
  // TODO Check if error is an AxiosError, but isAxiosError is not working right now
  // See https://github.com/nuxt-community/axios-module/issues/550
  // Import $axios from useContext()
  // if ($axios.isAxiosError(error) && error.response?.status === 401) {
  if (error.response?.status === 401) {
    alert.error(i18n.t("user.invalid-credentials"));
  }
  else if (error.response?.status === 423) {
    alert.error(i18n.t("user.account-locked-please-try-again-later"));
  }
  else {
    alert.error(i18n.t("events.something-went-wrong"));
  }
}
</script>

<style lang="css" scoped>
/* Fix password manager autofill detection - Vuetify uses opacity:0 during animation */
:deep(.v-field__input) {
  opacity: 1 !important;
}

.sp-login-form__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 4px;
  margin: -6px 0 14px;
}

.sp-login-form__forgot {
  color: var(--sp-ink-muted);
}

.sp-login-form__submit {
  box-shadow: 0 10px 22px -12px color-mix(in srgb, var(--sp-primary) 85%, transparent);
}

/* "or", handwritten, between two hairlines */
.sp-or {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 14px 0;
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.35rem;
  color: var(--sp-ink-muted);
}

.sp-or::before,
.sp-or::after {
  content: "";
  flex: 1;
  border-top: 1px dashed var(--sp-line-strong);
}

.sp-login-links {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 2px 4px;
  margin-top: 18px;
  font-size: 0.9375rem;
  color: var(--sp-ink-muted);
}

/* First sign-in hint: a sticky note taped above the card */
.sp-note {
  position: relative;
  padding: 18px 18px 14px;
  border-radius: 6px 6px 18px 6px;
  background: var(--sp-caramel-soft);
  color: var(--sp-ink);
  box-shadow: var(--sp-shadow-md);
  transform: rotate(-1deg);
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.sp-note::before {
  content: "";
  position: absolute;
  top: -10px;
  left: 50%;
  width: 92px;
  height: 22px;
  margin-left: -46px;
  background: color-mix(in srgb, var(--sp-surface) 70%, transparent);
  border: 1px solid var(--sp-line);
  transform: rotate(2deg);
}

.sp-note__heading {
  font-family: var(--sp-font-hand);
  font-weight: 700;
  font-size: 1.45rem;
  line-height: 1.15;
  margin-bottom: 8px;
}

.sp-note__line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 0.9375rem;
  word-break: break-all;
}

.sp-note :deep(.sp-note__copy) {
  width: 36px;
  height: 36px;
  color: var(--sp-primary);
  background: color-mix(in srgb, var(--sp-surface) 70%, transparent);
}

.sp-note__small {
  margin-top: 8px;
  font-size: 0.8125rem;
  color: var(--sp-ink-muted);
}
</style>
