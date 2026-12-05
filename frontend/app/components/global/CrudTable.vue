<template>
  <div class="sp-crud">
    <!-- Toolbar: search on the left, the page's other actions and the one primary action on the right -->
    <div class="sp-crud__bar">
      <v-text-field
        v-model="search"
        class="sp-crud__search"
        :prepend-inner-icon="$globals.icons.search"
        :placeholder="$t('search.search')"
        :aria-label="$t('search.search')"
        variant="solo-filled"
        flat
        density="comfortable"
        hide-details
        clearable
        rounded
      />
      <div class="sp-crud__tools">
        <slot name="button-row" />
        <v-menu
          v-if="tableConfig.hideColumns"
          :close-on-content-click="false"
          location="bottom end"
        >
          <template #activator="{ props: activatorProps }">
            <v-btn
              variant="outlined"
              :prepend-icon="$globals.icons.cog"
              v-bind="activatorProps"
            >
              {{ $t("data-pages.columns") }}
            </v-btn>
          </template>
          <v-card class="sp-crud__columns">
            <p class="sp-crud__columns-title">
              {{ $t("data-pages.shown-columns") }}
            </p>
            <v-checkbox
              v-for="itemValue in localHeaders"
              :key="itemValue.value"
              v-model="itemValue.show"
              density="compact"
              :label="itemValue.text"
              hide-details
            />
          </v-card>
        </v-menu>
      </div>
      <div
        v-if="$slots.primary"
        class="sp-crud__primary"
      >
        <slot name="primary" />
      </div>
    </div>

    <!-- Bulk actions appear once rows are ticked -->
    <v-expand-transition>
      <div
        v-if="bulkActions.length > 0 && selected.length > 0"
        class="sp-crud__selection"
        role="region"
        :aria-label="$t('general.selected')"
      >
        <span class="sp-crud__selection-count">
          {{ $t("data-pages.selected-items", { count: selected.length }, selected.length) }}
        </span>
        <div class="sp-crud__selection-actions">
          <v-btn
            v-for="action in bulkActions"
            :key="action.event"
            :prepend-icon="action.icon"
            :color="action.event.startsWith('delete') ? 'error' : undefined"
            variant="tonal"
            size="small"
            @click="runBulkAction(action.event)"
          >
            {{ action.text }}
          </v-btn>
          <v-btn
            variant="text"
            size="small"
            @click="selected = []"
          >
            {{ $t("search.clear-selection") }}
          </v-btn>
        </div>
      </div>
    </v-expand-transition>

    <SettingsTable
      v-model="selected"
      v-model:sort-by="sortBy"
      :headers="activeHeaders"
      :title-key="cardTitleKey"
      :items="data || []"
      :search="search || ''"
      :show-select="bulkActions.length > 0"
      :items-per-page="15"
      row-clickable
      :empty-title="$t('data-pages.nothing-here-yet')"
      :empty-message="$t('data-pages.nothing-here-yet-message')"
      @click:row="$emit('edit-one', $event)"
    >
      <template
        v-for="header in activeHeaders"
        :key="header.value"
        #[`item.${header.value}`]="{ item }"
      >
        <slot
          :name="'item.' + header.value"
          v-bind="{ item }"
        >
          <SettingsIdChip
            v-if="header.value === 'id' && item.id"
            :value="String(item.id)"
          />
          <template v-else>
            {{ item[header.value] }}
          </template>
        </slot>
      </template>
      <template #actions="{ item }">
        <v-menu location="bottom end">
          <template #activator="{ props: menuProps }">
            <v-btn
              v-bind="menuProps"
              variant="text"
              :icon="$globals.icons.dotsVertical"
              :aria-label="$t('data-pages.actions-for', { name: item.name || item.title || item.id })"
              class="sp-crud__row-menu"
            />
          </template>
          <v-list
            density="comfortable"
            class="sp-crud__menu"
          >
            <v-list-item
              :prepend-icon="$globals.icons.edit"
              :title="$t('general.edit')"
              @click="$emit('edit-one', item)"
            />
            <v-divider class="my-1" />
            <v-list-item
              :prepend-icon="$globals.icons.delete"
              :title="$t('general.delete')"
              base-color="error"
              @click="$emit('delete-one', item)"
            />
          </v-list>
        </v-menu>
      </template>
    </SettingsTable>

    <div class="sp-crud__foot">
      <slot name="button-bottom" />
      <v-btn
        variant="text"
        :prepend-icon="$globals.icons.download"
        @click="downloadAsJson(data, 'export.json')"
      >
        {{ $t("general.download") }}
      </v-btn>
    </div>
  </div>
</template>

<script setup lang="ts">
import { downloadAsJson } from "~/composables/use-utils";
import SettingsTable from "~/components/Domain/Settings/SettingsTable.vue";
import SettingsIdChip from "~/components/Domain/Settings/SettingsIdChip.vue";

export interface TableConfig {
  hideColumns: boolean;
  canExport: boolean;
}

export interface TableHeaders {
  text: string;
  value: string;
  show: boolean;
  align?: "start" | "center" | "end";
  sortable?: boolean;
  sort?: (a: any, b: any) => number;
}

export interface BulkAction {
  icon: string;
  text: string;
  event: string;
}

const props = defineProps({
  tableConfig: {
    type: Object as () => TableConfig,
    default: () => ({
      hideColumns: false,
      canExport: false,
    }),
  },
  headers: {
    type: Array as () => TableHeaders[],
    required: true,
  },
  data: {
    type: Array as () => any[],
    required: true,
  },
  bulkActions: {
    type: Array as () => BulkAction[],
    default: () => [],
  },
  initialSort: {
    type: String,
    default: "id",
  },
  initialSortDesc: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits<{
  (e: "delete-one" | "edit-one", item: any): void;
  (e: "bulk-action", event: string, items: any[]): void;
}>();

const sortBy = ref<{ key: string; order: "asc" | "desc" }[]>([{
  key: props.initialSort,
  order: props.initialSortDesc ? "desc" : "asc",
}]);

// ===========================================================
// Reactive Headers
// A local copy, so the column menu can show and hide columns
const localHeaders = ref([...props.headers]);

watch(() => props.headers, (newHeaders) => {
  localHeaders.value = [...newHeaders];
}, { deep: true });

const activeHeaders = computed(() =>
  localHeaders.value
    .filter(header => header.show)
    .map(header => ({ ...header, title: header.text, key: header.value })),
);

// Phone cards are titled by the row's name, never its ID chip (whose copy button can't sit inside the title button)
const cardTitleKey = computed(() => {
  const keys = activeHeaders.value.map(header => header.value);
  if (keys.includes("name")) return "name";
  return keys.find(key => key !== "id") ?? "";
});

const selected = ref<any[]>([]);

// ===========================================================
// Bulk Actions
function runBulkAction(event: string) {
  emit("bulk-action", event, selected.value);
  selected.value = [];
}

const search = ref<string | null>("");
</script>

<style scoped>
.sp-crud__bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px 16px;
  padding: 0 0 14px;
}

.sp-crud__search {
  flex: 1 1 260px;
  max-width: 380px;
}

.sp-crud__tools {
  flex: 1 1 auto;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
}

.sp-crud__selection {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 14px;
  margin-bottom: 12px;
  padding: 8px 10px 8px 16px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-primary-soft);
  color: var(--sp-primary-ink);
}

.sp-crud__selection-count {
  font-weight: 800;
}

.sp-crud__selection-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-inline-start: auto;
}

.sp-crud__columns {
  padding: 10px 14px 12px;
  min-width: 220px;
}

.sp-crud__columns-title {
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
  margin-bottom: 4px;
}

.sp-crud__menu {
  min-width: 180px;
}

.sp-crud__foot {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
  padding-top: 14px;
  margin-top: 4px;
  border-top: 2px dashed var(--sp-line);
}

.sp-crud__primary {
  flex: none;
  display: flex;
}

@media (max-width: 599.98px) {
  .sp-crud__search {
    max-width: none;
    flex-basis: 100%;
  }

  /* The one primary action leads on phones; the quieter ones follow in a row that scrolls sideways */
  .sp-crud__primary {
    order: -1;
    flex: 1 0 100%;
  }

  .sp-crud__primary :deep(.v-btn) {
    flex: 1 1 auto;
  }

  .sp-crud__tools {
    flex-wrap: nowrap;
    justify-content: flex-start;
    gap: 6px;
    margin: 0 -16px;
    padding: 2px 16px;
    overflow-x: auto;
    scrollbar-width: none;
  }

  .sp-crud__tools::-webkit-scrollbar {
    display: none;
  }

  .sp-crud__tools :deep(.v-btn) {
    flex: none;
    --v-btn-height: 38px;
    padding-inline: 12px;
  }
}
</style>
