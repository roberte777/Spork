<template>
  <v-card
    class="sp-cropper ma-0"
    flat
  >
    <v-card-text>
      <!-- Controls -->
      <div class="sp-cropper__bar">
        <v-btn
          variant="text"
          color="error"
          :prepend-icon="$globals.icons.delete"
          :disabled="submitted"
          @click="$emit('delete')"
        >
          {{ $t('general.delete') }}
        </v-btn>
        <v-spacer />
        <v-menu
          :close-on-content-click="false"
          location="bottom center"
        >
          <template #activator="{ props: slotProps }">
            <v-btn
              variant="outlined"
              v-bind="slotProps"
              :prepend-icon="$globals.icons.edit"
              :disabled="submitted"
            >
              {{ $t('general.edit') }}
            </v-btn>
          </template>
          <v-list
            class="mt-1"
            density="comfortable"
          >
            <template
              v-for="(row, keyRow) in controls"
              :key="keyRow"
            >
              <v-list-item
                v-for="(control, keyControl) in row"
                :key="keyControl"
                :disabled="submitted"
                :prepend-icon="control.icon"
                :title="control.label"
                @click="control.callback()"
              />
            </template>
          </v-list>
        </v-menu>
        <v-btn
          v-if="changed"
          color="primary"
          variant="flat"
          :prepend-icon="$globals.icons.save"
          :disabled="submitted"
          @click="save"
        >
          {{ $t('general.save') }}
        </v-btn>
      </div>

      <!-- Image -->
      <Cropper
        ref="cropper"
        class="cropper"
        :src="img"
        :default-size="defaultSize"
        :style="`width: ${cropperWidth}; aspect-ratio: ${aspectRatio};`"
        @change="changed = changed + 1"
        @ready="onReady"
      />
    </v-card-text>
  </v-card>
</template>

<script setup lang="ts">
import { Cropper } from "vue-advanced-cropper";
import "vue-advanced-cropper/dist/style.css";

defineProps({
  img: {
    type: String,
    required: true,
  },
  cropperWidth: {
    type: String,
    default: undefined,
  },
  submitted: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits<{
  (e: "save", item: Blob): void;
  (e: "delete"): void;
}>();

const cropper = ref<any>(null);
const changed = ref(0);
// Left to the cropper's own sizing until the image is rotated; see rotate().
const aspectRatio = ref<string | number>("auto");
const { $globals } = useNuxtApp();

function onReady() {
  aspectRatio.value = "auto";
  changed.value = -1;
}

type Control = {
  color: string;
  icon: string;
  callback: CallableFunction;
  label: string;
};

function flip(hortizontal: boolean, vertical?: boolean) {
  if (!cropper.value) return;
  cropper.value.flip(hortizontal, vertical);
  changed.value = changed.value + 1;
}

async function rotate(angle: number) {
  if (!cropper.value) return;
  cropper.value.rotate(angle);
  changed.value = changed.value + 1;

  // A quarter turn swaps the image's width and height. Pin the box to the new
  // orientation, otherwise the cropper keeps the visible area it computed for
  // the old one and part of the rotated image ends up outside of it.
  const { image } = cropper.value.getResult();
  const quarterTurned = Math.abs(image.transforms.rotate % 180) === 90;
  aspectRatio.value = quarterTurned ? image.height / image.width : image.width / image.height;

  // the cropper measures its own box, so let the new size land first
  await nextTick();
  cropper.value.refresh();
}

const i18n = useI18n();

const controls = ref<Control[][]>([
  [
    {
      color: "secondary",
      icon: $globals.icons.flipHorizontal,
      label: i18n.t("general.flip-horizontally"),
      callback: () => flip(true, false),
    },
    {
      color: "secondary",
      icon: $globals.icons.flipVertical,
      label: i18n.t("general.flip-vertically"),
      callback: () => flip(false, true),
    },
  ],
  [
    {
      color: "secondary",
      icon: $globals.icons.rotateLeft,
      label: i18n.t("general.rotate-left"),
      callback: () => rotate(-90),
    },
    {
      color: "secondary",
      icon: $globals.icons.rotateRight,
      label: i18n.t("general.rotate-right"),
      callback: () => rotate(90),
    },
  ],
]);

function save() {
  if (!cropper.value) return;
  const { canvas } = cropper.value.getResult();
  if (!canvas) return;
  canvas.toBlob((blob) => {
    if (blob) {
      emit("save", blob);
    }
  });
}

function defaultSize({ imageSize, visibleArea }: any) {
  return {
    width: (visibleArea || imageSize).width,
    height: (visibleArea || imageSize).height,
  };
}
</script>

<style scoped>
.sp-cropper__bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}
</style>
