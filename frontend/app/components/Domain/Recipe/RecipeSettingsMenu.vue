<template>
  <div>
    <v-menu
      location="bottom start"
      offset="8"
      :close-on-content-click="false"
    >
      <template #activator="{ props }">
        <v-btn
          color="secondary"
          variant="tonal"
          v-bind="props"
        >
          <v-icon start>
            {{ $globals.icons.cog }}
          </v-icon>
          {{ $t("general.settings") }}
        </v-btn>
      </template>
      <v-card
        max-width="min(420px, calc(100vw - 24px))"
      >
        <v-card-title class="pb-1">
          {{ $t("recipe.recipe-settings") }}
        </v-card-title>
        <v-card-text class="pt-2 pb-3">
          <RecipeSettingsSwitches
            v-model="value"
            :is-owner="isOwner"
          />
        </v-card-text>
      </v-card>
    </v-menu>
  </div>
</template>

<script setup lang="ts">
import RecipeSettingsSwitches from "./RecipeSettingsSwitches.vue";

const value = defineModel<object>({ required: true });

defineProps<{ isOwner?: boolean }>();
</script>

<style lang="scss" scoped></style>
