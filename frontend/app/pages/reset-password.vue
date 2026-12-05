<template>
  <AppAuthCard
    :eyebrow="$t('user.reset-password-eyebrow')"
    :title="$t('user.reset-password')"
    :subtitle="$t('user.please-enter-password')"
  >
    <v-form
      ref="form"
      @submit.prevent="requestLink()"
    >
      <v-text-field
        v-model="state.email"
        :prepend-inner-icon="$globals.icons.email"
        autofocus
        name="login"
        :label="$t('user.email')"
        type="text"
      />
      <v-text-field
        v-model="state.password"
        :prepend-inner-icon="$globals.icons.lock"
        name="password"
        :label="$t('user.password')"
        type="password"
        :rules="[validators.required]"
      />
      <v-text-field
        v-model="state.passwordConfirm"
        validate-on="blur"
        :prepend-inner-icon="$globals.icons.lock"
        name="password"
        :label="$t('user.confirm-password')"
        type="password"
        :rules="[validators.required, passwordMatch]"
      />
      <v-btn
        :loading="state.loading"
        color="primary"
        variant="flat"
        :disabled="token === ''"
        type="submit"
        size="large"
        block
        :prepend-icon="$globals.icons.lock"
      >
        {{ token === "" ? $t("user.token-required") : $t("user.reset-password") }}
      </v-btn>
    </v-form>
    <div class="d-flex flex-wrap justify-center mt-4">
      <v-btn
        v-if="state.linkInvalid"
        variant="text"
        to="/forgot-password"
      >
        {{ $t("user.forgot-password") }}
      </v-btn>
      <v-btn
        variant="text"
        :prepend-icon="$globals.icons.arrowLeftBold"
        to="/login"
      >
        {{ $t("user.login") }}
      </v-btn>
    </div>
  </AppAuthCard>
</template>

<script setup lang="ts">
import { useUserApi } from "~/composables/api";
import { alert } from "~/composables/use-toast";
import { validators } from "@/composables/use-validators";
import { useRouteQuery } from "~/composables/use-router";
import type { VForm } from "~/types/auto-forms";

definePageMeta({
  layout: "blank",
});

const state = reactive({
  email: "",
  password: "",
  passwordConfirm: "",
  loading: false,
  error: false,
  linkInvalid: false,
});

const form = ref<VForm | null>(null);

const i18n = useI18n();
const passwordMatch = () => state.password === state.passwordConfirm || i18n.t("user.password-must-match");

// Set page title
useSeoMeta({
  title: i18n.t("user.login"),
});

// ===================
// Token Getter
const token = useRouteQuery("token", "");

// ===================
// API
const api = useUserApi();
async function requestLink() {
  if (!form.value) {
    return;
  };

  const { valid } = await form.value.validate();
  if (!valid) {
    return;
  };

  state.loading = true;
  const { response, error } = await api.users.resetPassword({
    token: token.value,
    email: state.email,
    password: state.password,
    passwordConfirm: state.passwordConfirm,
  });

  state.loading = false;

  if (response?.status === 200) {
    state.error = false;
    alert.success(i18n.t("user.password-updated"));
    await navigateTo("/login");
  }
  else if (error?.response?.status === 400) {
    state.error = true;
    state.linkInvalid = true;
    alert.error(i18n.t("user.reset-link-invalid"));
  }
  else {
    state.error = true;
    alert.error(i18n.t("events.something-went-wrong"));
  }
}
</script>
