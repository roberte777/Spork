<template>
  <div class="text-center">
    <v-menu
      top
      offset-y
      :right="right"
      :left="!right"
      open-on-hover
    >
      <template #activator="{ props }">
        <v-btn
          :size="small ? 'small' : undefined"
          icon
          v-bind="props"
          variant="text"
          class="sp-help"
          :aria-label="$t('general.help')"
          @click.stop
        >
          <v-icon :small="small">
            {{ $globals.icons.help }}
          </v-icon>
        </v-btn>
      </template>
      <v-card
        max-width="300px"
        class="sp-help__card"
      >
        <v-card-text>
          <slot />
        </v-card-text>
      </v-card>
    </v-menu>
  </div>
</template>

<script setup lang="ts">
defineProps({
  small: {
    type: Boolean,
    default: false,
  },
  right: {
    type: Boolean,
    default: false,
  },
});
</script>

<style scoped>
.sp-help {
  color: var(--sp-ink-muted);
}

.sp-help__card {
  background: var(--sp-caramel-soft);
}
</style>
