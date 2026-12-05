<template>
  <div>
    <!-- Create Dialog -->
    <BaseDialog
      v-if="createTarget"
      v-model="dialogStates.create"
      width="100%"
      max-width="1100px"
      :icon="$globals.icons.pages"
      :title="$t('cookbook.create-a-cookbook')"
      :submit-icon="$globals.icons.save"
      :submit-text="$t('general.save')"
      :submit-disabled="!createTarget.name?.trim() || !createTarget.queryFilterString"
      can-submit
      disable-submit-on-enter
      @submit="actions.updateOne(createTarget)"
      @cancel="deleteCreateTarget()"
    >
      <v-card-text>
        <CookbookEditor :key="createTargetKey" v-model="createTarget" />
      </v-card-text>
    </BaseDialog>

    <!-- Edit Dialog -->
    <BaseDialog
      v-if="editTarget"
      v-model="dialogStates.edit"
      width="100%"
      max-width="1100px"
      :icon="$globals.icons.pages"
      :title="$t('general.edit')"
      :submit-icon="$globals.icons.save"
      :submit-text="$t('general.save')"
      :submit-disabled="!editTarget.name?.trim() || !editTarget.queryFilterString"
      can-submit
      can-delete
      @submit="actions.updateOne(editTarget)"
      @delete="deleteEventHandler(editTarget)"
    >
      <v-card-text>
        <CookbookEditor v-model="editTarget" />
      </v-card-text>
    </BaseDialog>

    <!-- Delete Dialog -->
    <BaseDialog
      v-model="dialogStates.delete"
      bottom-sheet
      :title="$t('general.delete-with-name', { name: $t('cookbook.cookbook') })"
      :icon="$globals.icons.alertCircle"
      color="error"
      can-confirm
      @confirm="deleteCookbook()"
    >
      <v-card-text>
        <p>{{ $t("general.confirm-delete-generic-with-name", { name: $t("cookbook.cookbook") }) }}</p>
        <p v-if="deleteTarget" class="mt-4 ml-4">
          {{ deleteTarget.name }}
        </p>
      </v-card-text>
    </BaseDialog>

    <!-- Cookbook Page -->
    <div class="sp-shelf-page">
      <div class="sp-shelf-page__head">
        <BasePageTitle
          align="start"
          class="mt-0"
          :eyebrow="$t('cookbook.on-the-shelf')"
          :title="$t('cookbook.cookbooks')"
        >
          {{ $t("cookbook.shelf-description") }}
        </BasePageTitle>
        <BaseButton
          create
          class="sp-shelf-page__create"
          @click="createCookbook"
        >
          {{ $t("cookbook.new-cookbook") }}
        </BaseButton>
      </div>

      <!-- Cookbook List -->
      <VueDraggable
        v-if="myCookbooks.length"
        v-model="myCookbooks"
        handle=".handle"
        :delay="250"
        :delay-on-touch-only="true"
        class="sp-shelf"
        @end="updateAll(myCookbooks)"
      >
        <article
          v-for="(cookbook, i) in myCookbooks"
          :key="cookbook.id"
          class="sp-book sp-stagger-item"
          :class="`sp-book--${bookTint(cookbook.name)}`"
          :style="{ '--i': i }"
        >
          <span
            class="sp-book__spine"
            aria-hidden="true"
          />
          <div class="sp-book__cover">
            <div class="sp-book__label">
              <h3 class="sp-book__title">
                <NuxtLink
                  :to="`/g/${groupSlug}/cookbooks/${cookbook.slug}`"
                  class="sp-book__link"
                >
                  {{ cookbook.name }}
                </NuxtLink>
              </h3>
              <p
                v-if="cookbook.description"
                class="sp-book__desc"
              >
                {{ cookbook.description }}
              </p>
            </div>
            <div class="sp-book__foot">
              <span
                v-if="cookbook.public"
                class="sp-sticker sp-sticker--foam sp-book__public"
              >
                <v-icon
                  :icon="$globals.icons.shareVariant"
                  size="14"
                />
                {{ $t("cookbook.public") }}
              </span>
              <v-spacer />
              <v-btn
                icon
                variant="text"
                class="sp-book__btn"
                :aria-label="$t('cookbook.edit-cookbook-name', { name: cookbook.name })"
                @click="editEventHandler(cookbook)"
              >
                <v-icon :icon="$globals.icons.edit" />
              </v-btn>
              <v-btn
                icon
                variant="text"
                class="sp-book__btn handle"
                :aria-label="$t('cookbook.drag-to-reorder')"
              >
                <v-icon :icon="$globals.icons.arrowUpDown" />
              </v-btn>
            </div>
          </div>
        </article>
      </VueDraggable>

      <BaseEmptyState
        v-else
        doodle="book"
        :title="$t('cookbook.no-cookbooks-yet')"
        :message="$t('cookbook.no-cookbooks-yet-message')"
      >
        <template #actions>
          <BaseButton
            create
            @click="createCookbook"
          >
            {{ $t("cookbook.new-cookbook") }}
          </BaseButton>
        </template>
      </BaseEmptyState>

      <div class="sp-shelf-page__pref sp-inset">
        <v-switch
          v-model="cookbookPreferences.hideOtherHouseholds"
          color="primary"
          inset
          hide-details
          density="comfortable"
        >
          <template #label>
            <span class="sp-shelf-page__pref-text">
              <span class="sp-shelf-page__pref-title">{{ $t("cookbook.hide-cookbooks-from-other-households") }}</span>
              <span class="sp-shelf-page__pref-hint">{{ $t("cookbook.hide-cookbooks-from-other-households-description") }}</span>
            </span>
          </template>
        </v-switch>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { VueDraggable } from "vue-draggable-plus";
import { useCookbookStore } from "~/composables/store/use-cookbook-store";
import { useHouseholdSelf } from "@/composables/use-households";
import CookbookEditor from "~/components/Domain/Cookbook/CookbookEditor.vue";
import type { CookBookCreate, CookBookOut } from "~/lib/api/types/cookbook";
import { useCookbookPreferences } from "~/composables/use-users/preferences";
import { stickerTint } from "~/lib/recipe/sticker-tint";

definePageMeta({
  middleware: ["auth", "group-only"],
});

const dialogStates = reactive({
  create: false,
  edit: false,
  delete: false,
});

const i18n = useI18n();

// Set page title
useSeoMeta({
  title: i18n.t("cookbook.cookbooks"),
});

const auth = useSporkAuth();
const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");
const { store: allCookbooks, actions, updateAll } = useCookbookStore();

/** Each cookbook gets its own cloth colour, picked from its name so it stays the same */
function bookTint(name: string) {
  return stickerTint(name);
}

// Make a local reactive copy of myCookbooks
const myCookbooks = ref<CookBookOut[]>([]);
watch(
  allCookbooks,
  (cookbooks) => {
    myCookbooks.value
      = cookbooks?.filter(
        cookbook => cookbook.householdId === auth.user.value?.householdId,
      ).sort((a, b) => a.position > b.position) ?? [];
  },
  { immediate: true },
);

const { household } = useHouseholdSelf();
const cookbookPreferences = useCookbookPreferences();

// create
const createTargetKey = ref(0);
const createTarget = ref<CookBookOut | null>(null);
async function createCookbook() {
  const name = i18n.t("cookbook.household-cookbook-name", [
    household.value?.name || "",
    String((myCookbooks.value?.length ?? 0) + 1),
  ]) as string;

  const data = { name } as CookBookCreate;
  await actions.createOne(data).then((cookbook) => {
    if (!cookbook) {
      return;
    }

    myCookbooks.value.push(cookbook);
    createTarget.value = cookbook as CookBookOut;
    createTargetKey.value++;
  });
  dialogStates.create = true;
}

// edit
const editTarget = ref<CookBookOut | null>(null);
function editEventHandler(item: CookBookOut) {
  // edit a copy, so cancelling the dialog discards the changes
  editTarget.value = structuredClone(toRaw(item));
  dialogStates.edit = true;
}

// delete
const deleteTarget = ref<CookBookOut | null>(null);
function deleteEventHandler(item: CookBookOut) {
  deleteTarget.value = item;
  dialogStates.delete = true;
}
async function deleteCookbook() {
  if (!deleteTarget.value) {
    return;
  }
  await actions.deleteOne(deleteTarget.value.id);
  myCookbooks.value = myCookbooks.value.filter(c => c.id !== deleteTarget.value?.id);
  dialogStates.delete = false;
  deleteTarget.value = null;
}

async function deleteCreateTarget() {
  if (!createTarget.value?.id) {
    return;
  }
  await actions.deleteOne(createTarget.value.id);
  myCookbooks.value = myCookbooks.value.filter(c => c.id !== createTarget.value?.id);
  dialogStates.create = false;
  createTarget.value = null;
}
function handleUnmount() {
  if (!createTarget.value?.id || createTarget.value.queryFilterString) {
    return;
  }
  deleteCreateTarget();
}
onMounted(() => {
  window.addEventListener("beforeunload", handleUnmount);
});
onBeforeUnmount(() => {
  handleUnmount();
  window.removeEventListener("beforeunload", handleUnmount);
});
</script>

<style scoped>
.sp-shelf-page {
  max-width: 1100px;
  margin: 0 auto;
  padding: 16px var(--sp-gutter) 56px;
}

@media (min-width: 960px) {
  .sp-shelf-page {
    padding: 16px 32px 64px;
  }
}

.sp-shelf-page__head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px 24px;
  margin-bottom: 28px;
}

.sp-shelf-page__head :deep(.sp-page-title__subtitle) {
  max-width: 52ch;
}

.sp-shelf-page__create {
  margin-bottom: 6px;
}

@media (max-width: 599.98px) {
  .sp-shelf-page__create {
    width: 100%;
    height: 48px !important;
  }
}

/* The shelf: books stand in a row */
.sp-shelf {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 250px), 1fr));
  gap: 26px 22px;
}

.sp-book {
  --sp-book-cloth: var(--sp-primary-soft);
  --sp-book-spine: var(--sp-primary);
  position: relative;
  display: flex;
  min-height: 196px;
  border-radius: 8px var(--sp-radius-lg) var(--sp-radius-lg) 8px;
  background: var(--sp-book-cloth);
  box-shadow:
    inset 0 0 0 1px var(--sp-line),
    var(--sp-shadow-sm);
  transform-origin: 30% 100%;
  transition:
    transform var(--sp-dur) var(--sp-ease-out),
    box-shadow var(--sp-dur) var(--sp-ease-out);
}

.sp-book--matcha {
  --sp-book-cloth: var(--sp-secondary-soft);
  --sp-book-spine: var(--sp-secondary);
}

.sp-book--caramel {
  --sp-book-cloth: var(--sp-caramel-soft);
  --sp-book-spine: color-mix(in srgb, var(--sp-caramel) 70%, var(--sp-accent));
}

.sp-book--lavender {
  --sp-book-cloth: var(--sp-info-soft);
  --sp-book-spine: var(--sp-info);
}

@media (hover: hover) {
  .sp-book:hover {
    transform: translateY(calc(var(--sp-lift) * 1.6)) rotate(calc(var(--sp-tilt) * 3));
    box-shadow:
      inset 0 0 0 1px var(--sp-line),
      var(--sp-shadow-lg);
  }
}

.sp-book:active:not(:has(.v-btn:active)) {
  transform: scale(calc((1 + var(--sp-press-scale)) / 2));
  transition-duration: var(--sp-dur-fast);
  transition-timing-function: var(--sp-ease-pop);
}

.sp-book:has(.sp-book__link:focus-visible) {
  outline: 2.5px solid var(--sp-primary);
  outline-offset: 3px;
}

/* The spine, with a line of stitching */
.sp-book__spine {
  position: relative;
  flex: none;
  width: 22px;
  border-radius: 8px 0 0 8px;
  background: var(--sp-book-spine);
  box-shadow: inset -3px 0 0 rgba(var(--sp-shadow-rgb), 0.18);
}

.sp-book__spine::after {
  content: "";
  position: absolute;
  top: 12px;
  bottom: 12px;
  left: 9px;
  border-left: 2px dashed color-mix(in srgb, var(--sp-cream) 70%, transparent);
}

.sp-book__cover {
  display: flex;
  flex-direction: column;
  flex: 1 1 auto;
  min-width: 0;
  padding: 16px 10px 8px 16px;
}

/* A cream label stuck on the cover, like a hand-labelled notebook */
.sp-book__label {
  padding: 14px 16px 16px;
  border-radius: var(--sp-radius-sm);
  background: var(--sp-surface);
  box-shadow:
    inset 0 0 0 1px var(--sp-line),
    var(--sp-shadow-xs);
  margin-right: 6px;
  transform: rotate(-0.6deg);
}

.sp-book:nth-child(even) .sp-book__label {
  transform: rotate(0.5deg);
}

.sp-book__title {
  margin: 0;
  font-family: var(--sp-font-display);
  font-variation-settings: var(--sp-display-variation);
  font-weight: 600;
  font-size: 1.35rem;
  line-height: 1.18;
  letter-spacing: -0.015em;
  color: var(--sp-ink);
  overflow-wrap: anywhere;
}

.sp-book__link {
  color: inherit;
  text-decoration: none;
  outline: none;
}

.sp-book__link::after {
  content: "";
  position: absolute;
  inset: 0;
  z-index: 1;
  border-radius: inherit;
}

.sp-book__desc {
  margin-top: 6px;
  color: var(--sp-ink-muted);
  font-size: 0.9375rem;
  line-height: 1.45;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  overflow: hidden;
}

.sp-book__foot {
  display: flex;
  align-items: center;
  gap: 2px;
  margin-top: auto;
  padding-top: 10px;
}

.sp-book__public {
  position: relative;
  z-index: 2;
}

.sp-book__btn.v-btn {
  position: relative;
  z-index: 2;
  width: 44px;
  height: 44px;
  color: color-mix(in srgb, var(--sp-ink) 80%, transparent);
}

.sp-book__btn.handle {
  cursor: grab;
}

.sp-shelf-page__pref {
  margin-top: 36px;
  padding: 10px 18px;
}

.sp-shelf-page__pref-text {
  display: flex;
  flex-direction: column;
  padding-left: 8px;
}

.sp-shelf-page__pref-title {
  font-weight: 700;
  color: var(--sp-ink);
}

.sp-shelf-page__pref-hint {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--sp-ink-muted);
}
</style>
