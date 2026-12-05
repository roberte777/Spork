<template>
  <v-app
    class="sp-shell"
    :class="isDesktop ? 'sp-shell--desktop' : 'sp-shell--mobile'"
  >
    <TheSnackbar />
    <AnnouncementDialog v-model="announcementsOpen" />

    <AppSidebar
      v-if="isDesktop"
      v-model="sidebar"
      :top-links="topLinks"
      :secondary-links="secondaryLinks"
      :secondary-header="secondaryHeader"
      :create-links="createLinks"
      @announcements="announcementsOpen = true"
    />

    <AppHeader
      :show-brand="!isDesktop || !sidebar"
      :show-sidebar-toggle="isDesktop"
      @toggle-sidebar="toggleSidebar"
    />

    <v-main class="sp-main">
      <NuxtPage />
    </v-main>

    <template v-if="!isDesktop">
      <!-- Hidden while a page takes the whole screen (cook mode, the recipe editor) -->
      <TheBottomNav
        v-if="!immersive"
        @create="createOpen = true"
        @more="moreOpen = true"
      />
      <AppCreateSheet
        v-model="createOpen"
        :links="createLinks"
      />
      <AppMoreSheet
        v-model="moreOpen"
        :top-links="topLinks"
        :secondary-links="secondaryLinks"
        :secondary-header="secondaryHeader"
        @announcements="announcementsOpen = true"
      />
    </template>
  </v-app>
</template>

<script setup lang="ts">
import AnnouncementDialog from "~/components/Domain/Announcement/AnnouncementDialog.vue";
import AppHeader from "~/components/Layout/LayoutParts/AppHeader.vue";
import AppSidebar from "~/components/Layout/LayoutParts/AppSidebar.vue";
import TheBottomNav from "~/components/Layout/LayoutParts/TheBottomNav.vue";
import AppCreateSheet from "~/components/Layout/LayoutParts/AppCreateSheet.vue";
import AppMoreSheet from "~/components/Layout/LayoutParts/AppMoreSheet.vue";
import TheSnackbar from "~/components/Layout/LayoutParts/TheSnackbar.vue";
import { useCreateLinks, useIsDesktopShell } from "~/composables/use-app-navigation";
import { useImmersiveMode } from "~/composables/use-immersive-mode";
import type { SideBarLink } from "~/types/application-types";

/**
 * The signed-in app frame: sidebar and top bar on desktop, top bar and bottom tabs on mobile.
 * Layouts pass in their own navigation links.
 */
withDefaults(defineProps<{
  topLinks: SideBarLink[];
  secondaryLinks?: SideBarLink[];
  /** Handwritten label above the secondary links */
  secondaryHeader?: string;
}>(), {
  secondaryLinks: () => [],
  secondaryHeader: "",
});

const isDesktop = useIsDesktopShell();
const { sidebar, toggleSidebar } = useSidebarState();
const createLinks = useCreateLinks();
const { immersive } = useImmersiveMode();

const createOpen = ref(false);
const moreOpen = ref(false);
const announcementsOpen = ref(false);

// Sheets close when the route changes (a link inside them was followed)
const route = useRoute();
watch(() => route.fullPath, () => {
  createOpen.value = false;
  moreOpen.value = false;
});
</script>
