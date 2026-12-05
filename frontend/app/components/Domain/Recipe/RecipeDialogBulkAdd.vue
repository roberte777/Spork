<template>
  <div>
    <v-btn
      color="secondary"
      variant="tonal"
      :prepend-icon="$globals.icons.createAlt"
      @click="dialog = true"
    >
      {{ $t("new-recipe.bulk-add") }}
    </v-btn>
    <BaseDialog
      v-model="dialog"
      width="800"
      :title="$t('new-recipe.bulk-add')"
      :icon="$globals.icons.createAlt"
      :submit-text="$t('general.add')"
      :submit-disabled="!canSave"
      :disable-submit-on-enter="true"
      can-submit
      @submit="save"
    >
      <v-card-text class="rp-bulk">
        <v-textarea
          v-model="inputText"
          rows="10"
          hide-details
          autofocus
          :label="$t('new-recipe.bulk-add')"
          :placeholder="$t('new-recipe.paste-in-your-recipe-data-each-line-will-be-treated-as-an-item-in-a-list')"
        />

        <ul class="rp-bulk__tools">
          <li
            v-for="util in utilities"
            :key="util.id"
            class="rp-bulk__tool"
          >
            <span class="rp-bulk__desc">{{ util.description }}</span>
            <v-btn
              variant="tonal"
              color="secondary"
              size="small"
              :prepend-icon="$globals.icons.play"
              @click="util.action"
            >
              {{ $t("general.run") }}
            </v-btn>
          </li>
        </ul>
      </v-card-text>
    </BaseDialog>
  </div>
</template>

<script setup lang="ts">
interface Props {
  inputTextProp?: string;
}
const props = withDefaults(defineProps<Props>(), {
  inputTextProp: "",
});

const emit = defineEmits<{
  "bulk-data": [data: string[]];
}>();

const dialog = ref(false);
const inputText = ref(props.inputTextProp);

function splitText() {
  return inputText.value.split("\n").filter(line => line.trim().length > 0);
}

const canSave = computed(() => splitText().length > 0);

function removeFirstCharacter() {
  inputText.value = splitText()
    .map(line => line.substring(1))
    .join("\n");
}

const numberedLineRegex = /\d+[.):] /gm;

function splitByNumberedLine() {
  // Split inputText by numberedLineRegex
  const matches = inputText.value.match(numberedLineRegex);

  matches?.forEach((match, idx) => {
    const replaceText = idx === 0 ? "" : "\n";
    inputText.value = inputText.value.replace(match, replaceText);
  });
}

function trimAllLines() {
  const splitLines = splitText();

  splitLines.forEach((element: string, index: number) => {
    splitLines[index] = element.trim();
  });

  inputText.value = splitLines.join("\n");
}

function save() {
  if (!canSave.value) {
    return;
  }

  emit("bulk-data", splitText());
  dialog.value = false;
}

function open() {
  dialog.value = true;
}
function close() {
  dialog.value = false;
}

const i18n = useI18n();

const utilities = computed(() => [
  {
    id: "trim-whitespace",
    description: i18n.t("new-recipe.trim-whitespace-description"),
    action: trimAllLines,
  },
  {
    id: "trim-prefix",
    description: i18n.t("new-recipe.trim-prefix-description"),
    action: removeFirstCharacter,
  },
  {
    id: "split-by-numbered-line",
    description: i18n.t("new-recipe.split-by-numbered-line-description"),
    action: splitByNumberedLine,
  },
]);

// Expose functions to parent components
defineExpose({
  open,
  close,
});
</script>

<style scoped>
.rp-bulk__tools {
  margin: 16px 0 0;
  padding: 4px 14px;
  list-style: none;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}

.rp-bulk__tool {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px dashed var(--sp-line-strong);
}

.rp-bulk__tool:last-child {
  border-bottom: 0;
}

.rp-bulk__desc {
  flex: 1;
  min-width: 0;
  font-size: 0.9375rem;
  line-height: 1.45;
  white-space: pre-wrap;
}
</style>
