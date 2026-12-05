<template>
  <v-container class="sp-backups">
    <!-- Delete Dialog -->
    <BaseDialog
      v-model="state.deleteDialog"
      bottom-sheet
      :title="$t('settings.backup.delete-backup')"
      color="error"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="deleteBackup()"
    >
      <v-card-text>
        <p>{{ $t("general.confirm-delete-generic") }}</p>
        <p class="sp-backups__target">
          <v-icon
            size="18"
            :icon="$globals.icons.zip"
          />
          {{ deleteTarget }}
        </p>
      </v-card-text>
    </BaseDialog>

    <!-- Restore Dialog -->
    <BaseDialog
      v-model="state.importDialog"
      bottom-sheet
      color="error"
      :title="$t('settings.backup.backup-restore')"
      :icon="$globals.icons.backupRestore"
    >
      <v-card-text>
        <p class="sp-backups__target mt-0 mb-4">
          <v-icon
            size="18"
            :icon="$globals.icons.zip"
          />
          {{ selected }}
        </p>
        <v-alert
          type="error"
          variant="tonal"
          class="mb-3"
        >
          <i18n-t keypath="settings.backup.back-restore-description">
            <template #cannot-be-undone>
              <b> {{ $t('settings.backup.cannot-be-undone') }} </b>
            </template>
          </i18n-t>
        </v-alert>

        <p>
          <i18n-t keypath="settings.backup.postgresql-note">
            <template #backup-restore-process>
              <a href="https://roberte777.github.io/Spork/documentation/getting-started/usage/backups-and-restoring/">{{
                $t('settings.backup.backup-restore-process-in-the-documentation') }}</a>
            </template>
          </i18n-t>
        </p>

        <v-checkbox
          v-model="state.confirmImport"
          class="checkbox-top mt-2"
          color="error"
          hide-details
          :label="$t('settings.backup.irreversible-acknowledgment')"
        />
        <v-progress-linear
          v-if="state.runningRestore"
          color="error"
          indeterminate
          class="mt-3"
        />
      </v-card-text>
      <template #custom-card-action>
        <v-btn
          color="error"
          variant="flat"
          :disabled="!state.confirmImport || state.runningRestore"
          :loading="state.runningRestore"
          :prepend-icon="$globals.icons.backupRestore"
          @click="restoreBackup(selected)"
        >
          {{ $t('settings.backup.restore-backup') }}
        </v-btn>
      </template>
    </BaseDialog>

    <SettingsPageHeader
      :eyebrow="$t('settings.backup.eyebrow')"
      :title="$t('sidebar.backups')"
      doodle="book"
      tint="lavender"
    >
      {{ $t('settings.backup.experimental-description') }}
      <template #actions>
        <v-btn
          color="primary"
          variant="flat"
          :loading="state.runningBackup"
          :prepend-icon="$globals.icons.createAlt"
          @click="createBackup"
        >
          {{ $t("settings.backup.create-heading") }}
        </v-btn>
      </template>
    </SettingsPageHeader>

    <SettingsSection
      :icon="$globals.icons.database"
      tint="lavender"
      :title="$t('settings.backup.your-backups')"
      :description="$t('settings.backup.your-backups-description')"
    >
      <template
        v-if="(backups.imports || []).length > 0"
        #aside
      >
        <span class="sp-sticker sp-sticker--foam">
          {{ $t('data-pages.item-count', { count: (backups.imports || []).length }, (backups.imports || []).length) }}
        </span>
      </template>
      <SettingsTable
        :headers="state.headers"
        :items="backups.imports || []"
        item-value="name"
        :items-per-page="-1"
        title-key="name"
        :card-keys="['date', 'size']"
        empty-doodle="book"
        :empty-message="$t('settings.backup.no-backups-yet')"
      >
        <template #[`item.name`]="{ item }">
          <span class="sp-backups__name">
            <v-icon
              size="18"
              :icon="$globals.icons.zip"
            />
            {{ item.name }}
          </span>
        </template>
        <template #[`item.date`]="{ item }">
          {{ $d(Date.parse(item.date)) }}
        </template>
        <template #actions="{ item }">
          <v-btn
            variant="text"
            :icon="$globals.icons.download"
            :aria-label="$t('settings.backup.download-backup', { name: item.name })"
            @click="downloadBackup(item.name)"
          />
          <v-menu location="bottom end">
            <template #activator="{ props: menuProps }">
              <v-btn
                v-bind="menuProps"
                variant="text"
                :icon="$globals.icons.dotsVertical"
                :aria-label="$t('data-pages.actions-for', { name: item.name })"
              />
            </template>
            <v-list density="comfortable">
              <v-list-item
                :prepend-icon="$globals.icons.download"
                :title="$t('general.download')"
                @click="downloadBackup(item.name)"
              />
              <v-divider class="my-1" />
              <v-list-item
                :prepend-icon="$globals.icons.backupRestore"
                :title="$t('settings.backup.restore-backup')"
                base-color="error"
                @click="setSelected(item); state.importDialog = true"
              />
              <v-list-item
                :prepend-icon="$globals.icons.delete"
                :title="$t('general.delete')"
                base-color="error"
                @click="state.deleteDialog = true; deleteTarget = item.name"
              />
            </v-list>
          </v-menu>
        </template>
      </SettingsTable>
    </SettingsSection>

    <SettingsSection
      :icon="$globals.icons.upload"
      tint="caramel"
      :title="$t('settings.backup.upload-a-backup')"
      :description="$t('settings.backup.upload-a-backup-description')"
    >
      <div
        ref="dropArea"
        class="sp-drop"
        :class="{ 'sp-drop--over': isOverDropZone, 'sp-drop--busy': uploading }"
      >
        <BaseDoodle
          name="tote"
          :size="56"
          :animation="isOverDropZone ? 'wiggle' : 'bob'"
          class="sp-drop__doodle"
        />
        <p class="sp-drop__text">
          {{ isOverDropZone ? $t('settings.backup.drop-it-here') : $t('settings.backup.drop-a-zip') }}
        </p>
        <AppButtonUpload
          url="/api/admin/backups/upload"
          accept=".zip"
          @uploaded="refreshBackups()"
        >
          <template #default="{ isSelecting, onButtonClick }">
            <v-btn
              variant="outlined"
              :loading="isSelecting || uploading"
              :prepend-icon="$globals.icons.upload"
              @click="onButtonClick"
            >
              {{ $t('settings.backup.choose-a-file') }}
            </v-btn>
          </template>
        </AppButtonUpload>
      </div>
    </SettingsSection>

    <p class="sp-backups__migrations">
      <NuxtLink to="/group/migrations">
        {{ $t('recipe.looking-for-migrations') }}
      </NuxtLink>
    </p>
  </v-container>
</template>

<script setup lang="ts">
import { useDropZone } from "@vueuse/core";
import { useAdminApi, useUserApi } from "~/composables/api";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import SettingsTable from "~/components/Domain/Settings/SettingsTable.vue";
import type { AllBackups } from "~/lib/api/types/admin";
import { alert } from "~/composables/use-toast";

definePageMeta({
  layout: "admin",
});

const i18n = useI18n();

const adminApi = useAdminApi();
const selected = ref("");

const backups = ref<AllBackups>({
  imports: [],
  templates: [],
});

async function refreshBackups() {
  const { data } = await adminApi.backups.getAll();
  if (data) {
    backups.value = data;
  }
}

async function createBackup() {
  state.runningBackup = true;
  const { data } = await adminApi.backups.create();

  if (data?.error === false) {
    refreshBackups();
    alert.success(i18n.t("settings.backup.backup-created"));
  }
  else {
    alert.error(i18n.t("settings.backup.error-creating-backup-see-log-file"));
  }
  state.runningBackup = false;
}

async function restoreBackup(fileName: string) {
  state.runningRestore = true;
  const { error } = await adminApi.backups.restore(fileName);

  if (error) {
    console.log(error);
    state.importDialog = false;
    state.runningRestore = false;
    alert.error(i18n.t("settings.backup.restore-fail"));
  }
  else {
    alert.success(i18n.t("settings.backup.restore-success"));
    setTimeout(() => {
      window.location.reload();
    }, 500);
  }
}

const deleteTarget = ref("");

async function deleteBackup() {
  const { data } = await adminApi.backups.delete(deleteTarget.value);

  if (!data?.error) {
    alert.success(i18n.t("settings.backup.backup-deleted"));
    refreshBackups();
  }
}

const state = reactive({
  confirmImport: false,
  deleteDialog: false,
  importDialog: false,
  runningBackup: false,
  runningRestore: false,
  headers: [
    { title: i18n.t("general.name"), value: "name" },
    { title: i18n.t("general.created"), value: "date" },
    { title: i18n.t("export.size"), value: "size" },
  ],
});

function setSelected(data: { name: string; date: string }) {
  if (!data.name) {
    return;
  }
  selected.value = data.name;
}

const backupsFileNameDownload = (fileName: string) => `api/admin/backups/${fileName}`;

const userApi = useUserApi();
function downloadBackup(fileName: string) {
  userApi.utils.download(backupsFileNameDownload(fileName));
}

// Drop a .zip on the upload area to upload it, the same way the file picker does
const dropArea = ref<HTMLElement | null>(null);
const uploading = ref(false);

async function uploadBackup(files: File[] | null) {
  if (uploading.value || !files?.length) {
    return;
  }
  const file = files.find(f => f.name.toLowerCase().endsWith(".zip"));
  if (!file) {
    alert.error(i18n.t("settings.backup.drop-not-a-zip"));
    return;
  }
  uploading.value = true;
  const formData = new FormData();
  formData.append("archive", file);
  try {
    await userApi.upload.file("/api/admin/backups/upload", formData);
    await refreshBackups();
  }
  catch (error) {
    console.error(error);
    alert.error(i18n.t("settings.backup.upload-failed"));
  }
  finally {
    uploading.value = false;
  }
}

const { isOverDropZone } = useDropZone(dropArea, { onDrop: uploadBackup });

useSeoMeta({
  title: i18n.t("sidebar.backups"),
});

onMounted(refreshBackups);

useHead({
  title: i18n.t("sidebar.backups"),
});
</script>

<style scoped>
.sp-backups {
  max-width: 920px;
  padding-bottom: 40px;
}

.sp-backups__name {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.875rem;
  word-break: break-all;
}

.sp-backups__target {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 8px 14px;
  border-radius: var(--sp-radius-sm);
  background: var(--sp-error-soft);
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.875rem;
  font-weight: 700;
  word-break: break-all;
}

.sp-drop {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  padding: 26px 16px 22px;
  border: 2px dashed var(--sp-line-strong);
  border-radius: var(--sp-radius-lg);
  background: var(--sp-foam);
  text-align: center;
  transition:
    border-color var(--sp-dur) var(--sp-ease-out),
    background-color var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur) var(--sp-ease-pop);
}

.sp-drop--over {
  border-color: var(--sp-primary);
  background: var(--sp-primary-soft);
  transform: scale(1.01);
}

.sp-drop__doodle {
  color: var(--sp-ink);
}

.sp-drop__text {
  font-weight: 700;
  color: var(--sp-ink-muted);
}

.sp-backups__migrations {
  margin-top: 24px;
  text-align: center;
  font-weight: 700;
}

.sp-backups__migrations a {
  color: var(--sp-primary-ink);
  text-decoration-thickness: 1.5px;
  text-underline-offset: 0.2em;
}

.sp-backups :deep(.checkbox-top .v-selection-control) {
  align-items: flex-start;
}
</style>
