<template>
  <v-container class="sp-hooks-page">
    <BaseDialog
      v-model="state.deleteDialog"
      bottom-sheet
      color="error"
      :title="$t('events.delete-notifier')"
      :icon="$globals.icons.alertCircle"
      can-confirm
      @confirm="deleteNotifier(state.deleteTargetId)"
    >
      <v-card-text>
        {{ $t("general.confirm-delete-generic") }}
      </v-card-text>
    </BaseDialog>
    <BaseDialog
      v-model="state.createDialog"
      :title="$t('events.new-notification')"
      :icon="$globals.icons.bellPlus"
      can-submit
      @submit="createNewNotifier"
    >
      <v-card-text>
        <v-text-field
          v-model="createNotifierData.name"
          :label="$t('general.name')"
        />
        <v-text-field
          v-model="createNotifierData.appriseUrl"
          :label="$t('events.apprise-url')"
        />
      </v-card-text>
    </BaseDialog>

    <SettingsPageHeader
      :eyebrow="$t('events.notifiers-eyebrow')"
      :title="$t('events.event-notifiers')"
      image="/svgs/manage-notifiers.svg"
      tint="caramel"
    >
      {{ $t("events.new-notification-form-description") }}
      <template #actions>
        <BaseButton
          create
          @click="state.createDialog = true"
        >
          {{ $t('events.new-notifier') }}
        </BaseButton>
      </template>
    </SettingsPageHeader>

    <div class="sp-guides">
      <span class="sp-guides__label">{{ $t('events.apprise-guides') }}</span>
      <a
        v-for="guide in guides"
        :key="guide.name"
        :href="guide.href"
        target="_blank"
        rel="noopener"
        class="sp-sticker sp-sticker--foam sp-guides__link"
      >
        {{ guide.name }}
        <v-icon
          size="14"
          :icon="$globals.icons.externalLink"
        />
      </a>
    </div>

    <SettingsSection
      :icon="$globals.icons.bellPlus"
      tint="caramel"
      :title="$t('profile.notifiers')"
      :description="$t('events.notifiers-section-description')"
    >
      <v-expansion-panels
        v-if="notifiers && notifiers.length > 0"
        class="sp-hooks"
        variant="accordion"
      >
        <v-expansion-panel
          v-for="(notifier, index) in notifiers"
          :key="notifier.id"
          class="sp-hook"
        >
          <v-expansion-panel-title class="sp-hook__title">
            <span
              class="sp-icon-tile"
              :class="notifier.enabled ? 'sp-icon-tile--caramel' : 'sp-icon-tile--foam'"
            >
              <v-icon
                :icon="$globals.icons.bellPlus"
                size="20"
              />
            </span>
            <span class="sp-hook__name">{{ notifier.name }}</span>
            <span
              class="sp-hook__status"
              :class="{ 'sp-hook__status--on': notifier.enabled }"
            >
              <v-icon
                size="16"
                :icon="notifier.enabled ? $globals.icons.checkboxMarkedCircle : $globals.icons.minusCircle"
              />
              {{ notifier.enabled ? $t('events.notifier-on') : $t('events.notifier-off') }}
            </span>
          </v-expansion-panel-title>
          <v-expansion-panel-text>
            <div class="sp-hook__body">
              <SettingsSwitchRow
                v-model="notifiers[index]!.enabled"
                :label="$t('events.enable-notifier')"
              />
              <v-text-field
                v-model="notifiers[index]!.name"
                :label="$t('general.name')"
                class="mt-2"
              />
              <v-text-field
                v-model="notifiers[index]!.appriseUrl"
                :label="$t('events.apprise-url-skipped-if-blank')"
                :hint="$t('events.apprise-url-is-left-intentionally-blank')"
                persistent-hint
              />

              <p class="sp-hook__events-title">
                {{ $t("events.what-events") }}
              </p>
              <div class="sp-hook__events">
                <div
                  v-for="sec in optionsSections"
                  :key="sec.id"
                  class="sp-hook__event-group"
                  role="group"
                  :aria-labelledby="`events-${notifier.id}-${sec.id}`"
                >
                  <p
                    :id="`events-${notifier.id}-${sec.id}`"
                    class="sp-hook__event-title"
                  >
                    {{ sec.text }}
                  </p>
                  <v-checkbox
                    v-for="opt in sec.options"
                    :key="opt.key"
                    v-model="notifiers[index]!.options[opt.key]"
                    hide-details
                    density="compact"
                    :label="opt.text"
                  />
                </div>
              </div>
            </div>
            <div class="sp-hook__actions">
              <v-btn
                variant="text"
                color="error"
                :prepend-icon="$globals.icons.delete"
                @click="openDelete(notifier)"
              >
                {{ $t('general.delete') }}
              </v-btn>
              <v-spacer />
              <v-btn
                variant="outlined"
                :prepend-icon="$globals.icons.testTube"
                @click="testNotifier(notifier)"
              >
                {{ $t('events.send-test') }}
              </v-btn>
              <v-btn
                color="primary"
                variant="flat"
                :prepend-icon="$globals.icons.save"
                @click="saveNotifier(notifier)"
              >
                {{ $t('general.save') }}
              </v-btn>
            </div>
          </v-expansion-panel-text>
        </v-expansion-panel>
      </v-expansion-panels>
      <BaseEmptyState
        v-else
        compact
        doodle="cup"
        tint="caramel"
        :message="$t('events.no-notifiers-yet')"
      >
        <template #actions>
          <BaseButton
            create
            @click="state.createDialog = true"
          >
            {{ $t('events.new-notifier') }}
          </BaseButton>
        </template>
      </BaseEmptyState>
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import { useUserApi } from "~/composables/api";
import { useAsyncKey } from "~/composables/use-utils";
import type { GroupEventNotifierCreate, GroupEventNotifierOut } from "~/lib/api/types/household";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";
import SettingsSwitchRow from "~/components/Domain/Settings/SettingsSwitchRow.vue";

interface OptionKey {
  text: string;
  key: keyof GroupEventNotifierOut["options"];
}

interface OptionSection {
  id: number;
  text: string;
  options: OptionKey[];
}

definePageMeta({
  middleware: ["auth", "advanced-only", "can-manage-household-only"],
});

const api = useUserApi();
const i18n = useI18n();

useSeoMeta({
  title: i18n.t("profile.notifiers"),
});

const state = reactive({
  deleteDialog: false,
  createDialog: false,
  deleteTargetId: "",
});

const { data: notifiers } = useAsyncData(useAsyncKey(), async () => {
  const { data } = await api.groupEventNotifier.getAll();
  return data?.items;
}, { deep: true });

async function refreshNotifiers() {
  const { data } = await api.groupEventNotifier.getAll();
  notifiers.value = data?.items;
}

const createNotifierData: GroupEventNotifierCreate = reactive({
  name: "",
  enabled: true,
  appriseUrl: "",
});

async function createNewNotifier() {
  await api.groupEventNotifier.createOne(createNotifierData);
  refreshNotifiers();
}

function openDelete(notifier: GroupEventNotifierOut) {
  state.deleteDialog = true;
  state.deleteTargetId = notifier.id;
}

async function deleteNotifier(targetId: string) {
  await api.groupEventNotifier.deleteOne(targetId);
  refreshNotifiers();
  state.deleteTargetId = "";
}

async function saveNotifier(notifier: GroupEventNotifierOut) {
  await api.groupEventNotifier.updateOne(notifier.id, notifier);
  refreshNotifiers();
}

async function testNotifier(notifier: GroupEventNotifierOut) {
  await api.groupEventNotifier.test(notifier.id);
}

const guides = [
  { name: "Apprise", href: "https://github.com/caronc/apprise/wiki" },
  { name: "Gotify", href: "https://github.com/caronc/apprise/wiki/Notify_gotify" },
  { name: "Discord", href: "https://github.com/caronc/apprise/wiki/Notify_discord" },
  { name: "Home Assistant", href: "https://github.com/caronc/apprise/wiki/Notify_homeassistant" },
  { name: "Matrix", href: "https://github.com/caronc/apprise/wiki/Notify_matrix" },
  { name: "Pushover", href: "https://github.com/caronc/apprise/wiki/Notify_pushover" },
];

// ===============================================================
// Options Definitions

const optionsSections: OptionSection[] = [
  {
    id: 1,
    text: i18n.t("events.recipe-events"),
    options: [
      {
        text: i18n.t("general.create") as string,
        key: "recipeCreated",
      },
      {
        text: i18n.t("general.update") as string,
        key: "recipeUpdated",
      },
      {
        text: i18n.t("general.delete") as string,
        key: "recipeDeleted",
      },
    ],
  },
  {
    id: 2,
    text: i18n.t("events.user-events"),
    options: [
      {
        text: i18n.t("events.when-a-new-user-joins-your-group"),
        key: "userSignup",
      },
    ],
  },
  {
    id: 3,
    text: i18n.t("events.mealplan-events"),
    options: [
      {
        text: i18n.t("general.create") as string,
        key: "mealplanEntryCreated",
      },
      {
        text: i18n.t("general.update") as string,
        key: "mealplanEntryUpdated",
      },
      {
        text: i18n.t("general.delete") as string,
        key: "mealplanEntryDeleted",
      },
    ],
  },
  {
    id: 4,
    text: i18n.t("events.shopping-list-events"),
    options: [
      {
        text: i18n.t("general.create") as string,
        key: "shoppingListCreated",
      },
      {
        text: i18n.t("general.update") as string,
        key: "shoppingListUpdated",
      },
      {
        text: i18n.t("general.delete") as string,
        key: "shoppingListDeleted",
      },
    ],
  },
  {
    id: 5,
    text: i18n.t("events.cookbook-events"),
    options: [
      {
        text: i18n.t("general.create") as string,
        key: "cookbookCreated",
      },
      {
        text: i18n.t("general.update") as string,
        key: "cookbookUpdated",
      },
      {
        text: i18n.t("general.delete") as string,
        key: "cookbookDeleted",
      },
    ],
  },
  {
    id: 6,
    text: i18n.t("events.tag-events"),
    options: [
      {
        text: i18n.t("general.create") as string,
        key: "tagCreated",
      },
      {
        text: i18n.t("general.update") as string,
        key: "tagUpdated",
      },
      {
        text: i18n.t("general.delete") as string,
        key: "tagDeleted",
      },
    ],
  },
  {
    id: 7,
    text: i18n.t("events.category-events"),
    options: [
      {
        text: i18n.t("general.create") as string,
        key: "categoryCreated",
      },
      {
        text: i18n.t("general.update") as string,
        key: "categoryUpdated",
      },
      {
        text: i18n.t("general.delete") as string,
        key: "categoryDeleted",
      },
    ],
  },
  {
    id: 8,
    text: i18n.t("events.label-events"),
    options: [
      {
        text: i18n.t("general.create") as string,
        key: "labelCreated",
      },
      {
        text: i18n.t("general.update") as string,
        key: "labelUpdated",
      },
      {
        text: i18n.t("general.delete") as string,
        key: "labelDeleted",
      },
    ],
  },
];
</script>

<style scoped>
.sp-hooks-page {
  max-width: 900px;
  padding-bottom: 40px;
}

.sp-guides {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin: -8px 0 22px;
}

.sp-guides__label {
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
  margin-inline-end: 4px;
}

.sp-guides__link {
  text-decoration: none;
  min-height: 32px;
}

.sp-hooks {
  border-radius: var(--sp-radius-md);
}

.sp-hook {
  border: 1px solid var(--sp-line);
  background: var(--sp-surface);
}

.sp-hook :deep(.v-expansion-panel__shadow) {
  box-shadow: none;
}

.sp-hook__title {
  gap: 12px;
  min-height: 64px;
}

.sp-hook__title :deep(.v-expansion-panel-title__overlay) {
  opacity: 0;
}

.sp-hook__name {
  flex: 1 1 auto;
  min-width: 0;
  font-weight: 800;
  overflow-wrap: anywhere;
}

.sp-hook__status {
  flex: none;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  border-radius: var(--sp-radius-pill);
  background: var(--sp-foam);
  font-size: 0.8125rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
  margin-inline-end: 6px;
}

.sp-hook__status--on {
  background: var(--sp-success-soft);
  color: color-mix(in srgb, var(--sp-success) var(--sp-ink-mix), var(--sp-ink));
}

.sp-hook__body {
  padding-top: 4px;
}

.sp-hook__events-title {
  margin: 18px 0 10px;
  font-weight: 800;
}

.sp-hook__events {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 10px;
}

.sp-hook__event-group {
  padding: 10px 12px 8px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}

.sp-hook__event-title {
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
  margin-bottom: 2px;
}

.sp-hook__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 2px dashed var(--sp-line);
}

@media (max-width: 599.98px) {
  .sp-hook__events {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }

  .sp-hook__event-group {
    padding: 8px 6px 6px 8px;
  }

  .sp-hook :deep(.v-expansion-panel-text__wrapper) {
    padding-inline: 12px;
  }

  .sp-hook__actions .v-spacer {
    display: none;
  }

  .sp-hook__actions .v-btn {
    flex: 1 1 auto;
  }

  .sp-hook__title :deep(.v-expansion-panel-title__icon) {
    margin-inline-start: 4px;
  }
}
</style>
