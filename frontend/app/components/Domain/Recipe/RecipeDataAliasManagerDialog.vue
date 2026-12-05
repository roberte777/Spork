<template>
  <div>
    <BaseDialog
      v-model="dialog"
      :title="$t('data-pages.manage-aliases')"
      :icon="$globals.icons.edit"
      :submit-icon="$globals.icons.check"
      :submit-text="$t('general.confirm')"
      can-submit
      @submit="saveAliases"
      @cancel="$emit('cancel')"
    >
      <v-card-text class="rp-aliases">
        <div
          v-for="alias, i in aliases"
          :key="i"
          class="rp-aliases__row"
        >
          <v-text-field
            v-model="alias.name"
            :label="$t('general.name')"
            :rules="[validators.required]"
            hide-details="auto"
          />
          <BaseButtonGroup
            :buttons="[
              {
                icon: $globals.icons.delete,
                text: $t('general.delete'),
                event: 'delete',
              },
            ]"
            @delete="deleteAlias(i)"
          />
        </div>
        <BaseButton
          class="rp-aliases__add"
          variant="tonal"
          color="secondary"
          @click="createAlias"
        >
          {{ $t('data-pages.create-alias') }}
          <template #icon>
            {{ $globals.icons.create }}
          </template>
        </BaseButton>
      </v-card-text>
    </BaseDialog>
  </div>
</template>

<script setup lang="ts">
import { whenever } from "@vueuse/core";
import { validators } from "~/composables/use-validators";
import type { IngredientFoodOut, IngredientUnitOut } from "~/lib/api/types/recipe";

export interface GenericAlias {
  name: string;
}

interface Props {
  data: IngredientFoodOut | IngredientUnitOut;
}

const props = defineProps<Props>();

const emit = defineEmits<{
  submit: [aliases: GenericAlias[]];
  cancel: [];
}>();

// V-Model Support
const dialog = defineModel<boolean>({ default: false });

function createAlias() {
  aliases.value.push({
    name: "",
  });
}

function deleteAlias(index: number) {
  aliases.value.splice(index, 1);
}

const aliases = ref<GenericAlias[]>([]);
function initAliases() {
  aliases.value = (props.data.aliases || []).map(alias => ({ ...alias }));
  if (!aliases.value.length) {
    createAlias();
  }
}

initAliases();
whenever(
  () => dialog.value,
  () => {
    initAliases();
  },
);

function saveAliases() {
  const seenAliasNames: string[] = [];
  const keepAliases: GenericAlias[] = [];
  aliases.value.forEach((alias) => {
    const abbreviation = "abbreviation" in props.data ? props.data.abbreviation : undefined;
    const pluralAbbreviation = "pluralAbbreviation" in props.data ? props.data.pluralAbbreviation : undefined;
    if (
      !alias.name
      || alias.name === props.data.name
      || alias.name === props.data.pluralName
      || alias.name === abbreviation
      || alias.name === pluralAbbreviation
      || seenAliasNames.includes(alias.name)
    ) {
      return;
    }

    keepAliases.push(alias);
    seenAliasNames.push(alias.name);
  });

  aliases.value = keepAliases;
  emit("submit", keepAliases);
}
</script>

<style scoped>
.rp-aliases__row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 12px;
}

.rp-aliases__row .v-text-field {
  flex: 1;
  min-width: 0;
}

.rp-aliases__row .sp-btn-group {
  margin-top: 4px;
}
</style>
