<template>
  <v-bottom-sheet
    v-model="modelValue"
    max-width="640"
    scrollable
  >
    <v-card class="sp-more">
      <v-card-text class="sp-more__body">
        <!-- Who's here -->
        <div class="sp-more__head">
          <template v-if="loggedIn && sessionUser">
            <NuxtLink
              to="/user/profile"
              class="sp-more__user"
            >
              <UserAvatar
                :user-id="sessionUser.id"
                :tooltip="false"
                size="48"
                class="sp-more__avatar"
              />
              <span class="sp-more__who">
                <span class="sp-more__name">{{ sessionUser.fullName }}</span>
                <span class="sp-more__sub">{{ $t("user.view-profile") }}</span>
              </span>
            </NuxtLink>
            <v-btn
              v-if="isOwnGroup && favoritesLink"
              :to="favoritesLink"
              :active="favoritesActive"
              :icon="favoritesActive ? $globals.icons.heart : $globals.icons.heartOutline"
              :aria-label="$t('user.favorite-recipes')"
              variant="tonal"
              color="primary"
            />
          </template>
          <div
            v-else
            class="sp-more__guest"
          >
            <span class="sp-eyebrow">{{ $t("user.hello-there") }}</span>
            <v-btn
              to="/login"
              color="primary"
              variant="flat"
              :prepend-icon="$globals.icons.user"
            >
              {{ $t("user.login") }}
            </v-btn>
          </div>
          <v-btn
            variant="tonal"
            icon
            :aria-label="isDark ? $t('settings.theme.light-mode') : $t('settings.theme.dark-mode')"
            @click="toggleTheme"
          >
            <v-icon
              :key="isDark ? 'sun' : 'moon'"
              :icon="isDark ? $globals.icons.weatherSunny : $globals.icons.weatherNight"
              class="sp-more__theme-icon"
            />
          </v-btn>
        </div>

        <!-- Everywhere else -->
        <div
          v-if="tiles.length"
          class="sp-more__tiles"
        >
          <NuxtLink
            v-for="(tile, i) in tiles"
            :key="tile.to"
            :to="tile.to"
            class="sp-tile sp-stagger-item"
            :class="{ 'sp-tile--active': route.path === tile.to }"
            :style="{ '--i': i }"
          >
            <span
              class="sp-icon-tile"
              :class="TILE_TINTS[i % TILE_TINTS.length]"
            >
              <v-icon
                :icon="tile.icon"
                size="22"
              />
            </span>
            <span class="sp-tile__label">{{ tile.title }}</span>
          </NuxtLink>
        </div>

        <!-- Cookbooks (or developer tools on admin pages) -->
        <template v-if="secondary.length">
          <div
            v-if="secondaryHeader"
            class="sp-more__label"
          >
            <span class="sp-eyebrow">{{ secondaryHeader }}</span>
          </div>
          <v-list
            density="comfortable"
            class="sp-more__list"
          >
            <template
              v-for="link in secondary"
              :key="link.key || link.title"
            >
              <template v-if="link.children">
                <v-list-subheader>{{ link.title }}</v-list-subheader>
                <v-list-item
                  v-for="child in link.children"
                  :key="child.key || child.title"
                  :to="child.to"
                  :prepend-icon="child.icon"
                  :title="child.title"
                  exact
                />
              </template>
              <v-list-item
                v-else
                :to="link.to"
                :prepend-icon="link.icon"
                :title="link.title"
                exact
              />
            </template>
          </v-list>
        </template>

        <!-- Settings and account -->
        <v-list
          v-if="loggedIn"
          density="comfortable"
          class="sp-more__list sp-more__list--account"
        >
          <v-list-item
            v-for="link in accountLinks"
            :key="link.title"
            :to="link.to"
            :prepend-icon="link.icon"
            :title="link.title"
          />
          <v-list-item
            v-if="announcementsEnabled"
            :title="$t('announcements.announcements')"
            @click="openAnnouncements"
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
          <v-list-item
            :prepend-icon="$globals.icons.logout"
            :title="$t('user.logout')"
            @click="logout"
          />
        </v-list>
      </v-card-text>
    </v-card>
  </v-bottom-sheet>
</template>

<script setup lang="ts">
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import { useAnnouncements } from "~/composables/use-announcements";
import { useAccountLinks, useFavoritesLink, useTabLinks, useThemeToggle } from "~/composables/use-app-navigation";
import type { SideBarLink } from "~/types/application-types";

/** Everything from the desktop sidebar that isn't already a tab */
const props = withDefaults(defineProps<{
  topLinks: SideBarLink[];
  secondaryLinks?: SideBarLink[];
  secondaryHeader?: string;
}>(), {
  secondaryLinks: () => [],
  secondaryHeader: "",
});

const emit = defineEmits<{ announcements: [] }>();

const modelValue = defineModel<boolean>({ default: false });

const TILE_TINTS = ["", "sp-icon-tile--matcha", "sp-icon-tile--caramel", "sp-icon-tile--lavender"];

const route = useRoute();
const auth = useSporkAuth();
const sessionUser = computed(() => auth.user.value);
const { loggedIn, isOwnGroup } = useLoggedInState();
const tabs = useTabLinks();
const accountLinks = useAccountLinks();
const { link: favoritesLink, active: favoritesActive } = useFavoritesLink();
const { isDark, toggle: toggleTheme } = useThemeToggle();
const { announcementsEnabled, newAnnouncements } = useAnnouncements();

const visible = (link: SideBarLink) => !link.restricted || isOwnGroup.value;

const tiles = computed(() => {
  const tabDestinations = new Set(tabs.value.map(tab => tab.to).filter(Boolean));
  return props.topLinks
    .filter(visible)
    .flatMap(link => (link.children ? link.children.filter(visible) : [link]))
    .filter(link => link.to && !tabDestinations.has(link.to));
});

const secondary = computed(() => props.secondaryLinks.filter(visible));

function openAnnouncements() {
  modelValue.value = false;
  emit("announcements");
}

async function logout() {
  modelValue.value = false;
  try {
    await auth.signOut("/login?direct=1");
  }
  catch (e) {
    console.error(e);
  }
}
</script>

<style scoped>
.sp-more {
  max-height: 88vh;
}

.sp-more__body {
  padding: 14px 14px 18px !important;
}

.sp-more__head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 4px 4px 14px;
}

.sp-more__user {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1 1 auto;
  min-width: 0;
  padding: 4px;
  border-radius: var(--sp-radius-lg);
  color: var(--sp-ink);
  text-decoration: none;
}

.sp-more__avatar {
  box-shadow:
    0 0 0 2px var(--sp-surface),
    0 0 0 4px var(--sp-primary-soft);
}

.sp-more__who {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.sp-more__name {
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.3rem;
  line-height: 1.2;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sp-more__sub {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--sp-primary-ink);
}

.sp-more__guest {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 1 1 auto;
}

.sp-more__theme-icon {
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out);
}

.sp-more__tiles {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(104px, 1fr));
  gap: 8px;
}

.sp-tile {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 92px;
  padding: 12px 6px 10px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  color: var(--sp-ink);
  text-decoration: none;
  text-align: center;
  transition:
    transform var(--sp-dur-fast) var(--sp-ease-pop),
    background-color var(--sp-dur) var(--sp-ease-out);
}

.sp-tile:active {
  transform: scale(var(--sp-press-scale));
}

.sp-tile--active {
  border-color: color-mix(in srgb, var(--sp-primary) 45%, transparent);
  background: color-mix(in srgb, var(--sp-primary-soft) 50%, var(--sp-surface));
}

.sp-tile__label {
  font-size: 0.875rem;
  font-weight: 700;
  line-height: 1.2;
}

.sp-more__label {
  padding: 16px 8px 0;
}

.sp-more__label .sp-eyebrow {
  font-size: 1.35rem;
  color: var(--sp-ink-muted);
}

.sp-more__list {
  padding: 4px 0 0;
}

.sp-more__list :deep(.v-list-item) {
  min-height: 48px;
  border-radius: var(--sp-radius-md);
}

.sp-more__list--account {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px dashed var(--sp-line-strong);
}
</style>
