<template>
  <BaseDialog
    v-if="currentAnnouncement"
    v-model="dialog"
    :title="$t('announcements.announcements')"
    :icon="$globals.icons.bullhornVariant"
    :cancel-text="$t('general.done')"
    width="100%"
    max-width="1080"
  >
    <div
      class="sp-news"
      :class="{ 'sp-news--mobile': useMobile, 'sp-news--nav-open': navOpen }"
    >
      <!-- Every announcement, newest first, with unread ones marked -->
      <nav
        v-show="!useMobile || navOpen"
        class="sp-news__nav"
        :aria-label="$t('announcements.all-announcements')"
      >
        <ul class="sp-news__list">
          <li
            v-for="announcement in allAnnouncements.toReversed()"
            :key="announcement.key"
          >
            <button
              type="button"
              class="sp-news__item"
              :class="{ 'sp-news__item--active': currentAnnouncement.key === announcement.key }"
              :aria-current="currentAnnouncement.key === announcement.key ? 'true' : undefined"
              @click="setCurrentAnnouncement(announcement); navOpen = false"
            >
              <span class="sp-news__item-title">
                {{ announcement.meta?.title }}
              </span>
              <span
                v-if="announcement.date"
                class="sp-news__item-date"
              >
                {{ $d(announcement.date) }}
              </span>
              <span
                v-if="isUnread(announcement.key)"
                class="sp-news__new"
              >
                <span
                  class="sp-news__dot"
                  aria-hidden="true"
                />
                {{ $t('announcements.new') }}
              </span>
            </button>
          </li>
        </ul>
      </nav>

      <!-- The announcement itself -->
      <article
        v-show="!useMobile || !navOpen"
        :key="currentAnnouncement.key"
        class="sp-news__article"
      >
        <v-btn
          v-if="useMobile"
          :prepend-icon="$globals.icons.chevronLeft"
          variant="tonal"
          size="small"
          class="mb-3"
          @click="navOpen = true"
        >
          {{ $t("announcements.all-announcements") }}
        </v-btn>
        <p
          v-if="currentAnnouncement.date"
          class="sp-news__meta"
        >
          <span class="sp-sticker sp-sticker--caramel">
            <v-icon
              size="14"
              :icon="$globals.icons.calendar"
            />
            {{ $d(currentAnnouncement.date) }}
          </span>
        </p>
        <h3 class="sp-news__title">
          {{ currentAnnouncement.meta?.title }}
        </h3>
        <BaseSquiggle
          class="sp-news__squiggle"
          :width="84"
        />
        <div class="sp-news__body">
          <component :is="currentAnnouncement.component" />
        </div>
      </article>
    </div>
    <template #custom-card-action>
      <v-btn
        v-if="newAnnouncements.length"
        variant="text"
        :prepend-icon="$globals.icons.textBoxCheckOutline"
        @click="markAllAsRead"
      >
        {{ $t('announcements.mark-all-as-read') }}
      </v-btn>
      <v-btn
        :disabled="isLastAnnouncement(currentAnnouncement.key)"
        color="primary"
        variant="flat"
        :append-icon="$globals.icons.arrowRightBold"
        @click="nextAnnouncement"
      >
        {{ $t('announcements.next-unread') }}
      </v-btn>
    </template>
  </BaseDialog>
</template>

<script setup lang="ts">
import { useAnnouncements } from "~/composables/use-announcements";
import type { Announcement } from "~/composables/use-announcements";

const dialog = defineModel<boolean>({ default: false });

const display = useDisplay();
const useMobile = computed(() => display.smAndDown.value);
const navOpen = ref(false);

const route = useRoute();
watch(() => route.fullPath, () => { dialog.value = false; });

const { newAnnouncements, allAnnouncements, setLastRead, markAllAsRead } = useAnnouncements();

const currentAnnouncement = shallowRef<Announcement | undefined>();

watch(dialog, () => {
  if (!dialog.value || currentAnnouncement.value) {
    return;
  }

  // Show first unread on open, or fall back to the newest
  const next = newAnnouncements.value.at(0) || allAnnouncements.at(-1)!;
  setCurrentAnnouncement(next);
});

function setCurrentAnnouncement(announcement: Announcement) {
  currentAnnouncement.value = announcement;
  setLastRead(announcement.key);
  // Keep the open announcement in view in the list
  nextTick(() => {
    document.querySelector(".sp-news__item--active")?.scrollIntoView({ block: "nearest" });
  });
}

function nextAnnouncement() {
  // Find the first unread announcement after the current one (current is already removed from newAnnouncements)
  const next = newAnnouncements.value.find(a => a.key > currentAnnouncement.value!.key);
  if (next) {
    setCurrentAnnouncement(next);
  }
}

function isUnread(key: string) {
  return newAnnouncements.value.some(a => a.key === key);
}

function isLastAnnouncement(key: string) {
  if (!newAnnouncements.value.length) {
    return true;
  }
  else {
    return key >= newAnnouncements.value.at(-1)!.key;
  }
}
</script>

<style scoped>
.sp-news {
  display: flex;
  gap: 0;
  height: 62vh;
  min-height: 420px;
  padding: 0 12px 0 16px;
}

.sp-news__nav {
  flex: none;
  width: 260px;
  overflow-y: auto;
  padding: 4px 12px 4px 4px;
  border-inline-end: 1px dashed var(--sp-line-strong);
}

.sp-news__list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.sp-news__item {
  appearance: none;
  background: none;
  border: 0;
  font: inherit;
  color: inherit;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  width: 100%;
  padding: 10px 12px;
  border-radius: var(--sp-radius-md);
  text-align: start;
  transition: background-color var(--sp-dur-fast) var(--sp-ease-out);
}

.sp-news__item:hover {
  background: var(--sp-foam);
}

.sp-news__item--active,
.sp-news__item--active:hover {
  background: var(--sp-primary-soft);
}

.sp-news__item-title {
  font-weight: 700;
  font-size: 0.9375rem;
  line-height: 1.3;
}

.sp-news__item--active .sp-news__item-title {
  color: var(--sp-primary-ink);
}

.sp-news__item-date {
  font-size: 0.8125rem;
  color: var(--sp-ink-muted);
}

.sp-news__new {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: 2px;
  font-size: 0.8125rem;
  font-weight: 800;
  color: var(--sp-primary-ink);
}

.sp-news__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--sp-primary);
  box-shadow: 0 0 0 3px var(--sp-primary-soft);
}

.sp-news__article {
  flex: 1 1 auto;
  min-width: 0;
  overflow-y: auto;
  padding: 4px 8px 8px 28px;
  animation: sp-rise-in var(--sp-dur-slow) var(--sp-ease-out) both;
}

.sp-news__meta {
  margin-bottom: 10px;
}

.sp-news__title {
  margin: 0;
  max-width: 30ch;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: clamp(1.4rem, 1.1rem + 1vw, 1.8rem);
  line-height: 1.15;
  letter-spacing: -0.015em;
}

.sp-news__squiggle {
  margin: 2px 0 14px;
  color: var(--sp-primary);
}

/* Reading text: comfortable size, measure and rhythm */
.sp-news__body {
  max-width: 68ch;
  font-size: 1rem;
  line-height: 1.65;
}

.sp-news__body :deep(p) {
  margin: 0 0 12px;
}

.sp-news__body :deep(ul),
.sp-news__body :deep(ol) {
  margin: 4px 0 12px;
  padding-inline-start: 1.4em;
}

.sp-news__body :deep(li) {
  margin-bottom: 4px;
}

.sp-news__body :deep(hr) {
  border: 0;
  border-top: 2px dashed var(--sp-line);
  margin: 18px 0;
}

.sp-news__body :deep(h1),
.sp-news__body :deep(h2),
.sp-news__body :deep(h3),
.sp-news__body :deep(h4) {
  margin: 18px 0 8px;
  font-size: 1.15rem;
}

.sp-news__body :deep(a:not(.v-btn)) {
  color: var(--sp-primary-ink);
  font-weight: 700;
}

.sp-news__body :deep(code) {
  padding: 1px 6px;
  border-radius: var(--sp-radius-xs);
  background: var(--sp-foam);
  font-size: 0.875em;
}

/* Phones: list or article, one at a time */
.sp-news--mobile {
  height: auto;
  min-height: 0;
  padding: 0 18px 12px;
}

.sp-news--mobile .sp-news__nav {
  width: 100%;
  padding: 0;
  border: 0;
}

.sp-news--mobile .sp-news__article {
  padding: 0;
  overflow: visible;
}
</style>
