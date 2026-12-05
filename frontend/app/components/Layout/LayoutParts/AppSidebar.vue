<template>
  <v-navigation-drawer
    v-model="modelValue"
    class="sp-sidebar d-print-none"
    floating
    touchless
    :mobile="false"
    :width="272"
    :order="0"
  >
    <div class="sp-sidebar__panel">
      <NuxtLink
        :to="homeLink"
        class="sp-sidebar__brand"
      >
        <AppLogo
          :size="38"
          wiggle
        />
        <span class="sp-sidebar__brand-name">{{ $appInfo.brandingName }}</span>
      </NuxtLink>

      <div
        v-if="isOwnGroup && createLinks.length"
        class="sp-sidebar__create"
      >
        <v-menu
          location="end top"
          :offset="[12, 0]"
        >
          <template #activator="{ props: menuProps }">
            <v-btn
              v-bind="menuProps"
              class="sp-sidebar__create-btn"
              color="primary"
              variant="flat"
              size="large"
              block
              :prepend-icon="$globals.icons.createAlt"
            >
              {{ $t("general.create") }}
            </v-btn>
          </template>
          <v-list
            class="sp-create-menu"
            min-width="280"
          >
            <v-list-item
              v-for="(link, i) in createLinks"
              :key="link.to"
              :to="link.to"
              exact
              class="sp-create-menu__item"
            >
              <template #prepend>
                <span
                  class="sp-icon-tile sp-create-menu__icon"
                  :class="TILE_TINTS[i % TILE_TINTS.length]"
                >
                  <v-icon :icon="link.icon" size="22" />
                </span>
              </template>
              <v-list-item-title>{{ link.title }}</v-list-item-title>
              <v-list-item-subtitle>{{ link.subtitle }}</v-list-item-subtitle>
            </v-list-item>
          </v-list>
        </v-menu>
      </div>

      <div class="sp-sidebar__scroll">
        <!-- Primary links -->
        <v-list
          v-model:opened="openGroups"
          nav
          color="primary"
          class="sp-nav"
          :aria-label="$t('sidebar.main-navigation')"
        >
          <template
            v-for="nav in visibleTopLinks"
            :key="nav.key || nav.title"
          >
            <v-list-group
              v-if="nav.children"
              :value="nav.title"
            >
              <template #activator="{ props: groupProps }">
                <v-list-item
                  v-bind="groupProps"
                  :prepend-icon="nav.icon"
                  :title="nav.title"
                  class="sp-nav__item"
                />
              </template>
              <v-list-item
                v-for="child in nav.children"
                :key="child.key || child.title"
                :to="child.to"
                :prepend-icon="child.icon"
                :title="child.title"
                exact
                class="sp-nav__item sp-nav__item--child"
              />
            </v-list-group>
            <v-list-item
              v-else
              :to="nav.to"
              :prepend-icon="nav.icon"
              :title="nav.title"
              exact
              class="sp-nav__item"
            />
          </template>
        </v-list>

        <!-- Secondary links (cookbooks, developer tools) -->
        <template v-if="visibleSecondaryLinks.length">
          <div
            v-if="secondaryHeader"
            class="sp-sidebar__label"
          >
            <span class="sp-eyebrow">{{ secondaryHeader }}</span>
          </div>
          <v-divider
            v-else
            class="mx-4 my-2"
          />
          <v-list
            v-model:opened="openGroups"
            nav
            density="compact"
            color="primary"
            class="sp-nav sp-nav--secondary"
          >
            <template
              v-for="nav in visibleSecondaryLinks"
              :key="nav.key || nav.title"
            >
              <v-list-group
                v-if="nav.children"
                :value="nav.title"
              >
                <template #activator="{ props: groupProps }">
                  <v-list-item
                    v-bind="groupProps"
                    :prepend-icon="nav.icon"
                    :title="nav.title"
                    class="sp-nav__item"
                  />
                </template>
                <v-list-item
                  v-for="child in nav.children"
                  :key="child.key || child.title"
                  :to="child.to"
                  :prepend-icon="child.icon"
                  :title="child.title"
                  exact
                  class="sp-nav__item sp-nav__item--child"
                />
              </v-list-group>
              <v-list-item
                v-else
                :to="nav.to"
                :prepend-icon="nav.icon"
                :title="nav.title"
                exact
                class="sp-nav__item"
              />
            </template>
          </v-list>
        </template>
      </div>

      <!-- Bottom: announcements, settings, the signed-in user -->
      <div class="sp-sidebar__footer">
        <v-list
          nav
          density="compact"
          class="sp-nav"
        >
          <v-list-item
            v-if="loggedIn && announcementsEnabled"
            :title="$t('announcements.announcements')"
            class="sp-nav__item"
            @click="emit('announcements')"
          >
            <template #prepend>
              <v-badge
                :model-value="!!newAnnouncements.length"
                :content="newAnnouncements.length || undefined"
                color="primary"
                offset-x="-2"
                offset-y="-2"
              >
                <v-icon :icon="$globals.icons.bullhornVariant" />
              </v-badge>
            </template>
          </v-list-item>
          <v-menu
            location="end bottom"
            :offset="[12, 0]"
          >
            <template #activator="{ props: menuProps }">
              <v-list-item
                v-bind="menuProps"
                :prepend-icon="$globals.icons.cog"
                :title="$t('general.settings')"
                class="sp-nav__item"
              />
            </template>
            <v-list
              density="comfortable"
              color="primary"
              min-width="220"
            >
              <v-list-item
                :prepend-icon="isDark ? $globals.icons.weatherSunny : $globals.icons.weatherNight"
                :title="isDark ? $t('settings.theme.light-mode') : $t('settings.theme.dark-mode')"
                @click="toggleTheme"
              />
              <template v-if="accountLinks.length">
                <v-divider class="my-1" />
                <v-list-item
                  v-for="link in accountLinks"
                  :key="link.title"
                  :prepend-icon="link.icon"
                  :title="link.title"
                  :to="link.to"
                />
              </template>
            </v-list>
          </v-menu>
        </v-list>

        <div
          v-if="loggedIn && sessionUser"
          class="sp-sidebar__user"
        >
          <NuxtLink
            to="/user/profile"
            class="sp-sidebar__user-link"
          >
            <UserAvatar
              :user-id="sessionUser.id"
              :tooltip="false"
              size="40"
              class="sp-sidebar__avatar"
            />
            <span class="sp-sidebar__user-text">
              <span class="sp-sidebar__user-name">{{ sessionUser.fullName }}</span>
              <span class="sp-sidebar__user-sub">{{ $t("user.view-profile") }}</span>
            </span>
          </NuxtLink>
          <v-btn
            v-if="isOwnGroup && userFavoritesLink"
            :to="userFavoritesLink"
            :active="userFavoritesActive"
            :icon="userFavoritesActive ? $globals.icons.heart : $globals.icons.heartOutline"
            :aria-label="$t('user.favorite-recipes')"
            variant="text"
            color="primary"
            size="small"
          />
        </div>
        <v-btn
          v-else-if="!loggedIn"
          to="/login"
          color="primary"
          variant="flat"
          block
          class="mt-2"
          :prepend-icon="$globals.icons.user"
        >
          {{ $t("user.login") }}
        </v-btn>
      </div>
    </div>
  </v-navigation-drawer>
</template>

<script setup lang="ts">
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { getFavoritesRoute } from "~/composables/use-recipe-explorer-search";
import type { SideBarLink } from "~/types/application-types";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import { useAnnouncements } from "~/composables/use-announcements";
import { useAccountLinks, useShellGroupSlug, useThemeToggle } from "~/composables/use-app-navigation";
import type { CreateLink } from "~/composables/use-app-navigation";

const props = withDefaults(defineProps<{
  topLinks: SideBarLink[];
  secondaryLinks?: SideBarLink[];
  secondaryHeader?: string;
  createLinks?: CreateLink[];
}>(), {
  secondaryLinks: () => [],
  secondaryHeader: "",
  createLinks: () => [],
});

const emit = defineEmits<{ announcements: [] }>();

const TILE_TINTS = ["", "sp-icon-tile--matcha", "sp-icon-tile--caramel"];

const modelValue = defineModel<boolean>({ default: false });

const auth = useSporkAuth();
const sessionUser = computed(() => auth.user.value);
const { loggedIn, isOwnGroup } = useLoggedInState();
const groupSlug = useShellGroupSlug();
const homeLink = computed(() => (groupSlug.value ? `/g/${groupSlug.value}` : "/"));

const accountLinks = useAccountLinks();
const { isDark, toggle: toggleTheme } = useThemeToggle();
const { announcementsEnabled, newAnnouncements } = useAnnouncements();

const visibleTopLinks = computed(() => props.topLinks.filter(link => !link.restricted || isOwnGroup.value));
const visibleSecondaryLinks = computed(() => props.secondaryLinks.filter(link => !link.restricted || isOwnGroup.value));

// Groups start closed unless a link asks to start open
const openGroups = ref<string[]>(
  [...props.topLinks, ...props.secondaryLinks].filter(link => link.childrenStartExpanded).map(link => link.title),
);

const userFavoritesLink = computed(() => auth.user.value ? getFavoritesRoute(auth.user.value.groupSlug, auth.user.value.id) : undefined);

// The router ignores the query when it marks links as active, so the plain explorer would count as favorites
const route = useRoute();
const userFavoritesActive = computed(() => !!userFavoritesLink.value
  && route.path === userFavoritesLink.value.path
  && route.query.queryFilter === userFavoritesLink.value.query.queryFilter);
</script>

<style scoped>
.sp-sidebar.v-navigation-drawer {
  background: transparent;
  border: 0;
}

.sp-sidebar__panel {
  display: flex;
  flex-direction: column;
  height: calc(100% - 24px);
  margin: 12px 0 12px 12px;
  padding: 14px 10px 10px;
  border-radius: var(--sp-radius-xl);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-md);
}

.sp-sidebar__brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 2px 8px 14px;
  color: var(--sp-ink);
  text-decoration: none;
  border-radius: var(--sp-radius-pill);
}

.sp-sidebar__brand-name {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 650;
  font-size: 1.6rem;
  letter-spacing: -0.02em;
  line-height: 1;
}

.sp-sidebar__create {
  padding: 2px 6px 12px;
}

.sp-sidebar__create-btn {
  box-shadow: 0 6px 16px -8px color-mix(in srgb, var(--sp-primary) 70%, transparent);
  font-size: 1rem;
}

.sp-sidebar__scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  margin: 0 -4px;
  padding: 0 4px;
  scrollbar-width: thin;
}

.sp-nav {
  padding: 0;
}

.sp-nav :deep(.sp-nav__item) {
  min-height: 44px;
  margin-bottom: 2px;
  color: var(--sp-ink);
}

.sp-nav--secondary :deep(.sp-nav__item) {
  min-height: 38px;
}

.sp-nav {
  --v-list-prepend-gap: 14px;
}

.sp-nav :deep(.sp-nav__item .v-list-item__prepend > .v-icon),
.sp-nav :deep(.sp-nav__item .v-list-item__prepend .v-badge) {
  opacity: 0.78;
}

.sp-nav :deep(.sp-nav__item--child) {
  padding-inline-start: 28px !important;
}

/* The active page: a soft rose pill with deeper rose text */
.sp-nav :deep(.v-list-item--active) {
  color: var(--sp-primary-ink) !important;
}

.sp-nav :deep(.v-list-item--active) {
  background: var(--sp-primary-soft);
}

.sp-nav :deep(.v-list-item--active > .v-list-item__overlay) {
  opacity: 0;
}

.sp-nav :deep(.v-list-item--active .v-list-item__prepend > .v-icon) {
  opacity: 1;
  color: var(--sp-primary);
}

.sp-nav :deep(.v-list-item--active .v-list-item-title) {
  font-weight: 800;
}

@media (hover: hover) {
  .sp-nav :deep(.sp-nav__item:hover .v-list-item__prepend > .v-icon) {
    animation: sp-wiggle 520ms var(--sp-ease-out);
  }
}

.sp-sidebar__label {
  padding: 14px 12px 4px;
}

.sp-sidebar__label .sp-eyebrow {
  font-size: 1.3rem;
  color: var(--sp-ink-muted);
}

.sp-sidebar__footer {
  flex: none;
  padding-top: 8px;
  border-top: 1px dashed var(--sp-line-strong);
}

.sp-sidebar__user {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 6px;
  padding: 6px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-foam);
}

.sp-sidebar__user-link {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1 1 auto;
  min-width: 0;
  padding: 2px;
  border-radius: var(--sp-radius-md);
  color: var(--sp-ink);
  text-decoration: none;
}

.sp-sidebar__avatar {
  box-shadow: 0 0 0 2px var(--sp-surface);
}

.sp-sidebar__user-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.sp-sidebar__user-name {
  font-weight: 800;
  font-size: 0.9375rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sp-sidebar__user-sub {
  font-size: 0.8125rem;
  color: var(--sp-ink-muted);
}

.sp-create-menu {
  padding: 8px;
}

.sp-create-menu__item {
  min-height: 60px;
}

.sp-create-menu__icon {
  margin-inline-end: 12px;
}
</style>
