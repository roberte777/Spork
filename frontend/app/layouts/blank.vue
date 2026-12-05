<template>
  <v-app>
    <TheSnackbar />

    <v-banner
      v-if="$appInfo.demoStatus"
      sticky
    >
      <div class="text-center">
        <b> {{ $t("demo.info_message_with_version", { version: $appInfo.version }) }} </b>
      </div>
    </v-banner>

    <v-main>
      <NuxtPage />
    </v-main>
  </v-app>
</template>

<script setup lang="ts">
import TheSnackbar from "~/components/Layout/LayoutParts/TheSnackbar.vue";
</script>
