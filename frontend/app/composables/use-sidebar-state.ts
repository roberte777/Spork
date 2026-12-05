import { StorageSerializers, useLocalStorage } from "@vueuse/core";
import { ref } from "vue";
import { DESKTOP_MIN_WIDTH } from "~/lib/theme/breakpoints";
import { useRouteQuery } from "~/composables/use-router";

/**
 * Whether the sidebar is open, or null to use the screen-size default.
 * The preference is shared between the household and admin layouts in this browser.
 */
export function useSidebarState() {
  const display = useDisplay();
  const isDesktop = computed(() => display.width.value >= DESKTOP_MIN_WIDTH);
  const drawerState = ref(false);
  const preference = useLocalStorage<boolean | null>("sidebar-open", null, {
    serializer: StorageSerializers.boolean,
  });
  const sidebarQuery = useRouteQuery<string>("sidebar", "");

  const sidebar = computed<boolean>({
    get: () => {
      if (sidebarQuery.value === "true") {
        return true;
      }
      if (sidebarQuery.value === "false") {
        return false;
      }
      if (!isDesktop.value) {
        return drawerState.value;
      }
      return preference.value ?? true;
    },
    set: (value: boolean) => {
      // Vuetify can update the model during route and breakpoint changes.
      drawerState.value = value;
    },
  });

  function toggleSidebar() {
    const value = !sidebar.value;
    sidebar.value = value;
    if (isDesktop.value) {
      preference.value = value;
    }
    if (sidebarQuery.value === "true" || sidebarQuery.value === "false") {
      sidebarQuery.value = String(value);
    }
  }

  return { sidebar, toggleSidebar };
}
