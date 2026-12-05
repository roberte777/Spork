<template>
  <div class="sp-regform">
    <h3
      v-if="!hideTitle"
      class="sp-regform__title"
    >
      <span class="sp-icon-tile">
        <v-icon
          :icon="$globals.icons.user"
          size="20"
        />
      </span>
      {{ $t("user-registration.account-details") }}
    </h3>
    <v-form
      ref="domAccountForm"
      v-model="isFormValid"
      class="sp-regform__form"
      @submit.prevent
    >
      <v-text-field
        v-model="accountDetails.username.value"
        autofocus
        v-bind="inputAttrs"
        :label="$t('user.username')"
        :prepend-inner-icon="$globals.icons.user"
        autocomplete="username"
        :rules="[validators.required]"
        :error-messages="usernameErrorMessages"
        @blur="validateUsername"
      />
      <v-text-field
        v-model="accountDetails.fullName.value"
        v-bind="inputAttrs"
        :label="$t('user.full-name')"
        autocomplete="name"
        :rules="[validators.required]"
      />
      <v-text-field
        v-model="accountDetails.email.value"
        v-bind="inputAttrs"
        :prepend-inner-icon="$globals.icons.email"
        :label="$t('user.email')"
        type="email"
        autocomplete="email"
        :rules="[validators.required, validators.email]"
        :error-messages="emailErrorMessages"
        @blur="validateEmail"
      />
      <v-text-field
        v-model="credentials.password1.value"
        v-bind="inputAttrs"
        :type="pwFields.inputType.value"
        :append-inner-icon="pwFields.passwordIcon.value"
        :prepend-inner-icon="$globals.icons.lock"
        :label="$t('user.password')"
        autocomplete="new-password"
        :rules="[validators.required, validators.minLength(8), validators.maxLength(258)]"
        @click:append-inner="pwFields.togglePasswordShow"
      />

      <UserPasswordStrength v-model="credentials.password1.value" />

      <v-text-field
        v-model="credentials.password2.value"
        v-bind="inputAttrs"
        :type="pwFields.inputType.value"
        :append-inner-icon="pwFields.passwordIcon.value"
        :prepend-inner-icon="$globals.icons.lock"
        :label="$t('user.confirm-password')"
        autocomplete="new-password"
        :rules="[validators.required, credentials.passwordMatch]"
        @click:append-inner="pwFields.togglePasswordShow"
      />
      <SettingsSwitchRow
        v-model="accountDetails.advancedOptions.value"
        class="sp-regform__advanced"
        :label="$t('user.enable-advanced-content')"
        :description="$t('user.enable-advanced-content-description')"
      />
    </v-form>
  </div>
</template>

<script setup lang="ts">
import { validators } from "~/composables/use-validators";
import { useUserRegistrationForm } from "~/composables/use-users/user-registration-form";
import { usePasswordField } from "~/composables/use-passwords";
import UserPasswordStrength from "~/components/Domain/User/UserPasswordStrength.vue";
import SettingsSwitchRow from "~/components/Domain/Settings/SettingsSwitchRow.vue";

definePageMeta({ layout: "blank" });

withDefaults(defineProps<{
  /** Leave out the "Account details" heading, for pages that give the form their own */
  hideTitle?: boolean;
}>(), {
  hideTitle: false,
});

const inputAttrs = {
  validateOnBlur: true,
  class: "pb-1",
};
const emit = defineEmits(["update:modelValue"]);
const isFormValid = ref(false);

const pwFields = usePasswordField();
const {
  accountDetails,
  credentials,
  emailErrorMessages,
  usernameErrorMessages,
  validateUsername,
  validateEmail,
  domAccountForm,
} = useUserRegistrationForm();
watch(
  isFormValid,
  (val) => {
    emit("update:modelValue", val);
  },
  { immediate: true },
);
</script>

<style scoped>
.sp-regform__title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 0 16px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.3rem;
}

.sp-regform__form {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.sp-regform__advanced {
  margin-top: 6px;
  padding: 12px 16px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}
</style>
