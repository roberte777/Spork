<template>
  <v-item-group class="sp-btn-group">
    <template v-for="btn in buttons">
      <BaseMenu
        v-if="btn.children"
        :key="'menu-' + btn.event"
        :large="large"
        :activator="btn"
        :children="btn.children"
        @menu="(childEvent) => $emit(childEvent)"
      />
      <v-tooltip
        v-else
        :key="'btn-' + btn.event"
        open-delay="200"
        transition="slide-y-reverse-transition"
        density="compact"
        location="bottom"
        content-class="text-caption"
      >
        <template #activator="{ props: tooltipProps }">
          <v-btn
            icon
            :color="btn.color"
            :disabled="btn.disabled"
            :loading="btn.loading"
            :style="stretch ? `width: ${maxButtonWidth};` : ''"
            :aria-label="btn.text"
            variant="text"
            class="sp-group-btn"
            v-bind="tooltipProps"
            @click="$emit(btn.event)"
          >
            <v-icon> {{ btn.icon }} </v-icon>
          </v-btn>
        </template>
        <span>{{ btn.text }}</span>
      </v-tooltip>
    </template>
  </v-item-group>
</template>

<script setup lang="ts">
import type { ButtonOption } from "./BaseMenu.vue";
import BaseMenu from "./BaseMenu.vue";

const props = defineProps({
  buttons: {
    type: Array as () => ButtonOption[],
    required: true,
  },
  large: {
    type: Boolean,
    default: true,
  },
  stretch: {
    type: Boolean,
    default: false,
  },
});

const maxButtonWidth = computed(() => `${100 / props.buttons.length}%`);
</script>

<style scoped>
.sp-btn-group {
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.sp-group-btn :deep(.v-icon) {
  opacity: 0.8;
}

.sp-group-btn:hover :deep(.v-icon) {
  opacity: 1;
}
</style>
