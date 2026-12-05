<template>
  <div class="sp-create">
    <BasePageTitle
      align="start"
      class="mt-0"
      :eyebrow="$t('recipe.something-new')"
      :title="$t('recipe.add-a-recipe')"
    >
      {{ $t('recipe.select-one-of-the-various-ways-to-create-a-recipe') }}
    </BasePageTitle>

    <div class="sp-create__layout">
      <!-- How to add it: a side list on desktop, a scrolling row of tiles on phones -->
      <nav
        ref="methodsNav"
        class="sp-create__methods"
        :class="{ 'sp-create__methods--more-left': moreLeft, 'sp-create__methods--more-right': moreRight }"
        :aria-label="$t('recipe.ways-to-add-a-recipe')"
        @scroll.passive="updateScrollHints"
      >
        <NuxtLink
          v-for="item in visibleSubpages"
          :key="item.value"
          :to="{ path: `/g/${groupSlug}/r/create/${item.value}`, query: route.query }"
          class="sp-method"
          :class="{ 'sp-method--active': subpage === item.value }"
          :aria-current="subpage === item.value ? 'page' : undefined"
        >
          <span
            class="sp-icon-tile sp-method__tile"
            :class="item.tint ? `sp-icon-tile--${item.tint}` : ''"
          >
            <v-icon
              :icon="item.icon"
              size="20"
            />
          </span>
          <span class="sp-method__text">
            <span class="sp-method__name">{{ item.text }}</span>
            <span class="sp-method__desc">{{ item.description }}</span>
          </span>
        </NuxtLink>
      </nav>

      <section class="sp-create__card">
        <BaseDoodle
          :key="currentDoodle"
          :name="currentDoodle"
          :size="64"
          animation="bob"
          class="sp-create__doodle"
        />
        <NuxtPage />
      </section>
    </div>

    <AdvancedOnly>
      <p class="sp-create__more">
        <router-link
          :to="`/group/migrations`"
          class="text-primary"
        >
          {{ $t('recipe.looking-for-migrations') }}
        </router-link>
      </p>
    </AdvancedOnly>
  </div>
</template>

<script setup lang="ts">
import { useResizeObserver } from "@vueuse/core";
import type { DoodleName } from "~/lib/doodles";
import AdvancedOnly from "~/components/global/AdvancedOnly.vue";
import { useGroupSelf } from "~/composables/use-groups";

definePageMeta({
  middleware: ["auth", "group-only"],
});

const i18n = useI18n();
const auth = useSporkAuth();
const { $globals } = useNuxtApp();
const { group } = useGroupSelf();

useSeoMeta({
  title: i18n.t("general.create"),
});

interface CreateMethod {
  icon: string;
  text: string;
  description: string;
  value: string;
  tint?: "matcha" | "caramel" | "lavender" | "foam";
  doodle: DoodleName;
  hide?: boolean;
}

const subpages = computed<CreateMethod[]>(() => [
  {
    icon: $globals.icons.link,
    text: i18n.t("recipe.import-with-url"),
    description: i18n.t("recipe.create-method-url"),
    value: "url",
    doodle: "search",
  },
  {
    icon: $globals.icons.link,
    text: i18n.t("recipe.bulk-url-import"),
    description: i18n.t("recipe.create-method-bulk"),
    value: "bulk",
    tint: "caramel",
    doodle: "list",
  },
  {
    icon: $globals.icons.codeTags,
    text: i18n.t("recipe.import-from-html-or-json"),
    description: i18n.t("recipe.create-method-html"),
    value: "html",
    tint: "lavender",
    doodle: "book",
  },
  {
    icon: $globals.icons.autoFix,
    text: i18n.t("recipe.import-with-ai"),
    description: i18n.t("recipe.create-method-ai"),
    value: "ai",
    tint: "lavender",
    doodle: "sparkle",
    hide: !group.value?.aiProviderSettings?.aiEnabled,
  },
  {
    icon: $globals.icons.edit,
    text: i18n.t("recipe.create-recipe"),
    description: i18n.t("recipe.create-method-new"),
    value: "new",
    tint: "matcha",
    doodle: "whisk",
  },
  {
    icon: $globals.icons.zip,
    text: i18n.t("recipe.import-with-zip"),
    description: i18n.t("recipe.create-method-zip"),
    value: "zip",
    tint: "caramel",
    doodle: "tote",
  },
  {
    icon: $globals.icons.robot,
    text: i18n.t("recipe.debug-scraper"),
    description: i18n.t("recipe.create-method-debug"),
    value: "debug",
    tint: "foam",
    doodle: "pot",
  },
]);

const visibleSubpages = computed(() => subpages.value.filter(item => !item.hide));

// On phones the methods scroll sideways; keep the chosen one in view, and fade the edge that has more
const methodsNav = ref<HTMLElement | null>(null);
const moreLeft = ref(false);
const moreRight = ref(false);
function updateScrollHints() {
  const nav = methodsNav.value;
  if (!nav) {
    return;
  }
  moreLeft.value = nav.scrollLeft > 4;
  moreRight.value = nav.scrollLeft + nav.clientWidth < nav.scrollWidth - 4;
}
useResizeObserver(methodsNav, updateScrollHints);
function showActiveMethod(smooth: boolean) {
  const nav = methodsNav.value;
  const active = nav?.querySelector<HTMLElement>(".sp-method--active");
  if (!nav || !active || nav.scrollWidth <= nav.clientWidth) {
    return;
  }
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  nav.scrollTo({
    left: active.offsetLeft - (nav.clientWidth - active.offsetWidth) / 2,
    behavior: smooth && !reduce ? "smooth" : "auto",
  });
}
const currentDoodle = computed<DoodleName>(() => subpages.value.find(item => item.value === subpage.value)?.doodle ?? "whisk");

const route = useRoute();
const router = useRouter();
const groupSlug = computed(() => route.params.groupSlug || auth.user.value?.groupSlug || "");

onMounted(() => nextTick(() => {
  showActiveMethod(false);
  updateScrollHints();
}));

const subpage = computed({
  set(subpage: string) {
    router.push({ path: `/g/${groupSlug.value}/r/create/${subpage}`, query: route.query });
  },
  get() {
    return route.path.split("/").pop() ?? "url";
  },
});

watch(subpage, () => nextTick(() => showActiveMethod(true)));
</script>

<style scoped>
.sp-create {
  max-width: var(--sp-content-max);
  margin: 0 auto;
  padding: 16px var(--sp-gutter) 56px;
}

@media (min-width: 960px) {
  .sp-create {
    padding: 16px 32px 64px;
  }
}

.sp-create__layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 18px;
  margin-top: 24px;
}

@media (min-width: 1100px) {
  .sp-create__layout {
    grid-template-columns: 290px minmax(0, 1fr);
    align-items: start;
    gap: 28px;
  }
}

/* Methods: a vertical list of tiles on wide screens */
.sp-create__methods {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.sp-method {
  display: flex;
  align-items: center;
  gap: 14px;
  min-height: 64px;
  padding: 10px 14px 10px 10px;
  border-radius: var(--sp-radius-md);
  border: 1px solid transparent;
  color: var(--sp-ink);
  text-decoration: none;
  transition:
    background-color var(--sp-dur) var(--sp-ease-out),
    border-color var(--sp-dur) var(--sp-ease-out),
    transform var(--sp-dur-fast) var(--sp-ease-pop);
}

@media (hover: hover) {
  .sp-method:hover {
    background: color-mix(in srgb, var(--sp-surface) 70%, transparent);
  }
}

.sp-method:active {
  transform: scale(var(--sp-press-scale));
}

.sp-method--active,
.sp-method--active:hover {
  background: var(--sp-surface);
  border-color: var(--sp-line);
  box-shadow: var(--sp-shadow-sm);
}

.sp-method--active .sp-method__tile {
  --sp-tile-bg: var(--sp-primary);
  --sp-tile-ink: rgb(var(--v-theme-on-primary));
}

.sp-method__text {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.sp-method__name {
  font-weight: 700;
  font-size: 0.9375rem;
  line-height: 1.3;
}

.sp-method--active .sp-method__name {
  color: var(--sp-primary-ink);
}

.sp-method__desc {
  font-size: 0.8125rem;
  line-height: 1.35;
  color: var(--sp-ink-muted);
}

/* Phones and tablets: a scrolling row of chips, the chosen one in rose */
@media (max-width: 1099.98px) {
  .sp-create__methods {
    flex-direction: row;
    gap: 8px;
    margin: 0 calc(var(--sp-gutter) * -1);
    padding: 4px var(--sp-gutter) 8px;
    overflow-x: auto;
    scroll-snap-type: x proximity;
    scroll-padding-inline: var(--sp-gutter);
    scrollbar-width: none;
  }

  .sp-create__methods::-webkit-scrollbar {
    display: none;
  }

  /* A soft fade on the side that has more chips, so it's clear the row scrolls */
  .sp-create__methods--more-right {
    mask-image: linear-gradient(to right, black calc(100% - 56px), transparent);
  }

  .sp-create__methods--more-left {
    mask-image: linear-gradient(to left, black calc(100% - 56px), transparent);
  }

  .sp-create__methods--more-left.sp-create__methods--more-right {
    mask-image: linear-gradient(to right, transparent, black 56px, black calc(100% - 56px), transparent);
  }

  .sp-method {
    flex: none;
    gap: 8px;
    min-height: 48px;
    padding: 4px 16px 4px 5px;
    border-radius: var(--sp-radius-pill);
    background: var(--sp-surface);
    border-color: var(--sp-line);
    scroll-snap-align: start;
  }

  .sp-method__tile {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    transform: none;
  }

  .sp-method__desc {
    display: none;
  }

  .sp-method__name {
    white-space: nowrap;
  }

  .sp-method--active,
  .sp-method--active:hover {
    background: var(--sp-primary-soft);
    border-color: color-mix(in srgb, var(--sp-primary) 35%, transparent);
    box-shadow: none;
  }
}

/* The form: a paper card with a doodle peeking over its corner */
.sp-create__card {
  position: relative;
  min-width: 0;
  padding: 18px 10px 14px;
  border-radius: var(--sp-radius-xl);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line);
  box-shadow: var(--sp-shadow-md);
}

@media (min-width: 600px) {
  .sp-create__card {
    padding: 24px 18px 18px;
  }
}

.sp-create__doodle {
  position: absolute;
  top: -26px;
  right: 22px;
  color: var(--sp-ink);
}

.sp-create__more {
  margin-top: 28px;
  text-align: center;
  font-weight: 600;
}
</style>
