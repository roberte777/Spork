<template>
  <v-container class="sp-members">
    <SettingsPageHeader
      :eyebrow="$t('household.members-eyebrow')"
      :title="$t('group.manage-members')"
      image="/svgs/manage-members.svg"
      tint="caramel"
    >
      {{ $t('household.members-page-description') }}
      <template #actions>
        <v-btn
          variant="text"
          color="primary"
          class="ml-n3"
          :prepend-icon="$globals.icons.user"
          to="/user/profile/edit"
        >
          {{ $t('group.looking-to-update-your-profile') }}
        </v-btn>
      </template>
    </SettingsPageHeader>

    <SettingsSection
      :icon="$globals.icons.group"
      tint="caramel"
      :title="$t('profile.members')"
      :description="$t('household.members-section-description')"
    >
      <template #aside>
        <span class="sp-sticker sp-sticker--foam">
          {{ $t('household.member-count', { count: members.length }, members.length) }}
        </span>
      </template>

      <!-- What each permission means: always shown on wide screens, one tap away on phones -->
      <button
        type="button"
        class="sp-perm-toggle"
        :aria-expanded="legendOpen"
        aria-controls="sp-perm-legend"
        @click="legendOpen = !legendOpen"
      >
        <v-icon
          size="18"
          :icon="$globals.icons.informationOutline"
        />
        {{ $t('household.what-permissions-mean') }}
        <v-icon
          size="18"
          class="sp-perm-toggle__chevron"
          :class="{ 'sp-perm-toggle__chevron--open': legendOpen }"
          :icon="$globals.icons.chevronDown"
        />
      </button>
      <dl
        id="sp-perm-legend"
        class="sp-perm-legend"
        :class="{ 'sp-perm-legend--open': legendOpen }"
      >
        <div
          v-for="perm in permissions"
          :key="perm.key"
          class="sp-perm-legend__item"
        >
          <dt>
            <span
              class="sp-icon-tile sp-perm-legend__icon"
              :class="`sp-icon-tile--${perm.tint}`"
            >
              <v-icon
                :icon="perm.icon"
                size="16"
              />
            </span>
            {{ perm.title }}
          </dt>
          <dd>{{ perm.hint }}</dd>
        </div>
      </dl>

      <div
        class="sp-member-grid"
        role="table"
        :aria-label="$t('profile.members')"
      >
        <div
          class="sp-member-grid__head"
          role="row"
        >
          <span role="columnheader">{{ $t('household.member') }}</span>
          <span
            v-for="perm in permissions"
            :key="perm.key"
            role="columnheader"
          >{{ perm.title }}</span>
        </div>
        <div
          v-for="(member, i) in members"
          :key="member.id"
          class="sp-member sp-stagger-item"
          :style="{ '--i': i }"
          role="row"
        >
          <div
            class="sp-member__who"
            role="cell"
          >
            <UserAvatar
              :tooltip="false"
              :user-id="member.id"
              size="44"
            />
            <div class="sp-member__names">
              <p class="sp-member__name">
                {{ member.fullName }}
                <span
                  v-if="member.admin"
                  class="sp-sticker sp-sticker--lavender sp-member__role"
                >{{ $t('user.admin') }}</span>
                <span
                  v-else-if="member.id === sessionUser?.id"
                  class="sp-sticker sp-sticker--foam sp-member__role"
                >{{ $t('household.you') }}</span>
              </p>
              <p class="sp-member__username">
                @{{ member.username }}
              </p>
              <p
                v-if="isLocked(member)"
                class="sp-member__locked"
              >
                {{ member.admin ? $t('household.admins-have-every-permission') : $t('household.cant-change-own-permissions') }}
              </p>
            </div>
          </div>
          <div
            v-for="perm in permissions"
            :key="perm.key"
            class="sp-member__perm"
            role="cell"
          >
            <span
              class="sp-member__perm-label"
              aria-hidden="true"
            >{{ perm.title }}</span>
            <v-switch
              v-model="member[perm.key]"
              :disabled="isLocked(member)"
              color="primary"
              inset
              hide-details
              density="compact"
              :aria-label="$t('household.permission-for', { permission: perm.title, name: member.fullName })"
              @update:model-value="setPermissions(member)"
            />
          </div>
        </div>
      </div>
    </SettingsSection>
  </v-container>
</template>

<script setup lang="ts">
import { useUserApi } from "~/composables/api";
import type { UserOut } from "~/lib/api/types/user";
import UserAvatar from "~/components/Domain/User/UserAvatar.vue";
import SettingsPageHeader from "~/components/Domain/Settings/SettingsPageHeader.vue";
import SettingsSection from "~/components/Domain/Settings/SettingsSection.vue";

definePageMeta({
  middleware: ["auth"],
});

const api = useUserApi();
const i18n = useI18n();

useSeoMeta({
  title: i18n.t("profile.members"),
});

const auth = useSporkAuth();
const sessionUser = computed(() => auth.user.value);
const { $globals } = useNuxtApp();

const members = ref<UserOut[]>([]);
const legendOpen = ref(false);

type PermissionKey = "canManage" | "canOrganize" | "canInvite" | "canManageHousehold";

const permissions: { key: PermissionKey; title: string; hint: string; icon: string; tint: string }[] = [
  {
    key: "canManage",
    title: i18n.t("group.manage"),
    hint: i18n.t("user.user-can-manage-group-hint"),
    icon: $globals.icons.cog,
    tint: "caramel",
  },
  {
    key: "canOrganize",
    title: i18n.t("settings.organize"),
    hint: i18n.t("user.user-can-organize-group-data-hint"),
    icon: $globals.icons.tags,
    tint: "matcha",
  },
  {
    key: "canInvite",
    title: i18n.t("group.invite"),
    hint: i18n.t("user.user-can-invite-other-to-group-hint"),
    icon: $globals.icons.link,
    tint: "lavender",
  },
  {
    key: "canManageHousehold",
    title: i18n.t("group.manage-household"),
    hint: i18n.t("user.user-can-manage-household-hint"),
    icon: $globals.icons.household,
    tint: "foam",
  },
];

// Admins have every permission, and nobody changes their own
function isLocked(member: UserOut) {
  return member.id === sessionUser.value?.id || !!member.admin;
}

async function refreshMembers() {
  const { data } = await api.households.fetchMembers();
  if (data) {
    members.value = data.items;
  }
}

async function setPermissions(user: UserOut) {
  const payload = {
    userId: user.id,
    canInvite: user.canInvite,
    canManageHousehold: user.canManageHousehold,
    canManage: user.canManage,
    canOrganize: user.canOrganize,
  };

  await api.households.setMemberPermissions(payload);
}

onMounted(async () => {
  await refreshMembers();
});
</script>

<style scoped>
.sp-members {
  max-width: 1080px;
  padding-bottom: 40px;
}

.sp-perm-toggle {
  display: none;
}

.sp-perm-legend {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 10px;
  margin: 4px 0 18px;
}

.sp-perm-legend__item {
  padding: 12px 14px;
  border-radius: var(--sp-radius-md);
  background: var(--sp-foam);
}

.sp-perm-legend__item dt {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 800;
}

.sp-perm-legend__icon {
  width: 28px;
  height: 28px;
  border-radius: 9px;
}

.sp-perm-legend__item dd {
  margin: 6px 0 0;
  font-size: 0.875rem;
  line-height: 1.45;
  color: var(--sp-ink-muted);
}

.sp-member-grid {
  --sp-member-cols: minmax(220px, 1.6fr) repeat(4, minmax(96px, 1fr));
}

.sp-member-grid__head,
.sp-member {
  display: grid;
  grid-template-columns: var(--sp-member-cols);
  align-items: center;
  gap: 8px;
}

.sp-member-grid__head {
  padding: 0 8px 10px;
  border-bottom: 1px solid var(--sp-line-strong);
  font-size: 0.875rem;
  font-weight: 800;
  color: var(--sp-ink-muted);
}

.sp-member-grid__head span:not(:first-child) {
  text-align: center;
}

.sp-member {
  padding: 12px 8px;
  border-bottom: 1px solid var(--sp-line);
}

.sp-member:last-child {
  border-bottom: 0;
}

.sp-member__who {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.sp-member__names {
  min-width: 0;
}

.sp-member__name {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 8px;
  font-weight: 800;
}

.sp-member__role {
  padding: 0.1em 0.7em;
}

.sp-member__username {
  font-size: 0.875rem;
  color: var(--sp-ink-muted);
}

.sp-member__locked {
  margin-top: 2px;
  font-size: 0.8125rem;
  color: var(--sp-ink-muted);
  font-style: italic;
}

.sp-member__perm {
  display: flex;
  justify-content: center;
}

.sp-member__perm-label {
  display: none;
}

/*
 * A locked switch still has to read as on or off: on keeps a muted rose track with the thumb on
 * the right, off stays a faded foam track. (Vuetify greys both alike.)
 */
.sp-member__perm :deep(.v-selection-control--disabled) {
  opacity: 1;
}

.sp-member__perm :deep(.v-selection-control--disabled.v-selection-control--dirty .v-switch__track) {
  background: color-mix(in srgb, var(--sp-primary) 48%, var(--sp-surface));
  border-color: transparent;
  opacity: 1;
}

.sp-member__perm :deep(.v-selection-control--disabled:not(.v-selection-control--dirty) .v-switch__track),
.sp-member__perm :deep(.v-selection-control--disabled:not(.v-selection-control--dirty) .v-switch__thumb) {
  opacity: 0.55;
}

/* Narrow: each member becomes a card with labelled switches */
@media (max-width: 760px) {
  .sp-perm-toggle {
    appearance: none;
    background: var(--sp-foam);
    border: 0;
    font: inherit;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 8px;
    width: 100%;
    min-height: 44px;
    margin: 2px 0 12px;
    padding: 0 14px;
    border-radius: var(--sp-radius-md);
    font-weight: 800;
    font-size: 0.9375rem;
    color: var(--sp-ink);
  }

  .sp-perm-toggle__chevron {
    margin-inline-start: auto;
    transition: transform var(--sp-dur) var(--sp-ease-out);
  }

  .sp-perm-toggle__chevron--open {
    transform: rotate(180deg);
  }

  .sp-perm-legend {
    display: none;
    grid-template-columns: 1fr;
    margin-top: -4px;
  }

  .sp-perm-legend--open {
    display: grid;
    animation: sp-rise-in var(--sp-dur-slow) var(--sp-ease-out) both;
  }

  .sp-member-grid__head {
    display: none;
  }

  .sp-member {
    grid-template-columns: 1fr 1fr;
    gap: 2px 14px;
    margin-bottom: 10px;
    padding: 14px;
    border: 1px solid var(--sp-line);
    border-radius: var(--sp-radius-md);
    background: var(--sp-surface);
    box-shadow: var(--sp-shadow-xs);
  }

  .sp-member:last-child {
    border-bottom: 1px solid var(--sp-line);
  }

  .sp-member__who {
    grid-column: 1 / -1;
    padding-bottom: 10px;
    margin-bottom: 4px;
    border-bottom: 1px dashed var(--sp-line-strong);
  }

  .sp-member__perm {
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    min-height: 48px;
  }

  .sp-member__perm-label {
    display: block;
    flex: 1 1 auto;
    min-width: 0;
    font-size: 0.875rem;
    font-weight: 700;
    line-height: 1.25;
  }

  .sp-member__perm :deep(.v-switch) {
    flex: none;
  }
}

@media (max-width: 380px) {
  .sp-member {
    grid-template-columns: 1fr;
  }
}
</style>
