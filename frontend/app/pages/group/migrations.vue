<template>
  <v-container class="sp-migrate">
    <SettingsPageHeader
      :eyebrow="$t('migration.eyebrow')"
      :title="$t('migration.recipe-data-migrations')"
      image="/svgs/manage-data-migrations.svg"
      tint="lavender"
    >
      {{ $t('migration.recipe-data-migrations-explanation') }}
    </SettingsPageHeader>

    <SettingsSection
      :icon="$globals.icons.import"
      tint="lavender"
      :title="$t('migration.new-migration')"
      :description="$t('migration.new-migration-description')"
    >
      <v-progress-linear
        v-if="state.loading"
        indeterminate
        color="primary"
        class="mb-3"
      />
      <ol class="sp-migrate__steps">
        <li class="sp-migrate__step">
          <span class="sp-migrate__num">1</span>
          <div class="sp-migrate__step-body">
            <v-select
              v-model="state.migrationType"
              :items="items"
              item-title="text"
              item-value="value"
              :label="$t('migration.choose-migration-type')"
              hide-details
              class="sp-migrate__type"
            />
            <div
              v-if="content"
              class="sp-migrate__about"
            >
              <p>{{ content.text }}</p>
              <v-treeview
                v-if="content.tree && Array.isArray(content.tree)"
                :key="state.migrationType"
                density="compact"
                :items="content.tree"
                class="sp-migrate__tree"
              >
                <template #prepend="{ item }">
                  <v-icon size="18">
                    {{ item.icon }}
                  </v-icon>
                </template>
              </v-treeview>
            </div>
          </div>
        </li>
        <li class="sp-migrate__step">
          <span class="sp-migrate__num">2</span>
          <div class="sp-migrate__step-body">
            <p class="sp-migrate__label">
              {{ $t('general.upload-file') }}
            </p>
            <div class="sp-migrate__file">
              <AppButtonUpload
                :accept="content.acceptedFileType || '.zip'"
                :post="false"
                file-name="file"
                @uploaded="setFileObject"
              >
                <template #default="{ isSelecting, onButtonClick }">
                  <v-btn
                    variant="outlined"
                    :loading="isSelecting"
                    :prepend-icon="$globals.icons.upload"
                    @click="onButtonClick"
                  >
                    {{ $t('settings.backup.choose-a-file') }}
                  </v-btn>
                </template>
              </AppButtonUpload>
              <span
                class="sp-migrate__filename"
                :class="{ 'sp-migrate__filename--set': state.fileObject.name }"
              >
                <v-icon
                  size="18"
                  :icon="state.fileObject.name ? $globals.icons.zip : $globals.icons.file"
                />
                {{ state.fileObject.name || $t('migration.no-file-selected') }}
              </span>
            </div>
            <v-checkbox
              v-model="state.addMigrationTag"
              hide-details
              class="mt-2"
            >
              <template #label>
                <i18n-t
                  keypath="migration.tag-all-recipes"
                  tag="span"
                >
                  <template #tag-name>
                    <b class="mx-1"> {{ state.migrationType }} </b>
                  </template>
                </i18n-t>
              </template>
            </v-checkbox>
          </div>
        </li>
      </ol>
      <template #actions>
        <v-btn
          color="primary"
          variant="flat"
          :disabled="!state.fileObject.name"
          :loading="state.loading"
          :prepend-icon="$globals.icons.import"
          @click="startMigration"
        >
          {{ $t("migration.start-migration") }}
        </v-btn>
      </template>
    </SettingsSection>

    <SettingsSection
      :icon="$globals.icons.timelineText"
      tint="foam"
      :title="$t('migration.previous-migrations')"
      :description="$t('migration.previous-migrations-description')"
    >
      <ReportTable
        :items="state.reports"
        @delete="deleteReport"
      />
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import type { ReportSummary } from "~/lib/api/types/reports";
import type { MenuItem } from "~/components/global/BaseOverflowButton.vue";
import { useUserApi } from "~/composables/api";
import type { SupportedMigrations } from "~/lib/api/types/group";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";

interface TreeNode {
  id?: number;
  icon: string;
  title: string;
  children?: TreeNode[];
}

interface MigrationContent {
  text: string;
  acceptedFileType: string;
  tree: TreeNode[] | false;
}

const MIGRATIONS = {
  mealie: "mealie_alpha",
  chowdown: "chowdown",
  copymethat: "copymethat",
  myrecipebox: "myrecipebox",
  nextcloud: "nextcloud",
  paprika: "paprika",
  plantoeat: "plantoeat",
  recipekeeper: "recipekeeper",
  tandoor: "tandoor",
  cookn: "cookn",
};

definePageMeta({
  middleware: ["auth", "advanced-only"],
});

const i18n = useI18n();
const { $globals } = useNuxtApp();

useSeoMeta({
  title: i18n.t("settings.migrations"),
});

const api = useUserApi();

const state = reactive({
  addMigrationTag: false,
  loading: false,
  treeState: true,
  migrationType: MIGRATIONS.mealie as SupportedMigrations,
  fileObject: {} as File,
  reports: [] as ReportSummary[],
});

const items: MenuItem[] = [
  {
    text: i18n.t("migration.mealie-pre-v1.title"),
    value: MIGRATIONS.mealie,
    divider: true,
  },
  {
    text: i18n.t("migration.chowdown.title"),
    value: MIGRATIONS.chowdown,
  },
  {
    text: i18n.t("migration.copymethat.title"),
    value: MIGRATIONS.copymethat,
  },
  {
    text: i18n.t("migration.myrecipebox.title"),
    value: MIGRATIONS.myrecipebox,
  },
  {
    text: i18n.t("migration.nextcloud.title"),
    value: MIGRATIONS.nextcloud,
  },
  {
    text: i18n.t("migration.paprika.title"),
    value: MIGRATIONS.paprika,
  },
  {
    text: i18n.t("migration.plantoeat.title"),
    value: MIGRATIONS.plantoeat,
  },
  {
    text: i18n.t("migration.recipekeeper.title"),
    value: MIGRATIONS.recipekeeper,
  },
  {
    text: i18n.t("migration.tandoor.title"),
    value: MIGRATIONS.tandoor,
  },
  {
    text: i18n.t("migration.cookn.title"),
    value: MIGRATIONS.cookn,
  },
];
const _content: Record<string, MigrationContent> = {
  [MIGRATIONS.mealie]: {
    text: i18n.t("migration.mealie-pre-v1.description-long"),
    acceptedFileType: ".zip",
    tree: [
      {
        icon: $globals.icons.zip,
        title: "mealie.zip",
        children: [
          {
            title: "recipes",
            icon: $globals.icons.folderOutline,
            children: [
              {
                title: "recipe-name",
                icon: $globals.icons.folderOutline,
                children: [
                  { title: "recipe-name.json", icon: $globals.icons.codeJson },
                  {
                    title: "images",
                    icon: $globals.icons.folderOutline,
                    children: [
                      { title: "original.webp", icon: $globals.icons.codeJson },
                      { title: "full.jpg", icon: $globals.icons.fileImage },
                      { title: "thumb.jpg", icon: $globals.icons.fileImage },
                    ],
                  },
                ],
              },
              {
                title: "recipe-name-1",
                icon: $globals.icons.folderOutline,
                children: [
                  { title: "recipe-name-1.json", icon: $globals.icons.codeJson },
                  {
                    title: "images",
                    icon: $globals.icons.folderOutline,
                    children: [
                      { title: "original.webp", icon: $globals.icons.codeJson },
                      { title: "full.jpg", icon: $globals.icons.fileImage },
                      { title: "thumb.jpg", icon: $globals.icons.fileImage },
                    ],
                  },
                ],
              },
            ],
          },
        ],
      },
    ],
  },
  [MIGRATIONS.chowdown]: {
    text: i18n.t("migration.chowdown.description-long"),
    acceptedFileType: ".zip",
    tree: [
      {
        icon: $globals.icons.zip,
        title: "chowdown-gh-pages.zip",
        children: [
          {
            title: "chowdown-gh-pages",
            icon: $globals.icons.folderOutline,
            children: [
              {
                title: "_recipes",
                icon: $globals.icons.folderOutline,
                children: [
                  { title: "recipe-one.md", icon: $globals.icons.codeJson },
                  { title: "recipe-two.md", icon: $globals.icons.codeJson },
                ],
              },
              {
                title: "images",
                icon: $globals.icons.folderOutline,
                children: [
                  { title: "recipe-one.jpg", icon: $globals.icons.fileImage },
                  { title: "recipe-two.jpg", icon: $globals.icons.fileImage },
                ],
              },
            ],
          },
        ],
      },
    ],
  },
  [MIGRATIONS.copymethat]: {
    text: i18n.t("migration.copymethat.description-long"),
    acceptedFileType: ".zip",
    tree: [
      {
        icon: $globals.icons.zip,
        title: "Copy_Me_That_20230306.zip",
        children: [
          {
            title: "images",
            icon: $globals.icons.folderOutline,
            children: [
              { title: "recipe_1_an5zy.jpg", icon: $globals.icons.fileImage },
              { title: "recipe_2_82el8.jpg", icon: $globals.icons.fileImage },
              { title: "recipe_3_j75qg.jpg", icon: $globals.icons.fileImage },
            ],
          },
          { title: "recipes.html", icon: $globals.icons.codeJson },
        ],
      },
    ],
  },
  [MIGRATIONS.myrecipebox]: {
    text: i18n.t("migration.myrecipebox.description-long"),
    acceptedFileType: ".csv",
    tree: false,
  },
  [MIGRATIONS.nextcloud]: {
    text: i18n.t("migration.nextcloud.description-long"),
    acceptedFileType: ".zip",
    tree: [
      {
        icon: $globals.icons.zip,
        title: "nextcloud.zip",
        children: [
          {
            title: i18n.t("migration.recipe-1"),
            icon: $globals.icons.folderOutline,
            children: [
              { title: "recipe.json", icon: $globals.icons.codeJson },
              { title: "full.jpg", icon: $globals.icons.fileImage },
              { title: "thumb.jpg", icon: $globals.icons.fileImage },
            ],
          },
          {
            title: i18n.t("migration.recipe-2"),
            icon: $globals.icons.folderOutline,
            children: [
              { title: "recipe.json", icon: $globals.icons.codeJson },
              { title: "full.jpg", icon: $globals.icons.fileImage },
              { title: "thumb.jpg", icon: $globals.icons.fileImage },
            ],
          },
        ],
      },
    ],
  },
  [MIGRATIONS.paprika]: {
    text: i18n.t("migration.paprika.description-long"),
    acceptedFileType: ".zip",
    tree: false,
  },
  [MIGRATIONS.plantoeat]: {
    text: i18n.t("migration.plantoeat.description-long"),
    acceptedFileType: ".zip,.csv,.txt",
    tree: false,
  },
  [MIGRATIONS.recipekeeper]: {
    text: i18n.t("migration.recipekeeper.description-long"),
    acceptedFileType: ".zip",
    tree: [
      {
        icon: $globals.icons.zip,
        title: "recipekeeperhtml.zip",
        children: [
          { title: "recipes.html", icon: $globals.icons.codeJson },
          {
            title: "images", icon: $globals.icons.folderOutline,
            children: [
              { title: "image1.jpg", icon: $globals.icons.fileImage },
              { title: "image2.jpg", icon: $globals.icons.fileImage },
            ],
          },
        ],
      },
    ],
  },
  [MIGRATIONS.tandoor]: {
    text: i18n.t("migration.tandoor.description-long"),
    acceptedFileType: ".zip",
    tree: [
      {
        icon: $globals.icons.zip,
        title: "tandoor_default_export_full_2023-06-29.zip",
        children: [
          {
            title: "1.zip",
            icon: $globals.icons.zip,
            children: [
              { title: "image.jpeg", icon: $globals.icons.fileImage },
              { title: "recipe.json", icon: $globals.icons.codeJson },
            ],
          },
          {
            title: "2.zip",
            icon: $globals.icons.zip,
            children: [
              { title: "image.jpeg", icon: $globals.icons.fileImage },
              { title: "recipe.json", icon: $globals.icons.codeJson },
            ],
          },
          {
            title: "3.zip",
            icon: $globals.icons.zip,
            children: [
              { title: "image.jpeg", icon: $globals.icons.fileImage },
              { title: "recipe.json", icon: $globals.icons.codeJson },
            ],
          },
        ],
      },
    ],
  },
  [MIGRATIONS.cookn]: {
    text: i18n.t("migration.cookn.description-long"),
    acceptedFileType: ".zip",
    tree: [
      {
        icon: $globals.icons.zip,
        title: "cookn.zip",
        children: [
          { title: "temp_brand.dsv", icon: $globals.icons.codeJson },
          { title: "temp_chapter_desc.dsv", icon: $globals.icons.codeJson },
          { title: "temp_chapter.dsv", icon: $globals.icons.codeJson },
          { title: "temp_cookBook_desc.dsv", icon: $globals.icons.codeJson },
          { title: "temp_cookBook.dsv", icon: $globals.icons.codeJson },
          { title: "temp_food_brand.dsv", icon: $globals.icons.codeJson },
          { title: "temp_food_group.dsv", icon: $globals.icons.codeJson },
          { title: "temp_food.dsv", icon: $globals.icons.codeJson },
          { title: "temp_ingredient.dsv", icon: $globals.icons.codeJson },
          { title: "temp_media.dsv", icon: $globals.icons.codeJson },
          { title: "temp_nutrient.dsv", icon: $globals.icons.codeJson },
          { title: "temp_recipe_desc.dsv", icon: $globals.icons.codeJson },
          { title: "temp_recipe.dsv", icon: $globals.icons.codeJson },
          { title: "temp_unit_equivalent.dsv", icon: $globals.icons.codeJson },
          { title: "temp_unit.dsv", icon: $globals.icons.codeJson },
          { title: "images", icon: $globals.icons.fileImage },
        ],
      },
    ],
  },
};

function addIdToNode(counter: number, node: TreeNode): number {
  node.id = counter;
  counter += 1;
  if (node.children) {
    node.children.forEach((child: TreeNode) => {
      counter = addIdToNode(counter, child);
    });
  }
  return counter;
}

for (const key in _content) {
  const migration = _content[key];
  if (migration.tree && Array.isArray(migration.tree)) {
    let counter = 1;
    migration.tree.forEach((node: TreeNode) => {
      counter = addIdToNode(counter, node);
    });
  }
}

console.log(_content);

function setFileObject(fileObject: File) {
  state.fileObject = fileObject;
}

async function startMigration() {
  state.loading = true;
  const payload = {
    addMigrationTag: state.addMigrationTag,
    migrationType: state.migrationType,
    archive: state.fileObject,
  };

  const { data } = await api.groupMigration.startMigration(payload);

  state.loading = false;

  if (data) {
    state.reports.unshift(data);
  }
}

async function getMigrationReports() {
  const { data } = await api.groupReports.getAll("migration");

  if (data) {
    state.reports = data;
  }
}

async function deleteReport(id: string) {
  await api.groupReports.deleteOne(id);
  getMigrationReports();
}

onMounted(() => {
  getMigrationReports();
});

const content = computed(() => {
  const data = _content[state.migrationType];

  if (data) {
    return data;
  }
  else {
    return {
      text: "",
      acceptedFileType: ".zip",
      tree: false,
    };
  }
});
</script>

<style scoped>
.sp-migrate {
  max-width: 920px;
  padding-bottom: 40px;
}

.sp-migrate__steps {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.sp-migrate__step {
  display: flex;
  gap: 14px;
}

.sp-migrate__num {
  flex: none;
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  margin-top: 12px;
  border-radius: 50%;
  background: var(--sp-info-soft);
  color: color-mix(in srgb, var(--sp-info) var(--sp-ink-mix), var(--sp-ink));
  font-weight: 800;
  font-size: 0.875rem;
}

.sp-migrate__step-body {
  flex: 1 1 auto;
  min-width: 0;
}

.sp-migrate__type {
  max-width: 420px;
}

.sp-migrate__about {
  margin-top: 12px;
  padding: 14px 16px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
  font-size: 0.9375rem;
  line-height: 1.55;
}

.sp-migrate__tree {
  margin-top: 10px;
  background: transparent;
  font-family: ui-monospace, "SF Mono", "Cascadia Code", Menlo, Consolas, monospace;
  font-size: 0.875rem;
}

.sp-migrate__label {
  margin-top: 14px;
  font-weight: 800;
}

.sp-migrate__file {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 14px;
  margin-top: 8px;
}

.sp-migrate__filename {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--sp-ink-muted);
  overflow-wrap: anywhere;
}

.sp-migrate__filename--set {
  color: var(--sp-ink);
  font-weight: 700;
}
</style>
