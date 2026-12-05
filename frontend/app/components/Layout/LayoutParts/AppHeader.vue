<template>
  <v-app-bar
    flat
    :order="1"
    :height="isDesktop ? 64 : 56"
    class="sp-topbar d-print-none"
    :class="{ 'sp-topbar--scrolled': scrolled }"
  >
    <div class="sp-topbar__row">
      <v-btn
        v-if="showSidebarToggle"
        :icon="$globals.icons.menu"
        variant="text"
        :aria-label="$t('sidebar.toggle-sidebar')"
        class="sp-topbar__toggle"
        @click="emit('toggle-sidebar')"
      />

      <NuxtLink
        v-if="showBrand"
        :to="routerLink"
        class="sp-topbar__brand"
      >
        <AppLogo
          :size="isDesktop ? 36 : 32"
          wiggle
        />
        <span class="sp-topbar__brand-name">{{ $appInfo.brandingName }}</span>
      </NuxtLink>

      <RecipeDialogSearch ref="domSearchDialog" />

      <button
        v-if="menu && isDesktop && !pageHasSearch"
        type="button"
        class="sp-search-pill"
        @click="activateSearch"
      >
        <v-icon
          :icon="$globals.icons.search"
          size="20"
          class="sp-search-pill__icon"
        />
        <span class="sp-search-pill__text">{{ $t("search.search-recipes") }}</span>
        <kbd aria-hidden="true">/</kbd>
      </button>

      <v-spacer />

      <div class="sp-topbar__actions">
        <v-btn
          v-if="menu && !isDesktop"
          :icon="$globals.icons.search"
          variant="text"
          :aria-label="$t('search.search-recipes')"
          @click="activateSearch"
        />

        <v-btn
          v-if="isDesktop || !menu"
          variant="text"
          icon
          :aria-label="isDark ? $t('settings.theme.light-mode') : $t('settings.theme.dark-mode')"
          class="sp-topbar__theme"
          @click="toggleTheme"
        >
          <v-icon
            :key="isDark ? 'sun' : 'moon'"
            :icon="isDark ? $globals.icons.weatherSunny : $globals.icons.weatherNight"
            class="sp-topbar__theme-icon"
          />
          <v-tooltip
            activator="parent"
            location="bottom"
          >
            {{ isDark ? $t("settings.theme.light-mode") : $t("settings.theme.dark-mode") }}
          </v-tooltip>
        </v-btn>

        <template v-if="menu">
          <v-menu
            v-if="loggedIn && sessionUser"
            location="bottom end"
            :offset="8"
          >
            <template #activator="{ props: menuProps }">
              <v-btn
                v-bind="menuProps"
                icon
                variant="text"
                class="sp-topbar__avatar-btn"
                :aria-label="$t('sidebar.account-menu')"
              >
                <UserAvatar
                  :user-id="sessionUser.id"
                  :tooltip="false"
                  size="36"
                  class="sp-topbar__avatar"
                />
              </v-btn>
            </template>
            <v-card
              class="sp-account-menu"
              min-width="260"
            >
              <div class="sp-account-menu__head">
                <UserAvatar
                  :user-id="sessionUser.id"
                  :tooltip="false"
                  size="44"
                />
                <div class="sp-account-menu__who">
                  <span class="sp-account-menu__name">{{ sessionUser.fullName }}</span>
                  <span class="sp-account-menu__email">{{ sessionUser.email }}</span>
                </div>
              </div>
              <v-list
                density="comfortable"
                color="primary"
              >
                <!-- The open desktop sidebar has its own favorites heart -->
                <v-list-item
                  v-if="(!isDesktop || !sidebar) && isOwnGroup && favoritesLink"
                  :to="favoritesLink"
                  :active="favoritesActive"
                  :prepend-icon="favoritesActive ? $globals.icons.heart : $globals.icons.heartOutline"
                  :title="$t('user.favorite-recipes')"
                />
                <v-list-item
                  v-for="link in accountLinks"
                  :key="link.title"
                  :to="link.to"
                  :prepend-icon="link.icon"
                  :title="link.title"
                />
                <v-divider class="my-1" />
                <v-list-item
                  :prepend-icon="$globals.icons.logout"
                  :title="$t('user.logout')"
                  @click="logout"
                />
              </v-list>
            </v-card>
          </v-menu>
          <v-btn
            v-else-if="!loggedIn && isDesktop"
            to="/login"
            color="primary"
            variant="flat"
            :prepend-icon="$globals.icons.user"
          >
            {{ $t("user.login") }}
          </v-btn>
        </template>
      </div>
    </div>
  </v-app-bar>
</template>

<script setup lang="ts">
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useAccountLinks, useFavoritesLink, useIsDesktopShell, useShellGroupSlug, useThemeToggle } from "~/composables/use-app-navigation";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import type RecipeDialogSearch from "~/components/Domain/Recipe/RecipeDialogSearch.vue";

withDefaults(defineProps<{
  /** Search and the account menu; off for pages that only need the brand */
  menu?: boolean;
  /** Logo and name (the sidebar shows them when it's open on desktop) */
  showBrand?: boolean;
  showSidebarToggle?: boolean;
}>(), {
  menu: true,
  showBrand: true,
  showSidebarToggle: false,
});

const emit = defineEmits<{ "toggle-sidebar": [] }>();

const auth = useSporkAuth();
const sessionUser = computed(() => auth.user.value);
const { loggedIn, isOwnGroup } = useLoggedInState();
const groupSlug = useShellGroupSlug();
const isDesktop = useIsDesktopShell();
const { sidebar } = useSidebarState();
const accountLinks = useAccountLinks();
const { link: favoritesLink, active: favoritesActive } = useFavoritesLink();
const { isDark, toggle: toggleTheme } = useThemeToggle();

const routerLink = computed(() => (groupSlug.value ? `/g/${groupSlug.value}` : "/"));
const domSearchDialog = ref<InstanceType<typeof RecipeDialogSearch> | null>(null);

// The recipe explorer has its own big search field, so the bar's search pill steps aside there,
// and the search button and "/" go to that field instead of opening the search dialog
const route = useRoute();
const pageHasSearch = computed(() => route.name === "g-groupSlug");

function activateSearch() {
  const pageField = pageHasSearch.value
    ? document.querySelector<HTMLInputElement>("[data-page-search] input")
    : null;
  if (pageField) {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    pageField.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
    pageField.focus({ preventScroll: true });
    return;
  }
  domSearchDialog.value?.open();
}

function handleKeyEvent(e: KeyboardEvent) {
  const activeTag = document.activeElement?.tagName;
  if (e.key === "/" && activeTag !== "INPUT" && activeTag !== "TEXTAREA") {
    e.preventDefault();
    activateSearch();
  }
}

// The bar is clear at the top of the page and gets a hairline once content scrolls under it
const scrolled = ref(false);
function onScroll() {
  scrolled.value = window.scrollY > 4;
}

onMounted(() => {
  document.addEventListener("keydown", handleKeyEvent);
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
});

onBeforeUnmount(() => {
  document.removeEventListener("keydown", handleKeyEvent);
  window.removeEventListener("scroll", onScroll);
});

async function logout() {
  try {
    await auth.signOut("/login?direct=1");
  }
  catch (e) {
    console.error(e);
  }
}
</script>

<style scoped>
/* Clear at the top of the page; frosted with a hairline once content scrolls under it */
.sp-topbar.v-app-bar {
  background: transparent;
  border-bottom: 1px solid transparent;
  transition:
    background-color var(--sp-dur) var(--sp-ease-out),
    border-color var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out);
  color: var(--sp-ink);
}

.sp-topbar--scrolled.v-app-bar {
  background: var(--sp-glass);
  -webkit-backdrop-filter: saturate(1.4) blur(14px);
  backdrop-filter: saturate(1.4) blur(14px);
  border-bottom-color: var(--sp-line);
  box-shadow: 0 6px 18px -14px rgba(var(--sp-shadow-rgb), 0.5);
}

.sp-topbar :deep(.v-toolbar__content) {
  padding: 0;
}

.sp-topbar__row {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  height: 100%;
  padding: 0 12px 0 10px;
}

@media (min-width: 960px) {
  .sp-topbar__row {
    gap: 10px;
    padding: 0 20px 0 14px;
  }
}

.sp-topbar__brand {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 4px 8px 4px 4px;
  color: var(--sp-ink);
  text-decoration: none;
  border-radius: var(--sp-radius-pill);
  animation: sp-fade-in var(--sp-dur) var(--sp-ease-out) both;
}

.sp-topbar__brand-name {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 650;
  font-size: 1.45rem;
  letter-spacing: -0.02em;
  line-height: 1;
}

.sp-search-pill {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 0 1 460px;
  min-width: 200px;
  height: 44px;
  margin-inline-start: 6px;
  padding: 0 8px 0 16px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-xs);
  color: var(--sp-ink-muted);
  font: inherit;
  font-weight: 600;
  font-size: 0.9375rem;
  cursor: text;
  transition:
    border-color var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out);
}

.sp-search-pill:hover {
  border-color: var(--sp-line-strong);
  box-shadow: var(--sp-shadow-sm);
}

.sp-search-pill__text {
  flex: 1 1 auto;
  text-align: start;
}

.sp-search-pill kbd {
  min-width: 26px;
  text-align: center;
  color: var(--sp-ink-muted);
}

.sp-topbar__actions {
  display: flex;
  align-items: center;
  gap: 2px;
}

.sp-topbar__theme-icon {
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out);
}

.sp-topbar__avatar-btn.v-btn {
  width: 44px;
  height: 44px;
}

.sp-topbar__avatar {
  box-shadow:
    0 0 0 2px var(--sp-surface),
    0 0 0 3.5px var(--sp-primary-soft);
}

.sp-account-menu__head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 16px 12px;
  border-bottom: 1px dashed var(--sp-line-strong);
}

.sp-account-menu__who {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.sp-account-menu__name {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.1rem;
}

.sp-account-menu__email {
  font-size: 0.8125rem;
  color: var(--sp-ink-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sp-account-menu :deep(.v-list) {
  padding: 6px;
}
</style>
