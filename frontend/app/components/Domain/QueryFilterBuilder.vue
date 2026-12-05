<template>
  <div class="sp-qfb">
    <VueDraggable
      v-model="fields"
      handle=".handle"
      :delay="250"
      :delay-on-touch-only="true"
      class="sp-qfb__rules"
      v-bind="{
        animation: 200,
        group: 'recipe-instructions',
        ghostClass: 'ghost',
      }"
      @start="drag = true"
      @end="onDragEnd"
    >
      <div
        v-for="(field, index) in fields"
        :key="field.id"
        class="sp-qfb__rule"
        :class="{ 'sp-qfb__rule--advanced': showAdvanced }"
      >
        <!-- How this rule joins the one before it, and the rule's own handle and remove button -->
        <div class="sp-qfb__rule-head">
          <v-btn
            icon
            variant="text"
            size="small"
            class="handle sp-qfb__handle"
            :aria-label="$t('search.drag-to-reorder-rule')"
          >
            <v-icon
              :icon="$globals.icons.arrowUpDown"
              size="20"
            />
          </v-btn>
          <v-btn-toggle
            v-if="index"
            :model-value="field.logicalOperator?.value"
            mandatory
            density="compact"
            class="sp-qfb__join"
            :aria-label="$t('search.join-rules')"
            @update:model-value="setLogicalOperatorValue(field, index, $event as unknown as LogicalOperator)"
          >
            <v-btn
              v-for="op in [logOps.AND, logOps.OR]"
              :key="op.value"
              :value="op.value"
              size="small"
            >
              {{ op.label }}
            </v-btn>
          </v-btn-toggle>
          <span
            v-else
            class="sp-qfb__where"
          >{{ $t('search.rule-where') }}</span>
          <v-btn
            icon
            variant="text"
            size="small"
            class="sp-qfb__remove"
            :disabled="fields.length === 1"
            :aria-label="$t('search.remove-rule', { number: index + 1 })"
            @click="removeField(index)"
          >
            <v-icon
              :icon="$globals.icons.delete"
              size="20"
            />
          </v-btn>
        </div>

        <!-- field / condition / value, with brackets when advanced is on -->
        <div class="sp-qfb__rule-body">
          <v-select
            v-if="showAdvanced"
            :model-value="field.leftParenthesis"
            :items="['', '(', '((', '(((']"
            :label="$t('search.open-bracket')"
            density="comfortable"
            hide-details
            class="sp-qfb__paren"
            @update:model-value="setLeftParenthesisValue(field, index, $event)"
          />
          <v-select
            :model-value="field.label"
            :items="fieldDefs"
            item-title="label"
            item-value="label"
            :label="$t('search.rule-field')"
            density="comfortable"
            hide-details
            class="sp-qfb__field"
            @update:model-value="setField(index, $event)"
          />
          <v-select
            v-if="field.type !== 'boolean'"
            :model-value="field.relationalOperatorValue?.value"
            :items="field.relationalOperatorChoices"
            item-title="label"
            item-value="value"
            :label="$t('search.rule-condition')"
            density="comfortable"
            hide-details
            class="sp-qfb__op"
            @update:model-value="updateRelationalOperator(field, $event as unknown as RelationalKeyword | RelationalOperator)"
          />
          <div
            v-if="!isNullOperator(field.relationalOperatorValue)"
            class="sp-qfb__value"
          >
            <QueryFilterFieldValueInput
              :field="field"
              variant="filled"
              :label="$t('search.rule-value')"
              density="comfortable"
              @update:value="setFieldValue(index, $event)"
              @update:values="setFieldValues(index, $event)"
              @update:organizers="setFieldOrganizers(index, $event)"
            />
          </div>
          <v-select
            v-if="showAdvanced"
            :model-value="field.rightParenthesis"
            :items="['', ')', '))', ')))']"
            :label="$t('search.close-bracket')"
            density="comfortable"
            hide-details
            class="sp-qfb__paren"
            @update:model-value="setRightParenthesisValue(field, index, $event)"
          />
        </div>
      </div>
    </VueDraggable>

    <div class="sp-qfb__footer">
      <v-switch
        v-model="showAdvanced"
        hide-details
        inset
        density="compact"
        color="primary"
        :label="$t('general.show-advanced')"
      />
      <v-btn
        variant="outlined"
        class="sp-qfb__add"
        :prepend-icon="$globals.icons.createAlt"
        @click="addField(fieldDefs[0]!)"
      >
        {{ $t('search.add-rule') }}
      </v-btn>
    </div>
  </div>
</template>

<script setup lang="ts">
import { VueDraggable } from "vue-draggable-plus";
import { useDebounceFn } from "@vueuse/core";
import QueryFilterFieldValueInput from "~/components/Domain/QueryFilterFieldValueInput.vue";
import type {
  LogicalOperator,
  QueryFilterJSON,
  RelationalKeyword,
  RelationalOperator,
} from "~/lib/api/types/non-generated";
import { useOrganizerStores } from "~/composables/store";
import { type Field, type FieldDefinition, type FieldValue, type OrganizerBase, getDefaultFieldValue, useQueryFilterBuilder } from "~/composables/use-query-filter-builder";

const props = defineProps({
  fieldDefs: {
    type: Array as () => FieldDefinition[],
    required: true,
  },
  initialQueryFilter: {
    type: Object as () => QueryFilterJSON | null,
    default: null,
  },
});

const emit = defineEmits<{
  (event: "input", value: string | undefined): void;
  (event: "inputJSON", value: QueryFilterJSON | undefined): void;
}>();

const {
  logOps,
  buildQueryFilterString,
  fieldsFromJSON,
  fieldsToJSON,
  getFieldFromFieldDef,
  isOrganizerType,
  isNullOperator,
  updateRelationalOperator,
} = useQueryFilterBuilder();

const state = reactive({
  showAdvanced: false,
  qfValid: false,
  drag: false,
});
const { showAdvanced, drag } = toRefs(state);

const storeMap = useOrganizerStores(props.fieldDefs.map(fieldDef => fieldDef.type).filter(isOrganizerType));

function onDragEnd() {
  state.drag = false;
}

// add id to fields to prevent reactivity issues
type FieldWithId = Field & { id: number };
const fields = ref<FieldWithId[]>([]);

const uid = ref(1); // init uid to pass to fields
function useUid() {
  return uid.value++;
}
function addField(field: FieldDefinition) {
  fields.value.push({
    ...getFieldFromFieldDef(field),
    id: useUid(),
  });
}

function setField(index: number, fieldLabel: string) {
  const fieldDef = props.fieldDefs.find(fieldDef => fieldDef.label === fieldLabel);
  if (!fieldDef) {
    return;
  }

  const resetValue = (fieldDef.type !== fields.value[index]!.type) || (fieldDef.fieldChoices !== fields.value[index]!.fieldChoices);
  const updatedField = { ...fields.value[index], ...fieldDef };

  // we have to set this explicitly since it might be undefined
  updatedField.fieldChoices = fieldDef.fieldChoices;

  fields.value[index] = {
    ...getFieldFromFieldDef(updatedField, resetValue),
    id: fields.value[index]!.id, // keep the id
  };

  const defaultValue = getDefaultFieldValue(fields.value[index].type);
  if (defaultValue !== undefined) {
    fields.value[index].value = defaultValue;
  }
}

function setLeftParenthesisValue(field: FieldWithId, index: number, value: string) {
  fields.value[index]!.leftParenthesis = value;
}

function setRightParenthesisValue(field: FieldWithId, index: number, value: string) {
  fields.value[index]!.rightParenthesis = value;
}

function setLogicalOperatorValue(field: FieldWithId, index: number, value: LogicalOperator | undefined) {
  if (!value) {
    value = logOps.value.AND.value;
  }

  fields.value[index]!.logicalOperator = value ? logOps.value[value] : undefined;
}

function setFieldValue(index: number, value: FieldValue) {
  fields.value[index]!.value = value;
}

function setFieldValues(index: number, values: FieldValue[]) {
  fields.value[index]!.values = values;
}

function setFieldOrganizers(index: number, organizers: OrganizerBase[]) {
  fields.value[index]!.organizers = organizers;
  // Sync the values array with the organizers array
  fields.value[index]!.values = organizers.map(org => org.id?.toString() || "").filter(id => id);
}

function removeField(index: number) {
  fields.value.splice(index, 1);
}

const fieldsUpdater = useDebounceFn(() => {
  const qf = buildQueryFilterString(fields.value, state.showAdvanced);
  if (qf) {
    console.debug(`Set query filter: ${qf}`);
  }
  state.qfValid = !!qf;

  emit("input", qf || undefined);
  emit("inputJSON", qf ? fieldsToJSON(fields.value) : undefined);
}, 500);

watch(fields, fieldsUpdater, { deep: true });

function initFieldsError(error = "") {
  if (error) {
    console.error(error);
  }

  fields.value = [];
  if (props.fieldDefs.length) {
    addField(props.fieldDefs[0]!);
  }
}

async function initializeFields() {
  if (!props.initialQueryFilter?.parts?.length) {
    return initFieldsError();
  }

  let initFields: Field[];
  try {
    initFields = await fieldsFromJSON(props.initialQueryFilter, props.fieldDefs, storeMap);
  }
  catch (error) {
    return initFieldsError((error as Error).message);
  }

  if (!initFields.length) {
    return initFieldsError();
  }

  state.showAdvanced = initFields.some(field => field.leftParenthesis || field.rightParenthesis);
  fields.value = initFields.map(field => ({ ...field, id: useUid() }));
}

onMounted(async () => {
  try {
    await initializeFields();
  }
  catch (error) {
    initFieldsError(`Error initializing fields: ${(error || "").toString()}`);
  }
});
</script>

<style scoped>
.sp-qfb {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.sp-qfb__rules {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

/* Each rule is a small card: its join and buttons on top, the field / condition / value below */
.sp-qfb__rule {
  padding: 6px 10px 12px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-xs);
}

.sp-qfb__rule.ghost {
  opacity: 0.5;
}

.sp-qfb__rule-head {
  display: flex;
  align-items: center;
  gap: 6px;
  min-height: 44px;
}

.sp-qfb__handle.v-btn {
  width: 40px;
  height: 40px;
  color: var(--sp-ink-muted);
  cursor: grab;
}

.sp-qfb__where {
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.sp-qfb__join {
  height: auto;
}

.sp-qfb__join .v-btn {
  height: 30px !important;
  padding-inline: 12px;
  font-size: 0.8125rem;
}

.sp-qfb__remove.v-btn {
  margin-left: auto;
  width: 44px;
  height: 44px;
  color: var(--sp-ink-muted);
}

.sp-qfb__rule-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 8px;
}

@media (min-width: 700px) {
  .sp-qfb__rule-body {
    grid-template-columns: minmax(0, 1fr) minmax(0, 0.8fr) minmax(0, 1.4fr);
    align-items: start;
  }

  .sp-qfb__rule--advanced .sp-qfb__rule-body {
    grid-template-columns: 86px minmax(0, 1fr) minmax(0, 0.8fr) minmax(0, 1.4fr) 86px;
  }
}

/* Phones: brackets sit side by side above and below the rest */
@media (max-width: 699.98px) {
  .sp-qfb__rule--advanced .sp-qfb__paren {
    max-width: 140px;
  }
}

.sp-qfb__value {
  min-width: 0;
}

.sp-qfb__value :deep(.v-input__details) {
  display: none;
}

.sp-qfb__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px 16px;
}

.sp-qfb__add.v-btn {
  height: 42px;
  color: var(--sp-ink);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line-strong);
}

.sp-qfb__add.v-btn :deep(.v-btn__prepend .v-icon) {
  color: var(--sp-primary);
}
</style>
