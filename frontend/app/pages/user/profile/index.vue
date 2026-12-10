<template>
  <v-container
    v-if="user"
    class="sp-profile"
  >
    <!-- Hello -->
    <header class="sp-profile__hello">
      <div class="sp-profile__avatar">
        <UserAvatar
          :tooltip="false"
          size="104"
          :user-id="user.id"
          class="sp-profile__avatar-img"
        />
        <BaseDoodle
          name="sparkle"
          :size="30"
          animation="twinkle"
          class="sp-profile__sparkle"
        />
      </div>
      <p class="sp-eyebrow sp-profile__eyebrow">
        <BaseDoodle
          name="cup"
          :size="34"
          class="sp-profile__cup"
        />
        {{ $t('profile.hello-again') }}
      </p>
      <h1 class="sp-profile__name">
        {{ user.fullName }}
      </h1>
      <BaseSquiggle
        class="sp-profile__squiggle"
        :width="104"
      />
      <p class="sp-profile__desc">
        {{ $t('profile.description') }}
      </p>
      <v-btn
        v-if="user.canInvite"
        variant="tonal"
        color="primary"
        class="mt-4"
        :prepend-icon="$globals.icons.linkVariantPlus"
        :text="$t('profile.get-invite-link')"
        @click="inviteDialog = true"
      />
      <UserInviteDialog v-model="inviteDialog" />
    </header>

    <!-- At a glance -->
    <section
      class="sp-profile__section"
      aria-labelledby="profile-stats"
    >
      <div class="sp-profile__section-head">
        <h2
          id="profile-stats"
          class="sp-profile__section-title"
        >
          {{ $t('profile.household-statistics') }}
        </h2>
        <p class="sp-profile__section-desc">
          {{ $t('profile.account-summary-description') }}
        </p>
      </div>
      <div class="sp-profile__stats">
        <StatsCards
          v-for="(value, key, i) in filteredStats"
          :key="`${key}-${value}`"
          class="sp-stagger-item"
          :style="{ '--i': i }"
          :icon="getStatsIcon(key)"
          :tint="getStatsTint(key)"
          :to="getStatsTo(key)"
        >
          <template #title>
            {{ getStatsTitle(key) }}
          </template>
          <template #value>
            {{ value }}
          </template>
        </StatsCards>
      </div>
    </section>

    <!-- Destinations, grouped; connecting an AI assistant follows the personal settings -->
    <template
      v-for="group in linkGroups"
      :key="group.id"
    >
      <section
        class="sp-profile__section"
        :aria-labelledby="`profile-${group.id}`"
      >
        <div class="sp-profile__section-head">
          <h2
            :id="`profile-${group.id}`"
            class="sp-profile__section-title"
          >
            <span
              class="sp-icon-tile sp-profile__section-icon"
              :class="group.tint !== 'blush' ? `sp-icon-tile--${group.tint}` : undefined"
            >
              <v-icon
                :icon="group.icon"
                size="18"
              />
            </span>
            {{ group.title }}
          </h2>
          <p class="sp-profile__section-desc">
            {{ group.description }}
          </p>
        </div>
        <div class="sp-profile__cards">
          <div
            v-for="(card, i) in group.cards"
            :key="card.to"
            class="sp-stagger-item"
            :style="{ '--i': i }"
          >
            <UserProfileLinkCard
              :link="{ text: card.linkText, to: card.to }"
              :image="card.image"
              :icon="card.icon"
              :tint="card.tint"
            >
              <template #title>
                {{ card.title }}
              </template>
              {{ card.description }}
            </UserProfileLinkCard>
          </div>
        </div>
      </section>

      <section
        v-if="group.id === 'personal'"
        class="sp-profile__section"
        aria-labelledby="profile-assistant"
      >
        <div class="sp-profile__section-head">
          <h2
            id="profile-assistant"
            class="sp-profile__section-title"
          >
            <span class="sp-icon-tile sp-icon-tile--lavender sp-profile__section-icon">
              <v-icon
                :icon="$globals.icons.robot"
                size="18"
              />
            </span>
            {{ $t('mcp.connect-an-ai-assistant') }}
          </h2>
          <p class="sp-profile__section-desc">
            {{ $t('mcp.connect-description') }}
          </p>
        </div>
        <UserProfileAssistantCard
          class="sp-rise-in"
          :url="$appInfo.mcpUrl"
          :oauth-available="$appInfo.mcpOauthAvailable"
          :advanced="advanced"
        />
      </section>
    </template>
  </v-container>
</template>

<script setup lang="ts">
import UserProfileLinkCard from "@/components/Domain/User/UserProfileLinkCard.vue";
import UserProfileAssistantCard from "@/components/Domain/User/UserProfileAssistantCard.vue";
import { useUserApi } from "~/composables/api";
import UserAvatar from "@/components/Domain/User/UserAvatar.vue";
import { useAsyncKey } from "~/composables/use-utils";
import StatsCards from "~/components/global/StatsCards.vue";
import type { UserOut } from "~/lib/api/types/user";
import UserInviteDialog from "~/components/Domain/User/UserInviteDialog.vue";

definePageMeta({
  name: "UserProfile",
  middleware: ["auth"],
  scrollToTop: true,
});

const i18n = useI18n();
const auth = useSporkAuth();
const { $appInfo, $globals } = useNuxtApp();
const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug || auth.user.value?.groupSlug || "");

useSeoMeta({
  title: i18n.t("settings.profile"),
});

const user = computed<UserOut | null>(() => {
  const authUser = auth.user.value;
  if (!authUser) return null;

  // Override canInvite if password login is disabled
  const canInvite = !$appInfo.allowPasswordLogin ? false : authUser.canInvite;

  return {
    ...authUser,
    canInvite,
  };
});

const inviteDialog = ref(false);
const api = useUserApi();

const { data: stats } = useAsyncData(useAsyncKey(), async () => {
  const { data } = await api.households.statistics();

  if (data) {
    return data;
  }
});

const filteredStats = computed(() => {
  const statsData = stats.value;
  if (!statsData) return {};
  if (!user.value?.canManage) {
    const { totalUsers, ...rest } = statsData;
    return rest;
  }
  return statsData;
});

const statsText: { [key: string]: string } = {
  totalRecipes: i18n.t("general.recipes"),
  totalUsers: i18n.t("user.users"),
  totalCategories: i18n.t("sidebar.categories"),
  totalTags: i18n.t("sidebar.tags"),
  totalTools: i18n.t("tool.tools"),
};

function getStatsTitle(key: string) {
  return statsText[key] ?? "unknown";
}

const iconText: { [key: string]: string } = {
  totalUsers: $globals.icons.user,
  totalCategories: $globals.icons.categories,
  totalTags: $globals.icons.tags,
  totalTools: $globals.icons.potSteam,
};

function getStatsIcon(key: string) {
  return iconText[key] ?? $globals.icons.primary;
}

const statsTint: { [key: string]: "blush" | "matcha" | "caramel" | "lavender" } = {
  totalRecipes: "blush",
  totalUsers: "lavender",
  totalCategories: "matcha",
  totalTags: "caramel",
  totalTools: "lavender",
};

function getStatsTint(key: string) {
  return statsTint[key] ?? "blush";
}

// ============================================================
// Link cards, grouped by who they affect

type Tint = "blush" | "matcha" | "caramel" | "lavender";

interface ProfileLink {
  to: string;
  title: string;
  description: string;
  linkText: string;
  image: string;
  icon: string;
  tint: Tint;
  show: boolean;
}

interface ProfileLinkGroup {
  id: string;
  title: string;
  description: string;
  icon: string;
  tint: Tint;
  cards: ProfileLink[];
}

const advanced = computed(() => !!user.value?.advanced);

const linkGroups = computed<ProfileLinkGroup[]>(() => {
  const u = user.value;
  if (!u) return [];
  const groups: ProfileLinkGroup[] = [
    {
      id: "personal",
      title: i18n.t("profile.personal"),
      description: i18n.t("profile.personal-description"),
      icon: $globals.icons.user,
      tint: "blush",
      cards: [
        {
          to: "/user/profile/edit",
          title: i18n.t("profile.user-settings"),
          description: i18n.t("profile.user-settings-description"),
          linkText: i18n.t("profile.manage-user-profile"),
          image: "/svgs/manage-profile.svg",
          icon: $globals.icons.user,
          tint: "blush",
          show: true,
        },
        {
          to: "/user/profile/connected-apps",
          title: i18n.t("oauth.connected-apps"),
          description: i18n.t("oauth.connected-apps-description"),
          linkText: i18n.t("oauth.manage-connected-apps"),
          image: "/svgs/manage-api-tokens.svg",
          icon: $globals.icons.robot,
          tint: "lavender",
          show: true,
        },
        {
          to: "/user/profile/api-tokens",
          title: i18n.t("settings.token.api-tokens"),
          description: i18n.t("profile.api-tokens-description"),
          linkText: i18n.t("profile.manage-your-api-tokens"),
          image: "/svgs/manage-api-tokens.svg",
          icon: $globals.icons.api,
          tint: "lavender",
          show: advanced.value,
        },
      ],
    },
    {
      id: "household",
      title: i18n.t("household.household"),
      description: i18n.t("profile.household-description"),
      icon: $globals.icons.household,
      tint: "matcha",
      cards: [
        {
          to: "/household",
          title: i18n.t("profile.household-settings"),
          description: i18n.t("profile.household-settings-description"),
          linkText: i18n.t("profile.household-settings"),
          image: "/svgs/manage-group-settings.svg",
          icon: $globals.icons.household,
          tint: "matcha",
          show: !!u.canManageHousehold,
        },
        {
          to: "/household/members",
          title: i18n.t("profile.members"),
          description: i18n.t("profile.members-description"),
          linkText: i18n.t("profile.manage-members"),
          image: "/svgs/manage-members.svg",
          icon: $globals.icons.group,
          tint: "caramel",
          show: !!u.canManage,
        },
        {
          to: "/household/mealplan/settings",
          title: i18n.t("meal-plan.meal-plan-settings"),
          description: i18n.t("profile.meal-plan-settings-description"),
          linkText: i18n.t("meal-plan.meal-plan-settings"),
          image: "/svgs/manage-tasks.svg",
          icon: $globals.icons.calendar,
          tint: "blush",
          show: true,
        },
        {
          to: `/g/${groupSlug.value}/cookbooks`,
          title: i18n.t("sidebar.cookbooks"),
          description: i18n.t("profile.cookbooks-description"),
          linkText: i18n.t("profile.manage-cookbooks"),
          image: "/svgs/manage-cookbooks.svg",
          icon: $globals.icons.pages,
          tint: "lavender",
          show: true,
        },
        {
          to: "/household/webhooks",
          title: i18n.t("settings.webhooks.webhooks"),
          description: i18n.t("profile.webhooks-description"),
          linkText: i18n.t("profile.manage-webhooks"),
          image: "/svgs/manage-webhooks.svg",
          icon: $globals.icons.webhook,
          tint: "matcha",
          show: advanced.value && !!u.canManageHousehold,
        },
        {
          to: "/household/notifiers",
          title: i18n.t("profile.notifiers"),
          description: i18n.t("profile.notifiers-description"),
          linkText: i18n.t("profile.manage-notifiers"),
          image: "/svgs/manage-notifiers.svg",
          icon: $globals.icons.bellPlus,
          tint: "caramel",
          show: advanced.value && !!u.canManageHousehold,
        },
      ],
    },
  ];

  if (u.canManage || u.canOrganize || u.advanced) {
    groups.push({
      id: "group",
      title: i18n.t("group.group"),
      description: i18n.t("profile.group-description"),
      icon: $globals.icons.group,
      tint: "caramel",
      cards: [
        {
          to: "/group",
          title: i18n.t("profile.group-settings"),
          description: i18n.t("profile.group-settings-description"),
          linkText: i18n.t("profile.group-settings"),
          image: "/svgs/manage-group-settings.svg",
          icon: $globals.icons.cog,
          tint: "caramel",
          show: !!u.canManage,
        },
        {
          to: "/group/data/foods",
          title: i18n.t("profile.manage-data"),
          description: i18n.t("profile.manage-data-description"),
          linkText: i18n.t("profile.manage-data"),
          image: "/svgs/manage-recipes.svg",
          icon: $globals.icons.database,
          tint: "matcha",
          show: !!u.canOrganize,
        },
        {
          to: "/group/migrations",
          title: i18n.t("profile.data-migrations"),
          description: i18n.t("profile.data-migrations-description"),
          linkText: i18n.t("profile.manage-data-migrations"),
          image: "/svgs/manage-data-migrations.svg",
          icon: $globals.icons.import,
          tint: "lavender",
          show: advanced.value,
        },
      ],
    });
  }

  return groups
    .map(group => ({ ...group, cards: group.cards.filter(card => card.show) }))
    .filter(group => group.cards.length > 0);
});

const statsTo = computed<{ [key: string]: string }>(() => {
  return {
    totalRecipes: `/g/${groupSlug.value}/`,
    totalUsers: "/household/members",
    totalCategories: `/g/${groupSlug.value}/recipes/categories`,
    totalTags: `/g/${groupSlug.value}/recipes/tags`,
    totalTools: `/g/${groupSlug.value}/recipes/tools`,
  };
});

function getStatsTo(key: string) {
  return statsTo.value[key] ?? "unknown";
}
</script>

<style scoped>
.sp-profile {
  max-width: 1120px;
  padding-bottom: 40px;
}

/* ---- Hello ---- */
.sp-profile__hello {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  margin: 4px 0 28px;
}

.sp-profile__avatar {
  position: relative;
  margin-bottom: 14px;
  animation: sp-pop-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.sp-profile__avatar-img {
  box-shadow:
    0 0 0 5px var(--sp-surface),
    0 0 0 11px var(--sp-primary-soft),
    var(--sp-shadow-md);
}

.sp-profile__sparkle {
  position: absolute;
  top: -10px;
  right: -14px;
  color: var(--sp-primary);
}

.sp-profile__eyebrow {
  color: var(--sp-primary-ink);
  display: inline-flex;
  align-items: flex-end;
  gap: 6px;
  margin-top: 8px;
}

.sp-profile__cup {
  color: var(--sp-ink);
  margin-bottom: -2px;
}

.sp-profile__name {
  margin: 2px 0 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: clamp(1.9rem, 1.4rem + 1.8vw, 2.6rem);
  line-height: 1.1;
  letter-spacing: -0.02em;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

.sp-profile__squiggle {
  color: var(--sp-primary);
  margin-top: 2px;
}

.sp-profile__desc {
  margin-top: 10px;
  max-width: 52ch;
  color: var(--sp-ink-muted);
  font-size: 1rem;
  line-height: 1.55;
}

/* ---- Sections ---- */
.sp-profile__section + .sp-profile__section {
  margin-top: 34px;
}

.sp-profile__section-head {
  margin-bottom: 14px;
}

.sp-profile__section-title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.45rem;
  line-height: 1.2;
  letter-spacing: -0.01em;
}

.sp-profile__section-icon {
  width: 34px;
  height: 34px;
  border-radius: 12px;
}

.sp-profile__section-desc {
  margin-top: 6px;
  max-width: 70ch;
  font-size: 0.9375rem;
  line-height: 1.5;
  color: var(--sp-ink-muted);
}

.sp-profile__stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 12px;
}

/* auto-fit: a row with fewer cards stretches them instead of leaving an empty cell */
.sp-profile__cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
  gap: 16px;
}

@media (max-width: 599.98px) {
  .sp-profile__hello {
    margin-bottom: 28px;
  }

  .sp-profile__stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .sp-profile__stats :deep(.sp-stat__row) {
    padding: 12px;
    gap: 10px;
  }

  .sp-profile__stats :deep(.sp-stat__value) {
    font-size: 1.5rem;
  }

  .sp-profile__stats :deep(.sp-stat__go) {
    display: none;
  }

  .sp-profile__cards {
    grid-template-columns: 1fr;
    gap: 10px;
  }

  .sp-profile__section + .sp-profile__section {
    margin-top: 32px;
  }

  .sp-profile__section-title {
    font-size: 1.3rem;
  }
}
</style>
