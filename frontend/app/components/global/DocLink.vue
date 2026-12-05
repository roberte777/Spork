<template>
  <v-btn
    size="small"
    variant="text"
    color="primary"
    class="sp-doclink"
    :href="href"
    target="_blank"
    rel="noopener"
    :prepend-icon="$globals.icons.book"
    :append-icon="$globals.icons.externalLink"
  >
    {{ $t("about.docs") }}
  </v-btn>
</template>

<script setup lang="ts">
const props = defineProps({
  link: {
    type: String,
    required: true,
  },
});

const href = computed(() => {
  // TODO: dynamically set docs link based off env
  return `https://roberte777.github.io/Spork${props.link}`;
});
</script>

<style scoped>
.sp-doclink {
  margin-inline-start: -10px;
}

.sp-doclink :deep(.v-btn__append) {
  opacity: 0.7;
}
</style>
