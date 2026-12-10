<template>
  <li class="gt-item sp-paper">
    <div class="gt-item__body">
      <p class="gt-item__title">
        <NuxtLink
          v-if="item.recipe?.slug"
          :to="`/g/${groupSlug}/r/${item.recipe.slug}`"
          class="gt-item__link"
        >
          {{ item.title }}
        </NuxtLink>
        <template v-else>
          {{ item.title }}
        </template>
      </p>
      <p
        v-if="item.note"
        class="gt-item__note"
      >
        {{ item.note }}
      </p>
      <p class="gt-item__meta">
        <span>
          {{ item.addedBy
            ? $t("gathering.added-by", { name: item.addedBy.fullName || item.addedBy.username })
            : $t("gathering.added-by-former-member") }}
        </span>
        <span
          v-if="duplicate"
          class="sp-sticker sp-sticker--caramel"
        >
          {{ $t("gathering.also-on-the-menu") }}
        </span>
      </p>
    </div>

    <div class="gt-item__actions">
      <v-btn
        v-if="!item.assignedUserId"
        variant="tonal"
        color="primary"
        size="small"
        class="gt-item__claim"
        @click="emit('assign', currentUserId)"
      >
        {{ $t(GATHERING_LABELS.makeIt) }}
      </v-btn>
      <v-btn
        v-else-if="item.assignedUserId === currentUserId"
        variant="text"
        size="small"
        class="gt-item__claim"
        @click="emit('assign', null)"
      >
        {{ $t(GATHERING_LABELS.unassign) }}
      </v-btn>

      <v-menu location="bottom end">
        <template #activator="{ props: menuProps }">
          <v-btn
            icon
            variant="text"
            class="gt-item__icon"
            :aria-label="$t(GATHERING_LABELS.changeWhoIsMaking)"
            v-bind="menuProps"
          >
            <v-icon :icon="$globals.icons.user" />
          </v-btn>
        </template>
        <v-list density="compact">
          <v-list-subheader>{{ $t(GATHERING_LABELS.whoIsMaking) }}</v-list-subheader>
          <v-list-item
            :active="!item.assignedUserId"
            :title="$t('gathering.nobody-yet')"
            @click="emit('assign', null)"
          />
          <v-list-item
            v-for="member in members"
            :key="member.id"
            :active="member.id === item.assignedUserId"
            :title="member.fullName || member.username"
            :subtitle="member.householdName"
            @click="emit('assign', member.id)"
          />
        </v-list>
      </v-menu>

      <template v-if="canEdit">
        <v-btn
          icon
          variant="text"
          class="gt-item__icon"
          :aria-label="$t('gathering.edit-item')"
          @click="emit('edit')"
        >
          <v-icon :icon="$globals.icons.edit" />
        </v-btn>
        <v-btn
          icon
          variant="text"
          class="gt-item__icon"
          :aria-label="$t('gathering.remove-item')"
          @click="emit('remove')"
        >
          <v-icon :icon="$globals.icons.delete" />
        </v-btn>
      </template>
    </div>
  </li>
</template>

<script setup lang="ts">
import { GATHERING_LABELS } from "~/composables/use-gatherings";
import type { GatheringAudienceMember, GatheringItemOut } from "~/lib/api/types/household";

withDefaults(defineProps<{
  item: GatheringItemOut;
  members?: GatheringAudienceMember[];
  currentUserId: string;
  groupSlug: string;
  /** The current user added it, is bringing it, or created the gathering */
  canEdit?: boolean;
  /** The same recipe is on another item of the gathering */
  duplicate?: boolean;
}>(), {
  members: () => [],
  canEdit: false,
  duplicate: false,
});

const emit = defineEmits<{
  assign: [userId: string | null];
  edit: [];
  remove: [];
}>();
</script>

<style scoped>
.gt-item {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  padding: 12px 8px 12px 16px;
  list-style: none;
}

.gt-item__body {
  flex: 1 1 220px;
  min-width: 0;
}

.gt-item__title {
  margin: 0;
  font-weight: 700;
  font-size: 1.0625rem;
  color: var(--sp-ink);
  overflow-wrap: anywhere;
}

.gt-item__link {
  color: inherit;
  text-decoration: underline;
  text-decoration-color: var(--sp-primary-soft);
  text-underline-offset: 3px;
}

.gt-item__link:hover,
.gt-item__link:focus-visible {
  text-decoration-color: var(--sp-primary);
}

.gt-item__note {
  margin: 2px 0 0;
  color: var(--sp-ink);
  font-size: 0.9375rem;
}

.gt-item__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
  margin: 4px 0 0;
  font-size: 0.8125rem;
  color: var(--sp-ink-muted);
}

.gt-item__actions {
  display: flex;
  align-items: center;
  gap: 2px;
  margin-left: auto;
}

.gt-item__claim.v-btn {
  min-height: 44px;
}

.gt-item__icon.v-btn {
  width: 44px;
  height: 44px;
}
</style>
