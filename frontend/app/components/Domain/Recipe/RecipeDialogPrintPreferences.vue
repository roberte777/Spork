<template>
  <BaseDialog
    v-model="dialog"
    :icon="$globals.icons.printerSettings"
    :title="$t('general.print-preferences')"
    :cancel-text="$t('general.done')"
    width="70%"
    max-width="816px"
  >
    <div class="rp-printprefs">
      <section class="rp-printprefs__group">
        <h3 class="rp-printprefs__label">
          {{ $t('recipe.recipe-image') }}
        </h3>
        <v-btn-toggle
          v-model="preferences.imagePosition"
          mandatory="force"
          class="rp-printprefs__toggle"
        >
          <v-btn
            :value="ImagePosition.left"
            :prepend-icon="$globals.icons.dockLeft"
          >
            {{ $t("recipe-page.print-image-left") }}
          </v-btn>
          <v-btn
            :value="ImagePosition.right"
            :prepend-icon="$globals.icons.dockRight"
          >
            {{ $t("recipe-page.print-image-right") }}
          </v-btn>
          <v-btn
            :value="ImagePosition.hidden"
            :prepend-icon="$globals.icons.windowClose"
          >
            {{ $t("recipe-page.print-image-hidden") }}
          </v-btn>
        </v-btn-toggle>
      </section>

      <section class="rp-printprefs__group">
        <h3 class="rp-printprefs__label">
          {{ $t("recipe-page.print-include") }}
        </h3>
        <div class="rp-printprefs__switches">
          <v-switch
            v-model="preferences.showDescription"
            hide-details
            inset
            density="compact"
            color="primary"
            :label="$t('recipe.description')"
          />
          <v-switch
            v-model="preferences.showNotes"
            hide-details
            inset
            density="compact"
            color="primary"
            :label="$t('recipe.notes')"
          />
          <v-switch
            v-model="preferences.showNutrition"
            hide-details
            inset
            density="compact"
            color="primary"
            :label="$t('recipe.nutrition')"
          />
          <v-switch
            v-model="preferences.expandChildRecipes"
            hide-details
            inset
            density="compact"
            color="primary"
            :label="$t('recipe.include-linked-recipe-ingredients')"
          />
          <v-switch
            v-model="preferences.showLinkedIngredients"
            hide-details
            inset
            density="compact"
            color="primary"
            :label="$t('recipe.linked-ingredients')"
          />
          <v-switch
            v-model="preferences.showSubstitutions"
            hide-details
            inset
            density="compact"
            color="primary"
            :label="$t('recipe.substitutions')"
          />
        </div>
      </section>

      <section class="rp-printprefs__group">
        <h3 class="rp-printprefs__label">
          {{ $t("recipe-page.print-preview") }}
        </h3>
        <div class="rp-printprefs__preview print-preview">
          <RecipePrintView :recipe="recipe" />
        </div>
      </section>
    </div>
  </BaseDialog>
</template>

<script setup lang="ts">
import type { RecipeOut } from "~/lib/api/types/recipe";
import { ImagePosition, useUserPrintPreferences } from "~/composables/use-users/preferences";
import RecipePrintView from "~/components/Domain/Recipe/RecipePrintView.vue";

interface Props {
  recipe?: RecipeOut;
}
withDefaults(defineProps<Props>(), {
  recipe: undefined,
});

const dialog = defineModel<boolean>({ default: false });
const preferences = useUserPrintPreferences();
</script>

<style scoped>
.rp-printprefs {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 4px 24px 12px;
}

.rp-printprefs__label {
  margin: 0 0 8px;
  font-family: var(--sp-font-body);
  font-weight: 800;
  font-size: 0.9375rem;
  color: var(--sp-ink-muted);
}

.rp-printprefs__toggle {
  flex-wrap: wrap;
  max-width: 100%;
}

.rp-printprefs__switches {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 240px), 1fr));
  gap: 0 20px;
}

/* The preview is the paper: plain white, like the printout */
.rp-printprefs__preview {
  max-height: 40vh;
  overflow-y: auto;
  border-radius: var(--sp-radius-md);
  border: 1px solid var(--sp-line-strong);
  background: #fff;
  box-shadow: var(--sp-shadow-sm);
}

@media (max-width: 599.98px) {
  .rp-printprefs {
    padding-inline: 16px;
  }
}
</style>
