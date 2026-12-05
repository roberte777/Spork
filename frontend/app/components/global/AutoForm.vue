<template>
  <v-form v-model="isValid" validate-on="input">
    <v-card
      :color="color"
      :dark="dark"
      flat
      :width="width"
      class="sp-autoform my-2"
    >
      <v-row no-gutters>
        <template v-for="(inputField, index) in items" :key="index">
          <v-col
            v-if="inputField.section"
            :cols="12"
            class="px-2"
          >
            <div
              class="sp-autoform__section"
              :class="{ 'sp-autoform__section--first': index === 0 }"
            >
              <h3 class="sp-autoform__section-title">
                {{ inputField.section }}
              </h3>
              <p
                v-if="inputField.sectionDetails"
                class="sp-autoform__section-text"
              >
                {{ inputField.sectionDetails }}
              </p>
            </div>
          </v-col>
          <v-col
            :cols="12"
            :sm="inputField.cols || 12"
            class="px-2"
          >
            <!-- Switch row: the label, a line of explanation, and the switch -->
            <SettingsSwitchRow
              v-if="inputField.type === fieldTypes.BOOLEAN"
              v-model="model[inputField.varName]"
              class="sp-autoform__switch"
              :name="inputField.varName"
              :label="inputField.label"
              :description="inputField.hint || inputField.tooltip || ''"
              :readonly="fieldState[inputField.varName]?.readonly"
              :disabled="fieldState[inputField.varName]?.disabled"
            />

            <!-- Text Field -->
            <v-text-field
              v-else-if="inputField.type === fieldTypes.TEXT || inputField.type === fieldTypes.PASSWORD"
              v-model="model[inputField.varName]"
              :readonly="fieldState[inputField.varName]?.readonly"
              :disabled="fieldState[inputField.varName]?.disabled"
              :type="inputField.type === fieldTypes.PASSWORD ? 'password' : 'text'"
              variant="filled"
              density="comfortable"
              :label="inputField.label"
              :name="inputField.varName"
              :hint="inputField.hint || ''"
              :rules="!(inputField.disableUpdate && updateMode) ? inputField.rules || [] : []"
              validate-on="input"
            />

            <!-- Text Area -->
            <v-textarea
              v-else-if="inputField.type === fieldTypes.TEXT_AREA"
              v-model="model[inputField.varName]"
              :readonly="fieldState[inputField.varName]?.readonly"
              :disabled="fieldState[inputField.varName]?.disabled"
              variant="filled"
              rows="3"
              auto-grow
              density="comfortable"
              :label="inputField.label"
              :name="inputField.varName"
              :hint="inputField.hint || ''"
              :rules="!(inputField.disableUpdate && updateMode) ? inputField.rules || [] : []"
              validate-on="input"
            />

            <!-- Number Input -->
            <v-number-input
              v-else-if="inputField.type === fieldTypes.NUMBER"
              v-model="model[inputField.varName]"
              variant="filled"
              :control-variant="inputField.numberInputConfig?.controlVariant"
              density="comfortable"
              :label="inputField.label"
              :name="inputField.varName"
              :min="inputField.numberInputConfig?.min"
              :max="inputField.numberInputConfig?.max"
              :precision="inputField.numberInputConfig?.precision"
              :hint="inputField.hint"
              :hide-details="!inputField.hint"
              :persistent-hint="!!inputField.hint"
              :rules="!(inputField.disableUpdate && updateMode) ? inputField.rules || [] : []"
              validate-on="input"
            />

            <!-- Option Select -->
            <v-select
              v-else-if="inputField.type === fieldTypes.SELECT"
              v-model="model[inputField.varName]"
              :readonly="fieldState[inputField.varName]?.readonly"
              :disabled="fieldState[inputField.varName]?.disabled"
              variant="filled"
              :label="inputField.label"
              :name="inputField.varName"
              :items="inputField.options"
              item-title="text"
              :item-value="inputField.selectReturnValue || 'text'"
              :return-object="false"
              :hint="inputField.hint"
              density="comfortable"
              persistent-hint
              :rules="!(inputField.disableUpdate && updateMode) ? inputField.rules || [] : []"
              validate-on="input"
            />

            <!-- Color Picker -->
            <div
              v-else-if="inputField.type === fieldTypes.COLOR"
              class="d-flex mb-4"
              style="width: 100%"
            >
              <InputColor v-model="model[inputField.varName]" />
            </div>
          </v-col>
        </template>
      </v-row>
    </v-card>
  </v-form>
</template>

<script lang="ts" setup>
import { fieldTypes } from "@/composables/forms";
import type { AutoFormItems } from "~/types/auto-forms";
import SettingsSwitchRow from "~/components/Domain/Settings/SettingsSwitchRow.vue";

// Use defineModel for v-model
const model = defineModel<Record<string, any> | any[]>({
  type: [Object, Array],
  required: true,
});
const isValid = defineModel("isValid", { type: Boolean, default: false });

const props = defineProps({
  updateMode: {
    default: false,
    type: Boolean,
  },
  items: {
    default: null,
    type: Array as () => AutoFormItems,
  },
  width: {
    type: [Number, String],
    default: "max",
  },
  color: {
    default: null,
    type: String,
  },
  dark: {
    default: false,
    type: Boolean,
  },
  disabledFields: {
    default: null,
    type: Array as () => string[],
  },
  readonlyFields: {
    default: null,
    type: Array as () => string[],
  },
});

// Combined state map for readonly and disabled fields
const fieldState = computed<Record<string, { readonly: boolean; disabled: boolean }>>(() => {
  const map: Record<string, { readonly: boolean; disabled: boolean }> = {};
  (props.items || []).forEach((field: any) => {
    const base = (field.disableUpdate && props.updateMode) || (!props.updateMode && field.disableCreate);
    map[field.varName] = {
      readonly: base || !!props.readonlyFields?.includes(field.varName),
      disabled: base || !!props.disabledFields?.includes(field.varName),
    };
  });
  return map;
});
</script>

<style scoped>
.sp-autoform {
  background: transparent;
  /* The columns carry 8px of padding; pull the form out so fields line up with their surroundings */
  margin-inline: -8px;
}

.sp-autoform__section {
  margin: 18px 0 8px;
  padding-top: 16px;
  border-top: 2px dashed var(--sp-line);
}

.sp-autoform__section--first {
  margin-top: 0;
  padding-top: 0;
  border-top: 0;
}

.sp-autoform__section-title {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.125rem;
  line-height: 1.3;
  margin: 0;
}

.sp-autoform__section-text {
  margin-top: 4px;
  font-size: 0.9375rem;
  color: var(--sp-ink-muted);
}

/* Switch rows sit in a grid here, so they don't draw the hairline between rows */
.sp-autoform__switch {
  padding: 10px 0;
}

.sp-autoform :deep(.v-input) {
  margin-bottom: 4px;
}
</style>
