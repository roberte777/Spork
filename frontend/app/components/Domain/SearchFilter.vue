<template>
  <div>
    <v-menu
      v-model="state.menu"
      location="bottom"
      scroll-strategy="reposition"
      :close-on-content-click="false"
    >
      <template #activator="{ props: menuProps }">
        <v-badge
          v-memo="[selectedCount, primary]"
          :model-value="selectedCount > 0"
          size="small"
          :color="primary ? 'secondary' : 'primary'"
          :content="selectedCount"
        >
          <v-btn
            :color="primary ? 'primary' : undefined"
            :variant="primary ? 'flat' : 'outlined'"
            class="sp-search-filter__btn"
            :class="{ 'sp-search-filter__btn--quiet': !primary }"
            v-bind="menuProps"
          >
            <slot />
          </v-btn>
        </v-badge>
      </template>
      <v-card
        width="400"
        max-width="calc(100vw - 32px)"
      >
        <v-card-text>
          <v-text-field
            v-model="searchInput"
            v-memo="[searchInput]"
            class="mb-2"
            hide-details
            density="comfortable"
            :variant="'underlined'"
            :label="$t('search.search')"
            clearable
          />
          <div />
          <div class="d-flex flex-wrap py-4 px-1 align-center">
            <v-spacer />
            <v-btn
              size="small"
              variant="text"
              class="my-1"
              :prepend-icon="$globals.icons.close"
              @click="clearSelection"
            >
              {{ $t("search.clear-selection") }}
            </v-btn>
          </div>
          <v-card
            v-if="filtered.length > 0"
            flat
            variant="text"
          >
            <v-row class="mt-1">
              <v-virtual-scroll
                :items="filtered"
                height="300"
              >
                <template #default="{ item }">
                  <v-list-item
                    :key="`checkbox-${item.id}`"
                    v-memo="[item.id, item.name, selectedIds.has(item.id)]"
                    :value="item"
                    :title="item.name"
                  >
                    <template #prepend>
                      <v-list-item-action start>
                        <v-checkbox-btn
                          v-model="selected"
                          :value="item"
                          color="primary"
                        />
                      </v-list-item-action>
                    </template>
                  </v-list-item>
                  <v-divider />
                </template>
              </v-virtual-scroll>
            </v-row>
          </v-card>
          <div v-else>
            <v-alert
              type="info"
              :text="$t('search.no-results')"
              class="mb-0"
            />
          </div>
        </v-card-text>
      </v-card>
    </v-menu>
  </div>
</template>

<script setup lang="ts">
import type { ISearchableItem } from "~/composables/use-search";
import { useSearch } from "~/composables/use-search";

const props = defineProps({
  items: {
    type: Array as () => ISearchableItem[],
    required: true,
  },
  /** The page's main action: a rose button instead of a quiet one */
  primary: {
    type: Boolean,
    default: false,
  },
});

const modelValue = defineModel<ISearchableItem[]>();

const state = reactive({
  menu: false,
});

// Use the search composable
const { search: searchInput, filtered } = useSearch(computed(() => props.items));

const selected = computed<ISearchableItem[]>({
  get: () => modelValue.value ?? [],
  set: (value: ISearchableItem[]) => {
    modelValue.value = value;
  },
});

const selectedCount = computed(() => selected.value.length);
const selectedIds = computed(() => new Set(selected.value.map(item => item.id)));

function clearSelection() {
  selected.value = [];
  searchInput.value = "";
}
</script>

<style scoped>
.sp-search-filter__btn.v-btn {
  height: 44px;
  padding-inline: 18px;
}

.sp-search-filter__btn--quiet.v-btn {
  color: var(--sp-ink);
  background: var(--sp-surface);
  border: 1px solid var(--sp-line-strong);
  box-shadow: var(--sp-shadow-xs);
}

.sp-search-filter__btn--quiet.v-btn :deep(.v-icon) {
  color: var(--sp-ink-muted);
}
</style>
