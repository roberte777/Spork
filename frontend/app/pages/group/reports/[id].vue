<template>
  <v-container class="sp-report">
    <SettingsPageHeader
      :eyebrow="$t('migration.report-eyebrow')"
      :title="report ? report.name : $t('group.report')"
      image="/svgs/data-reports.svg"
      tint="lavender"
    >
      <span
        v-if="report"
        class="sp-report__status"
        :class="`sp-report__status--${report.status}`"
      >{{ report.status }}</span>
      {{ report ? $d(Date.parse(report.timestamp), "short") : "" }}
      <template #actions>
        <v-btn
          variant="text"
          class="ml-n3"
          :prepend-icon="$globals.icons.backArrow"
          to="/group/migrations"
        >
          {{ $t('migration.back-to-migrations') }}
        </v-btn>
      </template>
    </SettingsPageHeader>
    <SettingsSection
      v-if="report"
      :icon="$globals.icons.timelineText"
      tint="lavender"
      :title="$t('group.report')"
      :description="$t('migration.report-description')"
      flush
    >
      <v-data-table
        class="sp-report__table"
        :headers="itemHeaders"
        :items="report.entries"
        :items-per-page="50"
        :hide-default-footer="report.entries.length <= 50"
        show-expand
      >
        <template #no-data>
          <BaseEmptyState
            compact
            doodle="list"
            :message="$t('migration.report-is-empty')"
          />
        </template>
        <template #[`item.success`]="{ item }">
          <span
            class="sp-report__ok"
            :class="item.success ? 'sp-report__ok--yes' : 'sp-report__ok--no'"
          >
            <v-icon size="18">
              {{ item.success ? $globals.icons.checkboxMarkedCircle : $globals.icons.close }}
            </v-icon>
            {{ item.success ? $t('migration.entry-ok') : $t('migration.entry-failed') }}
          </span>
        </template>
        <template #[`item.timestamp`]="{ item }">
          {{ $d(Date.parse(item.timestamp!), "short") }}
        </template>
        <template #[`item.data-table-expand`]="{ item, props }">
          <v-btn
            v-if="item.exception"
            v-bind="props"
          />
        </template>
        <template #expanded-row="{ columns, item }">
          <tr v-if="item.exception">
            <td
              class="sp-report__exception"
              :colspan="columns.length"
            >
              {{ item.exception }}
            </td>
          </tr>
        </template>
      </v-data-table>
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import { useUserApi } from "~/composables/api";
import type { ReportOut } from "~/lib/api/types/reports";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";

definePageMeta({
  middleware: ["auth"],
});

const route = useRoute();
const id = route.params.id as string;

const api = useUserApi();

const report = ref<ReportOut | null>(null);

async function getReport() {
  const { data } = await api.groupReports.getOne(id);
  report.value = data ?? null;
}

onMounted(async () => {
  await getReport();
});

const i18n = useI18n();

const itemHeaders = [
  { title: i18n.t("general.status"), value: "success" },
  { title: i18n.t("general.message"), value: "message" },
  { title: i18n.t("general.timestamp"), value: "timestamp" },
];
</script>

<style scoped>
.sp-report {
  max-width: 1080px;
  padding-bottom: 40px;
}

.sp-report__status {
  display: inline-block;
  margin-inline-end: 6px;
  padding: 1px 10px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  font-size: 0.8125rem;
  font-weight: 800;
  text-transform: capitalize;
}

.sp-report__status--success {
  background: var(--sp-success-soft);
  color: color-mix(in srgb, var(--sp-success) var(--sp-ink-mix), var(--sp-ink));
}

.sp-report__status--failure {
  background: var(--sp-error-soft);
  color: color-mix(in srgb, var(--sp-error) var(--sp-ink-mix), var(--sp-ink));
}

.sp-report__table {
  border-radius: 0 0 var(--sp-radius-lg) var(--sp-radius-lg);
}

.sp-report__ok {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-weight: 800;
  font-size: 0.875rem;
  white-space: nowrap;
}

.sp-report__ok--yes {
  color: color-mix(in srgb, var(--sp-success) var(--sp-ink-mix), var(--sp-ink));
}

.sp-report__ok--no {
  color: color-mix(in srgb, var(--sp-error) var(--sp-ink-mix), var(--sp-ink));
}

.sp-report__exception {
  padding: 14px 24px !important;
  background: var(--sp-foam);
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.8125rem;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
</style>
