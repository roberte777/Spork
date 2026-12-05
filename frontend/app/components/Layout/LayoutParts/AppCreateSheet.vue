<template>
  <v-bottom-sheet
    v-model="modelValue"
    max-width="560"
  >
    <v-card class="sp-sheet">
      <div class="sp-sheet__head">
        <div>
          <span class="sp-eyebrow">{{ $t("sidebar.create-eyebrow") }}</span>
          <h2 class="sp-sheet__title">
            {{ $t("new-recipe.add-recipe") }}
          </h2>
        </div>
        <BaseDoodle
          name="whisk"
          :size="64"
          animation="bob"
          class="sp-sheet__doodle"
        />
      </div>

      <div class="sp-sheet__options">
        <NuxtLink
          v-for="(link, i) in links"
          :key="link.to"
          :to="link.to"
          class="sp-option sp-stagger-item"
          :style="{ '--i': i }"
        >
          <span
            class="sp-icon-tile sp-option__tile"
            :class="TILE_TINTS[i % TILE_TINTS.length]"
          >
            <v-icon
              :icon="link.icon"
              size="24"
            />
          </span>
          <span class="sp-option__text">
            <span class="sp-option__title">{{ link.title }}</span>
            <span class="sp-option__subtitle">{{ link.subtitle }}</span>
          </span>
          <v-icon
            :icon="$globals.icons.chevronRight"
            class="sp-option__chevron"
          />
        </NuxtLink>
      </div>

      <div class="sp-sheet__foot">
        <v-btn
          variant="text"
          block
          size="large"
          @click="modelValue = false"
        >
          {{ $t("general.cancel") }}
        </v-btn>
      </div>
    </v-card>
  </v-bottom-sheet>
</template>

<script setup lang="ts">
import type { CreateLink } from "~/composables/use-app-navigation";

defineProps<{ links: CreateLink[] }>();

const modelValue = defineModel<boolean>({ default: false });

const TILE_TINTS = ["", "sp-icon-tile--matcha", "sp-icon-tile--caramel"];
</script>

<style scoped>
.sp-sheet__head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  padding: 18px 22px 10px;
}

.sp-sheet__title {
  margin-top: 4px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.75rem;
  line-height: 1.1;
}

.sp-sheet__doodle {
  color: var(--sp-ink);
  margin-bottom: -6px;
}

.sp-sheet__options {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 8px 14px 4px;
}

.sp-option {
  display: flex;
  align-items: center;
  gap: 14px;
  min-height: 68px;
  padding: 10px 12px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  color: var(--sp-ink);
  text-decoration: none;
  transition:
    transform var(--sp-dur-fast) var(--sp-ease-pop),
    background-color var(--sp-dur) var(--sp-ease-out);
}

.sp-option:hover {
  background: var(--sp-foam);
}

.sp-option:active {
  transform: scale(var(--sp-press-scale));
}

.sp-option__tile {
  width: 46px;
  height: 46px;
}

.sp-option__text {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-width: 0;
}

.sp-option__title {
  font-weight: 800;
  font-size: 1rem;
}

.sp-option__subtitle {
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.sp-option__chevron {
  color: var(--sp-ink-faint);
}

.sp-sheet__foot {
  padding: 6px 14px 12px;
}
</style>
