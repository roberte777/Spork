<template>
  <AppAuthCard
    :eyebrow="$t('user.forgot-password-eyebrow')"
    :title="$t('user.forgot-password')"
    :subtitle="$t('user.forgot-password-text')"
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
        :rules="[validators.email]"
      />
      <v-btn
        :loading="state.loading"
        color="primary"
        variant="flat"
        type="submit"
        size="large"
        block
        :prepend-icon="$globals.icons.email"
      >
        {{ $t("user.reset-password") }}
      </v-btn>
    </v-form>
    <div class="d-flex justify-center mt-4">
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
import { validators } from "~/composables/use-validators";
import type { VForm } from "~/types/auto-forms";

definePageMeta({
  layout: "blank",
});

const form = ref<VForm | null>(null);

const state = reactive({
  email: "",
  loading: false,
  error: false,
});

const i18n = useI18n();

// Set page title
useSeoMeta({
  title: i18n.t("user.login"),
});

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
  // TODO: Fix Response to send meaningful error
  const { response } = await api.email.sendForgotPassword({ email: state.email });

  state.loading = false;

  if (response?.status === 200) {
    state.error = false;
    alert.success(i18n.t("profile.email-sent"));
    await navigateTo("/login");
  }
  else {
    state.error = true;
    alert.error(i18n.t("profile.error-sending-email"));
  }
}
</script>
