<template>
  <AppAuthCard
    :eyebrow="$t('oauth.consent-eyebrow')"
    :title="$t('oauth.connect-an-app')"
    :subtitle="details ? $t('oauth.consent-subtitle', { client: details.clientName }) : undefined"
  >
    <div
      v-if="loading"
      class="sp-consent__loading"
    >
      <AppLoader />
    </div>

    <div
      v-else-if="details"
      class="sp-consent"
    >
      <div class="sp-consent__app sp-inset">
        <span class="sp-icon-tile sp-icon-tile--lavender">
          <v-icon
            :icon="$globals.icons.robot"
            size="22"
          />
        </span>
        <div class="sp-consent__app-text">
          <p class="sp-consent__app-name">
            {{ details.clientName }}
          </p>
          <p class="sp-consent__app-host">
            {{ $t('oauth.consent-redirect', { host: details.redirectHost }) }}
          </p>
        </div>
      </div>

      <p class="sp-consent__access">
        {{ $t('oauth.consent-access') }}
      </p>
      <p class="sp-consent__note">
        {{ $t('oauth.consent-revoke-hint') }}
      </p>
      <p
        v-if="userName"
        class="sp-consent__note"
      >
        {{ $t('oauth.consent-signed-in-as', { name: userName }) }}
      </p>

      <div class="sp-consent__actions">
        <v-btn
          variant="outlined"
          size="large"
          :disabled="deciding !== null"
          :loading="deciding === 'deny'"
          @click="decide(false)"
        >
          {{ $t('oauth.deny') }}
        </v-btn>
        <v-btn
          color="primary"
          variant="flat"
          size="large"
          :prepend-icon="$globals.icons.check"
          :disabled="deciding !== null"
          :loading="deciding === 'allow'"
          @click="decide(true)"
        >
          {{ $t('oauth.allow') }}
        </v-btn>
      </div>
    </div>

    <div
      v-else
      class="sp-consent"
    >
      <v-alert
        type="error"
        variant="tonal"
        :text="framed ? $t('oauth.consent-framed') : $t('oauth.consent-error')"
      />
      <div class="sp-consent__actions">
        <v-btn
          variant="text"
          :prepend-icon="$globals.icons.home"
          to="/"
        >
          {{ $t('general.home') }}
        </v-btn>
      </div>
    </div>
  </AppAuthCard>
</template>

<script setup lang="ts">
import AppAuthCard from "~/components/Layout/AppAuthCard.vue";
import { useUserApi } from "~/composables/api";
import type { OAuthRequestOut } from "~/lib/api/types/oauth";
import { isSafeRedirect } from "~/lib/oauth/redirect";

definePageMeta({
  layout: "blank",
  middleware: ["auth"],
});

const i18n = useI18n();
const route = useRoute();
const auth = useSporkAuth();
const api = useUserApi();

useSeoMeta({
  title: i18n.t("oauth.connect-an-app"),
});

const requestToken = computed(() => {
  const value = route.query.request;
  return typeof value === "string" ? value : "";
});

const userName = computed(() => auth.user.value?.fullName || auth.user.value?.username || "");

const loading = ref(true);
const details = ref<OAuthRequestOut | null>(null);
const deciding = ref<"allow" | "deny" | null>(null);
// Inside another site's frame, that site could trick a click on Allow, so the choices are never shown there
const framed = ref(false);

async function load() {
  loading.value = true;
  framed.value = window.self !== window.top;
  if (requestToken.value && !framed.value) {
    const { data } = await api.oauth.getRequest(requestToken.value);
    details.value = data;
  }
  loading.value = false;
}

async function decide(approve: boolean) {
  if (deciding.value) {
    return;
  }

  deciding.value = approve ? "allow" : "deny";
  const { data } = await api.oauth.decide(requestToken.value, approve);
  // The server only returns redirects it accepts; checked again here because a javascript: URL would run on Spork
  if (!data || !isSafeRedirect(data.redirectUrl)) {
    deciding.value = null;
    details.value = null;
    return;
  }

  // Back to the app, which may live on another site; the buttons stay disabled while the browser leaves
  window.location.assign(data.redirectUrl);
}

onMounted(load);
</script>

<style scoped>
.sp-consent {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.sp-consent__loading {
  display: flex;
  justify-content: center;
  padding: 24px 0;
}

.sp-consent__app {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
}

.sp-consent__app-text {
  min-width: 0;
}

.sp-consent__app-name {
  font-weight: 800;
  font-size: 1.0625rem;
  overflow-wrap: anywhere;
}

.sp-consent__app-host {
  margin-top: 2px;
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
  overflow-wrap: anywhere;
}

.sp-consent__access {
  line-height: 1.5;
}

.sp-consent__note {
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.sp-consent__actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 6px;
}

@media (max-width: 599.98px) {
  .sp-consent__actions > * {
    width: 100%;
  }

  /* Allow comes first on a phone, where the buttons stack */
  .sp-consent__actions {
    flex-direction: column-reverse;
  }
}
</style>
