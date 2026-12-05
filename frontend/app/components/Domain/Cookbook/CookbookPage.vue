<template>
  <div>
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
      :submit-disabled="!editTarget.queryFilterString"
      can-submit
      disable-submit-on-enter
      @submit="editCookbook"
    >
      <v-card-text>
        <CookbookEditor
          v-model="editTarget"
        />
      </v-card-text>
    </BaseDialog>

    <div
      v-if="book"
      class="sp-cookbook"
    >
      <header class="sp-cookbook__head">
        <div class="sp-cookbook__titles">
          <BasePageTitle
            align="start"
            class="mt-0"
            :eyebrow="$t('cookbook.from-the-shelf')"
            :title="book.name"
          />
          <div
            v-if="book.description || book.public"
            class="sp-cookbook__about"
          >
            <SafeMarkdown
              v-if="book.description"
              :source="book.description"
              class="sp-cookbook__desc"
            />
            <span
              v-if="book.public"
              class="sp-sticker sp-sticker--foam sp-cookbook__public"
            >
              <v-icon
                :icon="$globals.icons.shareVariant"
                size="14"
              />
              {{ $t("cookbook.public") }}
            </span>
          </div>
        </div>
        <div
          v-if="headerButtons.length"
          class="sp-cookbook__actions"
        >
          <v-btn
            v-for="btn in headerButtons"
            :key="btn.event"
            variant="outlined"
            class="sp-cookbook__action"
            :prepend-icon="btn.icon"
            :loading="btn.loading"
            @click="btn.event === 'edit' ? handleEditCookbook() : downloadPdf()"
          >
            {{ btn.text }}
          </v-btn>
        </div>
      </header>

      <hr class="sp-rule-dashed sp-cookbook__rule">

      <RecipeCardSection
        :recipes="recipes"
        :query="{ cookbook: slug }"
        @sort-recipes="assignSorted"
        @replace-recipes="replaceRecipes"
        @append-recipes="appendRecipes"
        @delete="removeRecipe"
      >
        <template #empty>
          <BaseEmptyState
            doodle="book"
            :title="$t('cookbook.cookbook-is-empty')"
            :message="$t('cookbook.cookbook-is-empty-message')"
          >
            <template
              v-if="canEdit"
              #actions
            >
              <v-btn
                variant="outlined"
                class="sp-cookbook__action"
                :prepend-icon="$globals.icons.edit"
                @click="handleEditCookbook"
              >
                {{ $t("general.edit") }}
              </v-btn>
            </template>
          </BaseEmptyState>
        </template>
      </RecipeCardSection>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useLazyRecipes } from "~/composables/recipes";
import RecipeCardSection from "@/components/Domain/Recipe/RecipeCardSection.vue";
import { useCookbookStore } from "~/composables/store/use-cookbook-store";
import { useCookbook } from "~/composables/use-group-cookbooks";
import { useLoggedInState } from "~/composables/use-logged-in-state";
import type { CookBookOut } from "~/lib/api/types/cookbook";
import CookbookEditor from "~/components/Domain/Cookbook/CookbookEditor.vue";
import type { ButtonOption } from "~/components/global/BaseMenu.vue";
import { useDownloader } from "~/composables/api/use-downloader";
import { loader } from "~/composables/use-toast";
import { useUserApi } from "~/composables/api";

const auth = useSporkAuth();
const { isOwnGroup } = useLoggedInState();

const route = useRoute();
const groupSlug = computed(() => route.params.groupSlug as string || auth.user.value?.groupSlug || "");

const { recipes, appendRecipes, assignSorted, removeRecipe, replaceRecipes } = useLazyRecipes(isOwnGroup.value ? null : groupSlug.value);
const slug = route.params.slug as string;
const { getOne } = useCookbook(isOwnGroup.value ? null : groupSlug.value);
const { actions } = useCookbookStore();
const router = useRouter();

const book = getOne(slug);

const isOwnHousehold = computed(() => {
  if (!(auth.user.value && book.value?.householdId)) {
    return false;
  }

  return auth.user.value.householdId === book.value.householdId;
});
const canEdit = computed(() => isOwnGroup.value && isOwnHousehold.value);

const api = useUserApi();
const download = useDownloader();
const i18n = useI18n();
const { $globals } = useNuxtApp();

const downloadingPdf = ref(false);

const headerButtons = computed<ButtonOption[]>(() => [
  ...(isOwnGroup.value
    ? [{
        icon: $globals.icons.download,
        text: downloadingPdf.value ? i18n.t("recipe.preparing-pdf") : i18n.t("recipe.download-pdf"),
        event: "download-pdf",
        loading: downloadingPdf.value,
      }]
    : []),
  ...(canEdit.value ? [{ icon: $globals.icons.edit, text: i18n.t("general.edit"), event: "edit" }] : []),
]);

async function downloadPdf() {
  if (!book.value || downloadingPdf.value) {
    return;
  }
  downloadingPdf.value = true;
  // A big cookbook takes a while to render, and the browser shows nothing until the file arrives.
  loader.info(i18n.t("recipe.preparing-pdf"));
  try {
    await download(api.cookbooks.getPdfUrl(book.value.id), `${book.value.slug}.pdf`);
  }
  finally {
    downloadingPdf.value = false;
    loader.close();
  }
}

const dialogStates = reactive({
  edit: false,
});

const editTarget = ref<CookBookOut | null>(null);
function handleEditCookbook() {
  dialogStates.edit = true;
  editTarget.value = book.value;
}

async function editCookbook() {
  if (!editTarget.value) {
    return;
  }
  const response = await actions.updateOne(editTarget.value);

  if (response?.slug && book.value?.slug !== response?.slug) {
    // if name changed, redirect to new slug
    router.push(`/g/${route.params.groupSlug}/cookbooks/${response?.slug}`);
  }
  else {
    // otherwise reload the page, since the recipe criteria changed
    router.go(0);
  }
  dialogStates.edit = false;
  editTarget.value = null;
}

useSeoMeta({
  title: book?.value?.name || "Cookbook",
});
</script>

<style scoped>
.sp-cookbook {
  max-width: var(--sp-content-max);
  margin: 0 auto;
  padding: 16px var(--sp-gutter) 48px;
}

@media (min-width: 960px) {
  .sp-cookbook {
    padding: 16px 32px 64px;
  }
}

.sp-cookbook__head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px 24px;
}

.sp-cookbook__titles {
  min-width: 0;
  flex: 1 1 320px;
}

.sp-cookbook__about {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 14px;
  margin-top: 12px;
}

.sp-cookbook__desc {
  color: var(--sp-ink-muted);
  font-size: 1.0625rem;
  line-height: 1.5;
  max-width: 60ch;
}

.sp-cookbook__desc :deep(p) {
  margin: 0;
}

.sp-cookbook__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 4px;
}

.sp-cookbook__action.v-btn {
  height: 42px;
  color: var(--sp-ink);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line-strong);
  box-shadow: var(--sp-shadow-xs);
}

.sp-cookbook__action.v-btn :deep(.v-btn__prepend .v-icon) {
  color: var(--sp-ink-muted);
}

.sp-cookbook__rule {
  margin: 22px 0 18px;
}
</style>
