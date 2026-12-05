<template>
  <v-container class="sp-maint">
    <BaseDialog
      v-model="state.storageDetails"
      bottom-sheet
      :title="$t('admin.maintenance.storage-details')"
      :icon="$globals.icons.folderOutline"
    >
      <v-card-text>
        <dl
          v-if="storageDetails"
          class="sp-maint__storage"
        >
          <div
            v-for="(value, key) in storageDetails"
            :key="`item-${key}`"
            class="sp-maint__storage-row"
          >
            <dt>{{ storageDetailsText(key) }}</dt>
            <dd>{{ value }}</dd>
          </div>
        </dl>
        <AppLoader
          v-else
          small
        />
      </v-card-text>
    </BaseDialog>

    <SettingsPageHeader
      :eyebrow="$t('admin.maintenance.eyebrow')"
      :title="$t('admin.maintenance.page-title')"
      doodle="pot"
      tint="matcha"
    >
      {{ $t('admin.maintenance.page-description') }}
    </SettingsPageHeader>

    <SettingsSection
      :icon="$globals.icons.folderOutline"
      tint="matcha"
      :title="$t('admin.maintenance.summary-title')"
      :description="$t('admin.maintenance.summary-description')"
    >
      <template #aside>
        <v-btn
          variant="tonal"
          :loading="state.fetchingInfo"
          :prepend-icon="$globals.icons.refresh"
          @click="getSummary"
        >
          {{ $t("admin.maintenance.button-label-get-summary") }}
        </v-btn>
      </template>
      <div class="sp-maint__tiles">
        <StatsCards
          v-for="(item, i) in info"
          :key="item.name"
          class="sp-stagger-item"
          :style="{ '--i': i }"
          :icon="item.icon"
          :tint="item.tint"
        >
          <template #value>
            {{ item.value }}
          </template>
          <template #title>
            {{ item.name }}
          </template>
        </StatsCards>
      </div>
      <v-btn
        variant="text"
        color="primary"
        class="mt-3 ml-n3"
        :prepend-icon="$globals.icons.folderOutline"
        @click="openDetails"
      >
        {{ $t("admin.maintenance.button-label-open-details") }}
      </v-btn>
    </SettingsSection>

    <SettingsSection
      :icon="$globals.icons.broom"
      tint="caramel"
      :title="$t('admin.mainentance.actions-title')"
    >
      <template #description>
        <i18n-t keypath="admin.maintenance.actions-description">
          <template #destructive_in_bold>
            <b>{{ $t("admin.maintenance.actions-description-destructive") }}</b>
          </template>
          <template #irreversible_in_bold>
            <b>{{ $t("admin.maintenance.actions-description-irreversible") }}</b>
          </template>
        </i18n-t>
      </template>
      <v-progress-linear
        v-if="state.actionLoading"
        indeterminate
        color="primary"
        class="mb-2"
      />
      <ul class="sp-maint__actions">
        <li
          v-for="action in actions"
          :key="action.name"
          class="sp-maint__action"
        >
          <span class="sp-icon-tile sp-icon-tile--caramel">
            <v-icon
              :icon="action.icon"
              size="20"
            />
          </span>
          <div class="sp-maint__action-text">
            <p class="sp-maint__action-name">
              {{ action.name }}
            </p>
            <p class="sp-maint__action-desc">
              {{ action.subtitle }}
            </p>
          </div>
          <v-btn
            variant="outlined"
            color="error"
            class="sp-maint__run"
            :disabled="state.actionLoading"
            :prepend-icon="$globals.icons.play"
            @click="confirmAction(action)"
          >
            {{ $t("general.run") }}
          </v-btn>
        </li>
      </ul>
    </SettingsSection>

    <BaseDialog
      v-model="state.confirmDialog"
      bottom-sheet
      color="error"
      :title="$t('general.confirm')"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="runPendingAction"
    >
      <v-card-text v-if="pendingAction">
        <p class="font-weight-bold mb-1">
          {{ pendingAction.name }}
        </p>
        <p>{{ pendingAction.subtitle }}</p>
        <p class="mt-3 text-medium-emphasis">
          {{ $t("admin.maintenance.cannot-be-undone") }}
        </p>
      </v-card-text>
    </BaseDialog>
  </v-container>
</template>

<script setup lang="ts">
import { useAdminApi } from "~/composables/api";
import type { MaintenanceStorageDetails, MaintenanceSummary } from "~/lib/api/types/admin";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";

definePageMeta({
  layout: "admin",
});

const state = reactive({
  storageDetails: false,
  storageDetailsLoading: false,
  fetchingInfo: false,
  actionLoading: false,
  confirmDialog: false,
});

const adminApi = useAdminApi();
const i18n = useI18n();

// Set page title
useSeoMeta({
  title: i18n.t("admin.maintenance.page-title"),
});

// ==========================================================================
// General Info

const infoResults = ref<MaintenanceSummary>({
  dataDirSize: i18n.t("about.unknown-version"),
  cleanableDirs: 0,
  cleanableImages: 0,
});

onMounted(() => {
  getSummary();
});

async function getSummary() {
  state.fetchingInfo = true;
  const { data } = await adminApi.maintenance.getInfo();

  infoResults.value = data ?? {
    dataDirSize: i18n.t("about.unknown-version"),
    cleanableDirs: 0,
    cleanableImages: 0,
  };

  state.fetchingInfo = false;
}

const { $globals } = useNuxtApp();

const info = computed(() => {
  return [
    {
      name: i18n.t("admin.maintenance.info-description-data-dir-size"),
      value: infoResults.value.dataDirSize,
      icon: $globals.icons.database,
      tint: "matcha" as const,
    },
    {
      name: i18n.t("admin.maintenance.info-description-cleanable-directories"),
      value: infoResults.value.cleanableDirs,
      icon: $globals.icons.folderOutline,
      tint: "caramel" as const,
    },
    {
      name: i18n.t("admin.maintenance.info-description-cleanable-images"),
      value: infoResults.value.cleanableImages,
      icon: $globals.icons.fileImage,
      tint: "lavender" as const,
    },
  ];
});

// ==========================================================================
// Storage Details

const storageTitles: { [key: string]: string } = {
  tempDirSize: i18n.t("admin.maintenance.storage.title-temporary-directory") as string,
  backupsDirSize: i18n.t("admin.maintenance.storage.title-backups-directory") as string,
  groupsDirSize: i18n.t("admin.maintenance.storage.title-groups-directory") as string,
  recipesDirSize: i18n.t("admin.maintenance.storage.title-recipes-directory") as string,
  userDirSize: i18n.t("admin.maintenance.storage.title-user-directory") as string,
};

function storageDetailsText(key: string) {
  return storageTitles[key] ?? i18n.t("about.unknown-version");
}

const storageDetails = ref<MaintenanceStorageDetails | null>(null);

async function openDetails() {
  state.storageDetailsLoading = true;
  state.storageDetails = true;

  const { data } = await adminApi.maintenance.getStorageDetails();

  if (data) {
    storageDetails.value = data;
  }

  state.storageDetailsLoading = true;
}

// ==========================================================================
// Actions

async function handleCleanDirectories() {
  state.actionLoading = true;
  await adminApi.maintenance.cleanRecipeFolders();
  state.actionLoading = false;
}

async function handleCleanImages() {
  state.actionLoading = true;
  await adminApi.maintenance.cleanImages();
  state.actionLoading = false;
}

async function handleCleanTemp() {
  state.actionLoading = true;
  await adminApi.maintenance.cleanTemp();
  state.actionLoading = false;
}

interface MaintenanceAction {
  name: string;
  subtitle: string;
  icon: string;
  handler: () => Promise<void>;
}

const actions: MaintenanceAction[] = [
  {
    name: i18n.t("admin.maintenance.action-clean-directories-name"),
    handler: handleCleanDirectories,
    subtitle: i18n.t("admin.maintenance.action-clean-directories-description"),
    icon: $globals.icons.folderOutline,
  },
  {
    name: i18n.t("admin.maintenance.action-clean-temporary-files-name"),
    handler: handleCleanTemp,
    subtitle: i18n.t("admin.maintenance.action-clean-temporary-files-description"),
    icon: $globals.icons.file,
  },
  {
    name: i18n.t("admin.maintenance.action-clean-images-name"),
    handler: handleCleanImages,
    subtitle: i18n.t("admin.maintenance.action-clean-images-description"),
    icon: $globals.icons.fileImage,
  },
];

// The clean-up actions delete files, so each one asks first
const pendingAction = ref<MaintenanceAction | null>(null);

function confirmAction(action: MaintenanceAction) {
  pendingAction.value = action;
  state.confirmDialog = true;
}

async function runPendingAction() {
  const action = pendingAction.value;
  pendingAction.value = null;
  if (action) {
    await action.handler();
    getSummary();
  }
}
</script>

<style scoped>
.sp-maint {
  max-width: 920px;
  padding-bottom: 40px;
}

.sp-maint__tiles {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 12px;
}

.sp-maint__actions {
  list-style: none;
  margin: 0;
  padding: 0;
}

.sp-maint__action {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 0;
}

.sp-maint__action + .sp-maint__action {
  border-top: 1px solid var(--sp-line);
}

.sp-maint__action-text {
  flex: 1 1 auto;
  min-width: 0;
}

.sp-maint__action-name {
  font-weight: 800;
}

.sp-maint__action-desc {
  margin-top: 2px;
  font-size: 0.875rem;
  line-height: 1.45;
  color: var(--sp-ink-muted);
}

.sp-maint__run {
  flex: none;
}

.sp-maint__storage {
  margin: 0;
}

.sp-maint__storage-row {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 10px 0;
}

.sp-maint__storage-row + .sp-maint__storage-row {
  border-top: 1px solid var(--sp-line);
}

.sp-maint__storage-row dt {
  font-weight: 700;
}

.sp-maint__storage-row dd {
  margin: 0;
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.875rem;
}

@media (max-width: 599.98px) {
  .sp-maint__tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .sp-maint__tiles > :first-child {
    grid-column: 1 / -1;
  }

  .sp-maint__action {
    flex-wrap: wrap;
  }

  .sp-maint__action-text {
    flex-basis: calc(100% - 56px);
  }

  .sp-maint__run {
    margin-inline-start: 54px;
  }
}
</style>
