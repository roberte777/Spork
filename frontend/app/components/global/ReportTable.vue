<template>
  <SettingsTable
    :headers="headers"
    :items="items"
    :items-per-page="50"
    title-key="name"
    :card-keys="['status', 'timestamp']"
    row-clickable
    empty-doodle="list"
    :empty-message="$t('migration.no-reports-yet')"
    @click:row="handleRowClick"
  >
    <template #[`item.category`]="{ item }">
      {{ capitalize(item.category) }}
    </template>
    <template #[`item.timestamp`]="{ item }">
      {{ $d(Date.parse(item.timestamp!), "long") }}
    </template>
    <template #[`item.status`]="{ item }">
      <span
        class="sp-report-status"
        :class="`sp-report-status--${item.status}`"
      >
        <v-icon
          size="15"
          :icon="statusIcon(item.status)"
        />
        {{ capitalize(item.status!) }}
      </span>
    </template>
    <template #actions="{ item }">
      <v-btn
        variant="text"
        color="error"
        :icon="$globals.icons.delete"
        :aria-label="$t('general.delete-with-name', { name: item.name })"
        @click.stop="deleteReport(item.id)"
      />
    </template>
  </SettingsTable>
</template>

<script setup lang="ts">
import type { ReportSummary } from "~/lib/api/types/reports";
import SettingsTable from "~/components/Domain/Settings/SettingsTable.vue";

defineProps({
  items: {
    type: Array as () => Array<ReportSummary>,
    required: true,
  },
});

const emit = defineEmits<{
  (e: "delete", id: string): void;
}>();

const i18n = useI18n();
const router = useRouter();
const { $globals } = useNuxtApp();

const headers = computed(() => [
  { title: i18n.t("general.name"), key: "name" },
  { title: i18n.t("category.category"), key: "category" },
  { title: i18n.t("general.timestamp"), key: "timestamp" },
  { title: i18n.t("general.status"), key: "status" },
]);

function handleRowClick(item: ReportSummary) {
  if (item.status === "in-progress") {
    return;
  }

  router.push(`/group/reports/${item.id}`);
}

function statusIcon(status?: string | null) {
  switch (status) {
    case "success": return $globals.icons.checkboxMarkedCircle;
    case "failure": return $globals.icons.alertCircle;
    case "in-progress": return $globals.icons.clockOutline;
    default: return $globals.icons.informationOutline;
  }
}

function capitalize(str: string) {
  return str.charAt(0).toUpperCase() + str.slice(1);
}

function deleteReport(id: string) {
  emit("delete", id);
}
</script>

<style scoped>
.sp-report-status {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 10px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  font-size: 0.8125rem;
  font-weight: 800;
  white-space: nowrap;
}

.sp-report-status--success {
  background: var(--sp-success-soft);
  color: color-mix(in srgb, var(--sp-success) var(--sp-ink-mix), var(--sp-ink));
}

.sp-report-status--failure {
  background: var(--sp-error-soft);
  color: color-mix(in srgb, var(--sp-error) var(--sp-ink-mix), var(--sp-ink));
}

.sp-report-status--partial,
.sp-report-status--in-progress {
  background: var(--sp-warning-soft);
  color: color-mix(in srgb, var(--sp-warning) var(--sp-ink-mix), var(--sp-ink));
}
</style>
