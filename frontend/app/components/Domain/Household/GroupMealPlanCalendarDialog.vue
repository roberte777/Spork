<template>
  <BaseDialog
    v-model="dialog"
    :title="$t('meal-plan.calendar-feed')"
    :icon="$globals.icons.calendar"
    :cancel-text="$t('general.close')"
    width="640"
    bottom-sheet
    disable-submit-on-enter
  >
    <v-card-text class="mp-feed">
      <p class="mp-feed__intro">
        {{ $t("meal-plan.calendar-feed-intro") }}
      </p>

      <v-progress-linear
        v-if="loading"
        indeterminate
        color="primary"
      />

      <!-- Off: say so, and how to turn it on -->
      <section
        v-else-if="!token"
        class="mp-feed__off sp-inset"
      >
        <BaseDoodle
          name="calendar"
          :size="48"
          class="mp-feed__off-doodle"
        />
        <div>
          <h3 class="mp-feed__heading">
            {{ $t("meal-plan.calendar-feed-off-title") }}
          </h3>
          <p class="mp-feed__muted">
            <template v-if="canManage">
              {{ $t("meal-plan.calendar-feed-private") }}
            </template>
            <template v-else>
              {{ $t("meal-plan.calendar-feed-ask-manager") }}
            </template>
          </p>
          <BaseButton
            v-if="canManage"
            class="mt-3"
            create
            :text="$t('meal-plan.calendar-feed-turn-on')"
            @click="createToken"
          />
        </div>
      </section>

      <template v-else>
        <!-- The link -->
        <section class="mp-feed__section">
          <h3 class="mp-feed__heading">
            {{ $t("meal-plan.calendar-feed-your-link") }}
          </h3>
          <div class="mp-feed__link">
            <input
              :id="urlId"
              class="mp-feed__url"
              :value="feedUrl"
              readonly
              :aria-label="$t('meal-plan.calendar-feed-url')"
              @focus="($event.target as HTMLInputElement).select()"
            >
            <AppButtonCopy
              :copy-text="feedUrl"
              :icon="false"
              color="primary"
              btn-class="mp-feed__copy"
            />
          </div>
          <p class="mp-feed__muted mp-feed__note">
            <v-icon
              :icon="$globals.icons.lock"
              size="16"
            />
            {{ $t("meal-plan.calendar-feed-private") }}
          </p>
        </section>

        <hr class="sp-rule-dashed">

        <!-- What goes in it -->
        <section class="mp-feed__section">
          <h3 class="mp-feed__heading">
            {{ $t("meal-plan.calendar-feed-whats-in-it") }}
          </h3>
          <v-select
            v-model="selectedTypes"
            :items="planTypeOptions"
            item-title="text"
            item-value="value"
            :label="$t('meal-plan.meal-type')"
            multiple
            chips
            closable-chips
            hide-details
          />
          <v-checkbox
            v-model="includeNotes"
            :label="$t('meal-plan.calendar-feed-include-notes')"
            density="compact"
            hide-details
          />
        </section>

        <!-- Times -->
        <section class="mp-feed__section">
          <h3 class="mp-feed__heading">
            {{ $t("meal-plan.calendar-feed-times") }}
          </h3>
          <p class="mp-feed__muted mb-3">
            {{ $t("meal-plan.calendar-feed-times-hint") }}
          </p>
          <v-row dense>
            <v-col
              v-for="option in selectedOptions"
              :key="option.value"
              cols="6"
              sm="4"
            >
              <v-text-field
                v-model="times[option.value]"
                :label="option.text"
                type="time"
                density="compact"
                clearable
                hide-details
              />
            </v-col>
          </v-row>
          <v-number-input
            v-if="hasTimes"
            v-model="duration"
            :label="$t('meal-plan.calendar-feed-duration')"
            :min="1"
            :max="24 * 60"
            control-variant="hidden"
            class="mt-4"
            hide-details
          />
        </section>

        <!-- Event details -->
        <section class="mp-feed__section">
          <h3 class="mp-feed__heading">
            {{ $t("meal-plan.calendar-feed-event-details") }}
          </h3>
          <p class="mp-feed__muted">
            {{ $t("meal-plan.calendar-feed-event-details-description") }}
          </p>
          <p class="mp-feed__warn">
            {{ $t("meal-plan.calendar-feed-event-details-change-warning") }}
          </p>
          <DocLink
            class="mt-2 mb-4"
            link="/documentation/getting-started/features/#calendar-feed"
          />
          <v-text-field
            v-model="summary"
            :label="$t('meal-plan.calendar-feed-event-title')"
          />
          <v-textarea
            v-model="description"
            :label="$t('meal-plan.calendar-feed-event-description')"
            rows="2"
            auto-grow
            hide-details
          />
        </section>

        <!-- Manage: make a new link or turn it off -->
        <section
          v-if="canManage"
          class="mp-feed__section mp-feed__manage"
        >
          <h3 class="mp-feed__heading">
            {{ $t("meal-plan.calendar-feed-manage") }}
          </h3>
          <p class="mp-feed__muted">
            {{ $t("meal-plan.calendar-feed-reset-hint") }}
          </p>
          <div class="mp-feed__manage-actions">
            <v-btn
              variant="outlined"
              :prepend-icon="$globals.icons.refresh"
              @click="createToken"
            >
              {{ $t("meal-plan.calendar-feed-reset-link") }}
            </v-btn>
            <v-btn
              variant="tonal"
              color="error"
              :prepend-icon="$globals.icons.close"
              @click="disableFeed"
            >
              {{ $t("meal-plan.calendar-feed-turn-off") }}
            </v-btn>
          </div>
        </section>
      </template>
    </v-card-text>
  </BaseDialog>
</template>

<script setup lang="ts">
import { whenever } from "@vueuse/core";
import { useUserApi } from "~/composables/api";
import { useGlobalI18n } from "~/composables/use-global-i18n";
import { usePlanTypeOptions } from "~/composables/use-group-mealplan";
import type { PlanEntryType } from "~/lib/api/types/meal-plan";

const dialog = defineModel<boolean>({ default: false });
const urlId = useId();

// must match the feed's defaults (mealplan_ical_service.py)
const EVENT_DURATION_MINUTES = 60;
const SUMMARY_TEMPLATE = "${type}: ${title}";
const DESCRIPTION_TEMPLATE = "${note}\n\n${url}";

const api = useUserApi();
const i18n = useGlobalI18n();
const auth = useSporkAuth();
const canManage = computed(() => !!auth.user.value?.canManageHousehold);
const planTypeOptions = usePlanTypeOptions();

const loading = ref(false);
const token = ref<string | null>(null);

const selectedTypes = ref<PlanEntryType[]>(planTypeOptions.map(option => option.value));
const includeNotes = ref(true);
const times = ref<Partial<Record<PlanEntryType, string | null>>>({});
const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
const duration = ref<number | null>(EVENT_DURATION_MINUTES);
const summary = ref(SUMMARY_TEMPLATE);
const description = ref(DESCRIPTION_TEMPLATE);

const selectedOptions = computed(() => planTypeOptions.filter(option => selectedTypes.value.includes(option.value)));
const hasTimes = computed(() => selectedOptions.value.some(option => times.value[option.value]));

const feedUrl = computed(() => {
  if (!token.value) {
    return "";
  }

  const params = new URLSearchParams({ lang: i18n.locale.value });
  if (selectedTypes.value.length && selectedTypes.value.length < planTypeOptions.length) {
    selectedTypes.value.forEach(type => params.append("types", type));
  }
  if (!includeNotes.value) {
    params.set("includeNotes", "false");
  }
  for (const option of selectedOptions.value) {
    const time = times.value[option.value];
    if (time) {
      params.set(option.value, time);
    }
  }
  if (hasTimes.value && timezone) {
    params.set("tz", timezone);
  }
  if (hasTimes.value && duration.value && duration.value !== EVENT_DURATION_MINUTES) {
    params.set("duration", duration.value.toString());
  }
  // blank templates fall back to the defaults
  if (summary.value?.trim() && summary.value !== SUMMARY_TEMPLATE) {
    params.set("summary", summary.value);
  }
  if (description.value?.trim() && description.value !== DESCRIPTION_TEMPLATE) {
    params.set("description", description.value);
  }

  const query = params.toString();
  return `${window.location.origin}/api/households/mealplans/ical/${token.value}${query ? `?${query}` : ""}`;
});

async function refreshToken() {
  loading.value = true;
  const { data } = await api.mealplans.getICalToken();
  token.value = data?.mealplanIcalToken ?? null;
  loading.value = false;
}

async function createToken() {
  const { data } = await api.mealplans.createICalToken();
  if (data) {
    token.value = data.mealplanIcalToken ?? null;
  }
}

async function disableFeed() {
  const { data } = await api.mealplans.deleteICalToken();
  if (data) {
    token.value = null;
  }
}

whenever(dialog, refreshToken);
</script>

<style scoped>
.mp-feed {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.mp-feed__intro {
  font-size: 1rem;
  line-height: 1.55;
}

.mp-feed__section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.mp-feed__heading {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-title-variation);
  font-weight: 600;
  font-size: 1.1rem;
}

.mp-feed__muted {
  color: var(--sp-ink-muted);
  font-size: 0.9375rem;
  line-height: 1.5;
}

.mp-feed__warn {
  padding: 8px 12px;
  border-radius: var(--sp-radius-sm);
  background: var(--sp-warning-soft);
  color: color-mix(in srgb, var(--sp-warning) var(--sp-ink-mix), var(--sp-ink));
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1.45;
}

.mp-feed__note {
  display: flex;
  align-items: flex-start;
  gap: 6px;
}

.mp-feed__note .v-icon {
  margin-top: 3px;
}

.mp-feed__link {
  display: flex;
  align-items: stretch;
  gap: 8px;
}

.mp-feed__url {
  flex: 1 1 auto;
  min-width: 0;
  height: 44px;
  padding: 0 14px;
  border: 1px solid var(--sp-line-strong);
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  color: var(--sp-ink);
  font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  font-size: 0.875rem;
  text-overflow: ellipsis;
}

.mp-feed__url:focus-visible {
  outline: none;
  box-shadow: var(--sp-focus-ring);
}

.mp-feed :deep(.mp-feed__copy) {
  height: 44px;
  flex: none;
}

.mp-feed :deep(.mp-feed__copy .v-icon) {
  margin-inline-end: 6px;
}

.mp-feed__off {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 16px;
}

.mp-feed__off-doodle {
  flex: none;
  color: var(--sp-ink);
}

.mp-feed__manage {
  padding: 14px;
  border-radius: var(--sp-radius-md);
  border: 1px dashed var(--sp-line-strong);
}

.mp-feed__manage-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 4px;
}
</style>
