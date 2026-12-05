<template>
  <div class="sp-end">
    <section
      v-for="(section, idx) in sections"
      :key="idx"
      class="sp-end__section"
    >
      <h2 class="sp-end__title">
        {{ section.title }}
      </h2>
      <div class="sp-end__links">
        <NuxtLink
          v-for="(link, linkIdx) in section.links"
          :key="linkIdx"
          :to="unref(link.to)"
          class="sp-end__link sp-stagger-item"
          :style="{ '--i': idx * 2 + linkIdx }"
        >
          <span
            class="sp-icon-tile"
            :class="`sp-icon-tile--${section.tint}`"
          >
            <v-icon
              :icon="link.icon"
              size="20"
            />
          </span>
          <span class="sp-end__text">
            <span class="sp-end__name">{{ link.text }}</span>
            <span class="sp-end__desc">{{ link.description }}</span>
          </span>
          <v-icon
            class="sp-end__go"
            size="20"
            :icon="$globals.icons.chevronRight"
          />
        </NuxtLink>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
const i18n = useI18n();
const auth = useSporkAuth();
const groupSlug = computed(() => auth.user.value?.groupSlug);
const { $globals } = useNuxtApp();

const sections = ref([
  {
    title: i18n.t("profile.data-migrations"),
    tint: "lavender",
    links: [
      {
        icon: $globals.icons.backupRestore,
        to: "/admin/backups",
        text: i18n.t("settings.backup.backup-restore"),
        description: i18n.t("admin.setup.restore-from-v1-backup"),
      },
      {
        icon: $globals.icons.import,
        to: "/group/migrations",
        text: i18n.t("migration.recipe-migration"),
        description: i18n.t("migration.migration-description"),
      },
    ],
  },
  {
    title: i18n.t("recipe.create-recipes"),
    tint: "matcha",
    links: [
      {
        icon: $globals.icons.createAlt,
        to: computed(() => `/g/${groupSlug.value || ""}/r/create/new`),
        text: i18n.t("recipe.create-recipe"),
        description: i18n.t("recipe.create-recipe-description"),
      },
      {
        icon: $globals.icons.link,
        to: computed(() => `/g/${groupSlug.value || ""}/r/create/url`),
        text: i18n.t("recipe.import-with-url"),
        description: i18n.t("recipe.scrape-recipe-description"),
      },
    ],
  },
  {
    title: i18n.t("user.manage-users"),
    tint: "caramel",
    links: [
      {
        icon: $globals.icons.group,
        to: "/admin/manage/users",
        text: i18n.t("user.manage-users"),
        description: i18n.t("user.manage-users-description"),
      },
      {
        icon: $globals.icons.user,
        to: "/user/profile",
        text: i18n.t("profile.manage-user-profile"),
        description: i18n.t("admin.setup.manage-profile-or-get-invite-link"),
      },
    ],
  },
]);
</script>

<style scoped>
.sp-end {
  display: flex;
  flex-direction: column;
  gap: 22px;
  padding-bottom: 8px;
}

.sp-end__title {
  margin: 0 0 10px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.15rem;
}

.sp-end__links {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 10px;
}

.sp-end__link {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 12px 12px 14px;
  border: 1px solid var(--sp-line);
  border-radius: var(--sp-radius-md);
  background: var(--sp-surface);
  box-shadow: var(--sp-shadow-xs);
  color: var(--sp-ink);
  text-decoration: none;
  transition:
    transform var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out);
}

@media (hover: hover) {
  .sp-end__link:hover {
    transform: translateY(var(--sp-lift));
    box-shadow: var(--sp-shadow-md);
  }
}

.sp-end__link:active {
  transform: scale(calc((1 + var(--sp-press-scale)) / 2));
}

.sp-end__text {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-width: 0;
}

.sp-end__name {
  font-weight: 800;
}

.sp-end__desc {
  margin-top: 2px;
  font-size: 0.875rem;
  line-height: 1.4;
  color: var(--sp-ink-muted);
}

.sp-end__go {
  flex: none;
  color: var(--sp-ink-faint);
}
</style>
