<template>
  <v-container class="sp-data-page">
    <SettingsPageHeader
      :eyebrow="$t('data-pages.eyebrow')"
      :title="$t('data-pages.data-management')"
      image="/svgs/manage-recipes.svg"
    >
      {{ $t('data-pages.data-management-description') }}
    </SettingsPageHeader>

    <nav
      class="sp-datasets"
      :aria-label="$t('data-pages.choose-a-dataset')"
    >
      <p class="sp-datasets__label">
        {{ $t('data-pages.choose-a-dataset') }}
      </p>
      <div
        ref="scroller"
        class="sp-datasets__scroller"
      >
        <ul class="sp-datasets__list">
          <template
            v-for="(option, i) in DATA_TYPE_OPTIONS"
            :key="option.to"
          >
            <li
              v-if="option.groupStart && i > 0"
              class="sp-datasets__gap"
              aria-hidden="true"
            />
            <li>
              <NuxtLink
                :to="option.to"
                class="sp-datasets__tab"
                :class="{ 'sp-datasets__tab--active': isActive(option.to) }"
                :aria-current="isActive(option.to) ? 'page' : undefined"
              >
                <v-icon
                  :icon="option.icon"
                  size="18"
                />
                {{ option.text }}
              </NuxtLink>
            </li>
          </template>
        </ul>
      </div>
    </nav>

    <section>
      <NuxtPage />
    </section>
  </v-container>
</template>

<script setup lang="ts">
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";

definePageMeta({
  middleware: ["auth", "can-organize-only"],
});

const i18n = useI18n();
const { $globals } = useNuxtApp();
const route = useRoute();

const DATA_TYPE_OPTIONS = computed(() => [
  {
    text: i18n.t("general.recipes"),
    to: "/group/data/recipes",
    icon: $globals.icons.primary,
    groupStart: true,
  },
  {
    text: i18n.t("recipe.recipe-actions"),
    to: "/group/data/recipe-actions",
    icon: $globals.icons.linkVariantPlus,
  },
  {
    text: i18n.t("general.foods"),
    to: "/group/data/foods",
    icon: $globals.icons.foods,
    groupStart: true,
  },
  {
    text: i18n.t("general.units"),
    to: "/group/data/units",
    icon: $globals.icons.units,
  },
  {
    text: i18n.t("data-pages.labels.labels"),
    to: "/group/data/labels",
    icon: $globals.icons.tagArrowRight,
  },
  {
    text: i18n.t("category.categories"),
    to: "/group/data/categories",
    icon: $globals.icons.categories,
    groupStart: true,
  },
  {
    text: i18n.t("tag.tags"),
    to: "/group/data/tags",
    icon: $globals.icons.tags,
  },
  {
    text: i18n.t("tool.tools"),
    to: "/group/data/tools",
    icon: $globals.icons.potSteam,
  },
]);

function isActive(to: string) {
  return route.path === to || route.path.startsWith(`${to}/`);
}

// On phones the tabs scroll sideways; bring the current one into view
const scroller = ref<HTMLElement | null>(null);
function revealActiveTab() {
  const el = scroller.value?.querySelector<HTMLElement>(".sp-datasets__tab--active");
  if (!el || !scroller.value) return;
  const box = scroller.value;
  const left = el.offsetLeft - box.clientWidth / 2 + el.clientWidth / 2;
  box.scrollTo({ left: Math.max(0, left), behavior: "auto" });
}
onMounted(() => nextTick(revealActiveTab));
watch(() => route.path, () => nextTick(revealActiveTab));

useSeoMeta({
  title: i18n.t("data-pages.data-management"),
});
</script>

<style scoped>
.sp-data-page {
  max-width: 1180px;
}

.sp-datasets {
  margin: 22px 0 18px;
}

.sp-datasets__label {
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
  margin: 0 0 8px 4px;
}

.sp-datasets__scroller {
  overflow-x: auto;
  scrollbar-width: none;
  margin: 0 -4px;
  padding: 4px;
}

.sp-datasets__scroller::-webkit-scrollbar {
  display: none;
}

.sp-datasets__list {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  list-style: none;
  margin: 0;
  padding: 5px;
  border-radius: var(--sp-radius-lg);
  background: var(--sp-foam);
  box-shadow: inset 0 1px 2px rgba(var(--sp-shadow-rgb), 0.06);
  width: fit-content;
  max-width: 100%;
}

.sp-datasets__gap {
  width: 1px;
  height: 22px;
  margin: 0 4px;
  background: var(--sp-line-strong);
}

.sp-datasets__tab {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  min-height: 40px;
  padding: 0 14px;
  border-radius: var(--sp-radius-pill);
  font-weight: 700;
  font-size: 0.9375rem;
  color: var(--sp-ink-muted);
  text-decoration: none;
  white-space: nowrap;
  transition:
    background-color var(--sp-dur) var(--sp-ease-out),
    color var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur-fast) var(--sp-ease-pop);
}

.sp-datasets__tab:hover {
  color: var(--sp-ink);
  background: color-mix(in srgb, var(--sp-surface) 60%, transparent);
}

.sp-datasets__tab:active {
  transform: scale(var(--sp-press-scale));
}

.sp-datasets__tab--active,
.sp-datasets__tab--active:hover {
  background: var(--sp-surface);
  color: var(--sp-primary-ink);
  box-shadow: var(--sp-shadow-sm);
}

.sp-datasets__tab--active .v-icon {
  animation: sp-bounce 520ms var(--sp-ease-pop);
}

/* Phones: one row that scrolls sideways, fading at the edge so it's clear there is more */
@media (max-width: 959.98px) {
  .sp-datasets__scroller {
    mask-image: linear-gradient(90deg, black 85%, transparent);
  }

  .sp-datasets__list {
    flex-wrap: nowrap;
    max-width: none;
  }

  .sp-datasets__tab {
    min-height: 44px;
  }
}
</style>
