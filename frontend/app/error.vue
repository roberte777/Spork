<template>
  <v-app v-if="ready">
    <main class="sp-error">
      <BaseDoodle
        name="sparkle"
        :size="36"
        tint="none"
        animation="twinkle"
        class="sp-error__sparkle"
      />
      <span class="sp-eyebrow">{{ $t("page.not-found-eyebrow") }}</span>
      <div
        v-if="notFound"
        class="sp-error__code"
        aria-hidden="true"
      >
        <span>4</span>
        <BaseDoodle
          name="plate"
          :size="148"
          animation="bob"
          class="sp-error__plate"
        />
        <span>4</span>
      </div>
      <BaseDoodle
        v-else
        name="cup"
        :size="148"
        animation="bob"
        class="sp-error__plate"
      />
      <h1 class="sp-error__title">
        <slot>
          {{ notFound ? $t("page.page-not-found") : $t("page.an-error-occurred") }}
        </slot>
      </h1>
      <BaseSquiggle
        :width="96"
        class="sp-error__squiggle"
      />
      <p class="sp-error__note">
        {{ notFound ? $t("page.not-found-note") : $t("page.error-note") }}
      </p>
      <div class="sp-error__actions">
        <slot name="actions">
          <v-btn
            v-for="(button, index) in buttons"
            :key="index"
            color="primary"
            variant="flat"
            size="large"
            :prepend-icon="button.icon"
            @click="clearError({ redirect: button.to })"
          >
            {{ button.text }}
          </v-btn>
        </slot>
      </div>
    </main>
  </v-app>
</template>

<script setup lang="ts">
import { useGlobalI18n } from "~/composables/use-global-i18n";

const props = defineProps({
  error: {
    type: Object,
    default: null,
  },
});

const i18n = useGlobalI18n();
const auth = useSporkAuth();
const { $globals } = useNuxtApp();
const ready = ref(false);

const route = useRoute();
const router = useRouter();
const notFound = computed(() => props.error?.statusCode === 404);

async function insertGroupSlugIntoRoute() {
  const groupSlug = ref(auth.user.value?.groupSlug);
  if (!groupSlug.value) {
    return;
  }

  let replaceRoute = false;
  let routeVal = route.fullPath || "/";
  if (routeVal[0] !== "/") {
    routeVal = `/${routeVal}`;
  }

  // replace "recipe" in URL with "r"
  if (routeVal.includes("/recipe/")) {
    replaceRoute = true;
    routeVal = routeVal.replace("/recipe/", "/r/");
  }

  // insert groupSlug into URL
  const routeComponents = routeVal.split("/");
  if (routeComponents.length < 2 || routeComponents[1].toLowerCase() !== "g") {
    replaceRoute = true;
    routeVal = `/g/${groupSlug.value}${routeVal}`;
  }

  // Only leave the error page for a path that exists: an unknown path under
  // /g/<groupSlug> matches only the group page and would show an empty page
  if (replaceRoute && router.resolve(routeVal).name) {
    await clearError({ redirect: routeVal });
  }
}

async function handle404() {
  const normalizedRoute = route.fullPath.replace(/\/$/, "");
  const newRoute = normalizedRoute.replace(/^\/group\/(mealplan|members|notifiers|webhooks)(\/.*)?$/, "/household/$1$2");

  if (newRoute !== normalizedRoute) {
    await clearError({ redirect: newRoute });
  }
  else {
    await insertGroupSlugIntoRoute();
  }

  ready.value = true;
}

if (props.error.statusCode === 404) {
  handle404();
}
else {
  ready.value = true;
}

useSeoMeta({
  title:
        props.error.statusCode === 404
          ? (i18n.t("page.404-not-found") as string)
          : (i18n.t("page.an-error-occurred") as string),
});

const buttons = [
  { icon: $globals.icons.home, to: "/", text: i18n.t("general.home") },
];
</script>

<style scoped>
.sp-error {
  position: relative;
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 32px 20px;
  text-align: center;
  animation: sp-rise-in var(--sp-dur-enter) var(--sp-ease-out) both;
}

.sp-error__sparkle {
  position: absolute;
  top: 18%;
  right: 22%;
  color: var(--sp-primary);
}

.sp-error__code {
  display: flex;
  align-items: center;
  gap: 4px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 650;
  font-size: clamp(6rem, 22vw, 10rem);
  line-height: 1;
  color: var(--sp-primary);
}

.sp-error__plate {
  color: var(--sp-ink);
  margin: 8px 0;
}

.sp-error__code .sp-error__plate {
  width: clamp(96px, 26vw, 148px);
  height: auto;
}

.sp-error__title {
  margin-top: 12px;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.9rem;
  line-height: 1.15;
}

.sp-error__squiggle {
  margin-top: 4px;
  color: var(--sp-primary);
}

.sp-error__note {
  max-width: 30ch;
  margin-top: 12px;
  font-family: var(--sp-font-hand);
  font-weight: 600;
  font-size: 1.6rem;
  line-height: 1.15;
  color: var(--sp-ink-muted);
  transform: rotate(-1.5deg);
}

.sp-error__actions {
  display: flex;
  gap: 8px;
  margin-top: 26px;
}
</style>
