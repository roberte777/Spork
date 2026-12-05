<template>
  <!-- Create Dialog -->
  <BaseDialog
    v-model="createDialog"
    :title="createTitle || $t('general.create')"
    :icon="icon"
    color="primary"
    max-width="600px"
    width="100%"
    :submit-disabled="!createFormValid"
    can-confirm
    @confirm="emit('create-one', createForm.data)"
  >
    <div class="mx-2 mt-2">
      <slot name="create-dialog-top" />
      <AutoForm
        v-model="createForm.data"
        v-model:is-valid="createFormValid"
        :items="createForm.items"
        class="py-2"
      />
    </div>
  </BaseDialog>

  <!-- Edit Dialog -->
  <BaseDialog
    v-model="editDialog"
    :title="editTitle || $t('general.edit')"
    :icon="icon"
    color="primary"
    max-width="600px"
    width="100%"
    :submit-disabled="!editFormValid"
    can-confirm
    @confirm="emit('edit-one', editForm.data)"
  >
    <div class="mx-2 mt-2">
      <slot name="edit-dialog-top" />
      <AutoForm
        v-model="editForm.data"
        v-model:is-valid="editFormValid"
        :items="editForm.items"
        class="py-2"
      />
      <slot name="edit-dialog-bottom" />
    </div>
    <template #custom-card-action>
      <slot name="edit-dialog-custom-action" />
    </template>
  </BaseDialog>

  <!-- Delete Dialog -->
  <BaseDialog
    v-model="deleteDialog"
    bottom-sheet
    :title="$t('general.confirm')"
    :icon="$globals.icons.alertCircle"
    color="error"
    can-confirm
    @confirm="$emit('deleteOne', deleteTarget.id)"
  >
    <v-card-text>
      <p>{{ $t("general.confirm-delete-generic") }}</p>
      <p
        v-if="deleteTarget"
        class="sp-delete-target"
      >
        <v-icon
          :icon="icon"
          size="18"
        />
        {{ deleteTarget.name || deleteTarget.title || deleteTarget.id }}
      </p>
      <slot name="delete-dialog-bottom" />
    </v-card-text>
  </BaseDialog>

  <!-- Bulk Delete Dialog -->
  <BaseDialog
    v-model="bulkDeleteDialog"
    bottom-sheet
    width="650px"
    :title="$t('general.confirm')"
    :icon="$globals.icons.alertCircle"
    color="error"
    can-confirm
    @confirm="$emit('bulk-action', 'delete-selected', bulkDeleteTarget)"
  >
    <v-card-text>
      <p class="mb-3">
        {{ $t('general.confirm-delete-generic-items') }}
      </p>
      <ul class="sp-delete-list">
        <li
          v-for="item in bulkDeleteTarget"
          :key="item.id"
        >
          {{ item.name || item.title || item.id }}
        </li>
      </ul>
      <slot name="delete-dialog-bottom" />
    </v-card-text>
  </BaseDialog>

  <SettingsSection
    class="sp-data-section"
    :icon="icon"
    :title="title"
  >
    <template
      v-if="(data || []).length > 0"
      #aside
    >
      <span class="sp-sticker sp-sticker--foam">
        {{ $t("data-pages.item-count", { count: (data || []).length }, (data || []).length) }}
      </span>
    </template>
    <CrudTable
      :headers="tableHeaders"
      :table-config="tableConfig"
      :data="data || []"
      :bulk-actions="bulkActions"
      :initial-sort="initialSort"
      @edit-one="editEventHandler"
      @delete-one="deleteEventHandler"
      @bulk-action="handleBulkAction"
    >
      <template
        v-for="slotName in itemSlotNames"
        #[slotName]="slotProps"
      >
        <slot
          :name="slotName"
          v-bind="slotProps"
        />
      </template>
      <template #primary>
        <BaseButton
          create
          @click="createDialog = true"
        >
          {{ $t("general.create") }}
        </BaseButton>
      </template>
      <template #button-row>
        <slot name="table-button-row" />
      </template>
      <template #button-bottom>
        <slot name="table-button-bottom" />
      </template>
    </CrudTable>
  </SettingsSection>
</template>

<script setup lang="ts">
import type { TableHeaders, TableConfig, BulkAction } from "~/components/global/CrudTable.vue";
import type { AutoFormItems } from "~/types/auto-forms";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";

const slots = useSlots();

const emit = defineEmits<{
  (e: "deleteOne", id: string): void;
  (e: "deleteMany", ids: string[]): void;
  (e: "create-one" | "edit-one", data: any): void;
  (e: "bulk-action", event: string, items: any[]): void;
}>();

const tableHeaders = defineModel<TableHeaders[]>("tableHeaders", { required: true });
const createForm = defineModel<{ items: AutoFormItems; data: Record<string, any> }>("createForm", { required: true });
const createDialog = defineModel("createDialog", { type: Boolean, default: false });

const editForm = defineModel<{ items: AutoFormItems; data: Record<string, any> }>("editForm", { required: true });
const editDialog = defineModel("editDialog", { type: Boolean, default: false });

const props = defineProps({
  icon: {
    type: String,
    required: true,
  },
  title: {
    type: String,
    required: true,
  },
  createTitle: {
    type: String,
  },
  editTitle: {
    type: String,
  },
  tableConfig: {
    type: Object as PropType<TableConfig>,
    default: () => ({
      hideColumns: false,
      canExport: true,
    }),
  },
  data: {
    type: Array as PropType<Array<any>>,
    required: true,
  },
  bulkActions: {
    type: Array as PropType<BulkAction[]>,
    required: true,
  },
  initialSort: {
    type: String,
    default: "name",
  },
  onDeleteDialogOpen: {
    type: Function as PropType<(items: any[]) => Promise<void>>,
    default: null,
  },
  onEditDialogOpen: {
    type: Function as PropType<(item: any) => Promise<void>>,
    default: null,
  },
});

// ============================================================
// Bulk Action Handler
function handleBulkAction(event: string, items: any[]) {
  if (event === "delete-selected") {
    bulkDeleteEventHandler(items);
    return;
  }
  emit("bulk-action", event, items);
}

// ============================================================
// Create & Edit
const createFormValid = ref(false);
const editFormValid = ref(false);
const itemSlotNames = computed(() => Object.keys(slots).filter(slotName => slotName.startsWith("item.")));
const editEventHandler = (item: any) => {
  editForm.value.data = { ...item };
  if (props.onEditDialogOpen) {
    // not awaited, so the dialog opens right away; the page reports its own load failures in the dialog
    void props.onEditDialogOpen(editForm.value.data).catch((error) => {
      console.error(error);
    });
  }
  editDialog.value = true;
};

// ============================================================
// Delete Logic
const deleteTarget = ref<any>(null);
const deleteDialog = ref(false);

async function deleteEventHandler(item: any) {
  deleteTarget.value = item;
  if (props.onDeleteDialogOpen) {
    await props.onDeleteDialogOpen([item]);
  }
  deleteDialog.value = true;
}

// ============================================================
// Bulk Delete Logic
const bulkDeleteTarget = ref<Array<any>>([]);
const bulkDeleteDialog = ref(false);

async function bulkDeleteEventHandler(items: Array<any>) {
  bulkDeleteTarget.value = items;
  if (props.onDeleteDialogOpen) {
    await props.onDeleteDialogOpen(items);
  }
  bulkDeleteDialog.value = true;
}
</script>

<style scoped>
.sp-data-section {
  margin-top: 8px;
}

/* Phones: the rows are cards already, so the section drops its own frame */
@media (max-width: 599.98px) {
  .sp-data-section {
    background: transparent;
    border: 0;
    box-shadow: none;
  }

  .sp-data-section :deep(.sp-set__head) {
    padding: 4px 2px 0;
  }

  .sp-data-section :deep(.sp-set__body) {
    padding: 14px 0 0;
  }
}

.sp-delete-target {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 8px 14px;
  border-radius: var(--sp-radius-sm);
  background: var(--sp-error-soft);
  color: color-mix(in srgb, var(--sp-error) var(--sp-ink-mix), var(--sp-ink));
  font-weight: 800;
}

.sp-delete-list {
  max-height: 320px;
  overflow-y: auto;
  margin: 0;
  padding: 8px 12px 8px 32px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  line-height: 1.9;
}
</style>
