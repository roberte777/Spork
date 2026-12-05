<template>
  <v-footer
    app
    class="sp-footer d-print-none"
  >
    <AppLogo :size="28" />
    <span class="sp-footer__text">
      {{ new Date().getFullYear() }} · <strong>{{ $appInfo.brandingName }}</strong>
    </span>
    <v-btn
      :icon="$globals.icons.github"
      variant="text"
      size="small"
      href="https://github.com/roberte777/Spork"
      target="_blank"
      :aria-label="$t('about.github')"
    />
  </v-footer>
</template>

<style scoped>
.sp-footer.v-footer {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  background: transparent;
  border-top: 1px dashed var(--sp-line-strong);
  color: var(--sp-ink-muted);
  font-size: 0.875rem;
}

.sp-footer__text strong {
  font-family: var(--sp-font-display);
  font-weight: 600;
  color: var(--sp-ink);
}
</style>
