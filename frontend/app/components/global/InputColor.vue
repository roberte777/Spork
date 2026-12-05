<template>
  <v-text-field
    v-model="modelValue"
    class="sp-color"
    :label="$t('general.color')"
  >
    <template #prepend-inner>
      <span
        class="sp-color__swatch"
        :style="{ background: modelValue || 'var(--sp-foam)' }"
        aria-hidden="true"
      />
    </template>
    <template #append-inner>
      <v-btn
        variant="text"
        size="small"
        :icon="$globals.icons.refreshCircle"
        :aria-label="$t('general.random-color')"
        @click="setRandomHex"
      />
      <v-menu
        v-model="menu"
        location="bottom end"
        :close-on-content-click="false"
      >
        <template #activator="{ props }">
          <v-btn
            v-bind="props"
            variant="text"
            size="small"
            :icon="$globals.icons.formatColorFill"
            :aria-label="$t('general.pick-a-color')"
          />
        </template>
        <v-card>
          <v-card-text class="pa-0">
            <v-color-picker
              v-model="modelValue"
              flat
              hide-inputs
              show-swatches
              swatches-max-height="200"
            />
          </v-card-text>
        </v-card>
      </v-menu>
    </template>
  </v-text-field>
</template>

<script setup lang="ts">
const modelValue = defineModel({
  type: String,
  required: true,
});

const menu = ref(false);

function getRandomHex() {
  return "#000000".replace(/0/g, function () {
    return (~~(Math.random() * 16)).toString(16);
  });
}

function setRandomHex() {
  modelValue.value = getRandomHex();
}
</script>

<style scoped>
.sp-color__swatch {
  flex: none;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  box-shadow:
    0 0 0 2px var(--sp-surface),
    0 0 0 3px var(--sp-line-strong);
}
</style>
