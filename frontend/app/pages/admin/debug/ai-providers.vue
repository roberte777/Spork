<template>
  <v-container class="sp-debug">
    <SettingsPageHeader
      :eyebrow="$t('admin.debug-eyebrow')"
      :title="$t('admin.debug-ai-providers')"
      doodle="sparkle"
      tint="lavender"
    >
      {{ $t('admin.debug-ai-providers-description') }}
      <template #actions>
        <DocLink link="/documentation/getting-started/installation/ai-providers" />
      </template>
    </SettingsPageHeader>
    <v-form
      ref="uploadForm"
      @submit.prevent="testOpenAI"
    >
      <SettingsSection
        :icon="$globals.icons.robot"
        tint="lavender"
        :title="$t('admin.run-test')"
        :description="$t('admin.debug-ai-test-description')"
      >
        <v-row dense>
          <v-col
            cols="12"
            md="6"
          >
            <v-select
              v-if="groups"
              v-model="selectedGroupId"
              :items="groups"
              item-title="name"
              item-value="id"
              :label="$t('group.group')"
              clearable
              hide-details
            />
          </v-col>
          <v-col
            cols="12"
            md="6"
          >
            <v-select
              v-model="selectedProviderId"
              :items="groupProviders"
              item-title="name"
              item-value="id"
              :label="$t('group.ai-provider-settings.ai-provider')"
              clearable
              hide-details
              :disabled="!selectedGroupId"
            />
          </v-col>
        </v-row>
        <div class="sp-debug__image">
          <AppButtonUpload
            v-if="!uploadedImage"
            url="none"
            file-name="image"
            accept="image/*"
            :post="false"
            @uploaded="uploadImage"
          >
            <template #default="{ isSelecting, onButtonClick }">
              <v-btn
                variant="outlined"
                :loading="isSelecting"
                :prepend-icon="$globals.icons.fileImage"
                @click="onButtonClick"
              >
                {{ $t('recipe.upload-image') }}
              </v-btn>
            </template>
          </AppButtonUpload>
          <template v-else>
            <v-img
              v-if="uploadedImagePreviewUrl"
              :src="uploadedImagePreviewUrl"
              class="sp-debug__preview"
              max-width="220"
            />
            <v-btn
              variant="text"
              color="error"
              :prepend-icon="$globals.icons.close"
              @click="clearImage"
            >
              {{ $t("recipe.remove-image") }}
            </v-btn>
          </template>
        </div>
        <template #actions>
          <v-btn
            type="submit"
            color="primary"
            variant="flat"
            :disabled="!selectedProviderId"
            :loading="loading"
            :prepend-icon="$globals.icons.play"
          >
            {{ $t('admin.run-test') }}
          </v-btn>
        </template>
      </SettingsSection>
    </v-form>
    <SettingsSection
      v-if="response"
      class="mt-5"
      :icon="$globals.icons.textBox"
      tint="matcha"
      :title="$t('admin.test-results')"
    >
      <pre class="sp-debug__result">{{ response }}</pre>
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import { useAdminApi } from "~/composables/api";
import { useGroups } from "~/composables/use-groups";
import { alert } from "~/composables/use-toast";
import type { AIProviderSummary } from "~/lib/api/types/group";

definePageMeta({
  layout: "admin",
});

const api = useAdminApi();
const i18n = useI18n();

// Set page title
useSeoMeta({
  title: i18n.t("admin.debug-ai-providers"),
});

const loading = ref(false);
const response = ref("");

const uploadedImage = ref<Blob | File>();
const uploadedImageName = ref<string>("");
const uploadedImagePreviewUrl = ref<string>();

// Group + provider selection
const { groups } = useGroups();
const selectedGroupId = ref<string | null>(null);
const groupProviders = ref<AIProviderSummary[]>([]);
const selectedProviderId = ref<string | null>(null);

watch(selectedGroupId, (id) => {
  groupProviders.value = [];
  selectedProviderId.value = null;
  if (!id) return;
  const group = groups.value?.find(g => g.id === id);
  groupProviders.value = group?.aiProviderSettings?.providers ?? [];
});

function uploadImage(fileObject: unknown) {
  uploadedImage.value = fileObject as File;
  uploadedImageName.value = (fileObject as File).name;
  uploadedImagePreviewUrl.value = URL.createObjectURL(fileObject as File);
}

function clearImage() {
  uploadedImage.value = undefined;
  uploadedImageName.value = "";
  uploadedImagePreviewUrl.value = undefined;
}

async function testOpenAI() {
  if (!selectedProviderId.value) {
    alert.error("Please select a provider");
    return;
  }

  response.value = "";

  loading.value = true;
  const { data } = await api.debug.debugOpenAI(selectedProviderId.value, uploadedImage.value);
  loading.value = false;

  if (!data) {
    alert.error("Unable to test AI services");
  }
  else {
    response.value = data.response || (data.success ? "Test Successful" : "Test Failed");
  }
}
</script>

<style scoped>
.sp-debug {
  max-width: 920px;
  padding-bottom: 40px;
}

.sp-debug__image {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 12px;
  margin-top: 16px;
}

.sp-debug__preview {
  border-radius: var(--sp-radius-md);
}

.sp-debug__result {
  margin: 0;
  padding: 14px 16px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.8125rem;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
</style>
