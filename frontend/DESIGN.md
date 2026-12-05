# Spork design guide

How Spork looks, moves, and reads. Follow it for any change a user can see.

## Direction

**Corner café**: warm, soft, a little hand-made. Oat-milk cream, espresso text, one berry-rose accent, pastel stickers, a barista's handwriting. Whimsy lives in color, type, shape, doodles, and motion. Finding, cooking, planning, and shopping stay obvious, and when charm and clarity conflict, clarity wins.

Phones are a first-class layout. Most cooking and shopping happens one-handed.

## Tokens

- Color, type, radius, shadow, motion, and layout values are `--sp-*` custom properties in `app/assets/styles/tokens.css`. Components use these, so dark mode and admin `THEME_*` overrides work without extra code.
- Palette defaults live in `app/lib/theme/palette.ts`. The seven brand colors are repeated in `spork/core/settings/themes.py`, `spork/schema/admin/about.py`, `frontend/template.env`, and the backend config docs. The light and dark page backgrounds are also hard-coded in the no-flash script in `frontend/nuxt.config.ts`, the light one in `spork/routes/spa/manifest.py`, and the rose is repeated in `docs/docs/assets/stylesheets/custom.css`. Change them together.
- Rose (`primary`) marks the main action and the current place. Matcha (`secondary`) is for edit and download. Caramel, lavender, and the soft tints are for stickers, icon tiles, and illustration.
- Text on a soft tint needs a darkened ink, because plain rose on blush fails contrast. Rose and matcha have tokens for it (`--sp-primary-ink` on `--sp-primary-soft`, `--sp-secondary-ink` on `--sp-secondary-soft`). Other tints mix their own, as the caramel and lavender stickers in `decor.css` do: `color-mix(in srgb, var(--sp-accent) var(--sp-ink-mix), var(--sp-ink))`.
- `--sp-ink-muted` is the lightest color for text and for icons that stand on their own. `--sp-ink-faint` is below text contrast: use it only for decorative glyphs, dividers, and chevrons or handles that sit beside labelled content.
- Text and icons meet WCAG AA in both themes. Text is at least 13px, except badge counts (`v-badge`, 12px) and print, which sets its own sizes.

## Type

| Face | Token | Use |
| --- | --- | --- |
| Fraunces | `--sp-font-display` | Titles, recipe names, big numerals |
| Nunito | `--sp-font-body` | Everything people read or press |
| Caveat | `--sp-font-hand` | Short eyebrows, empty states, stickers |

Caveat is decoration. Anything that must be read quickly is Nunito.

## Building blocks

Check here before writing new markup or CSS. Each component documents its props.

| Need | Use |
| --- | --- |
| Page title | `BasePageTitle` (`eyebrow`, squiggle, `align="start"` over lists and grids) |
| Settings or admin page | `SettingsPageHeader`, `SettingsSection`, `SettingsSwitchRow` |
| Settings or admin table | `SettingsTable` (turns into cards in narrow containers), `SettingsIdChip` |
| Nothing to show | `BaseEmptyState` (doodle, one handwritten line, an action) |
| Loading | `AppLoader` |
| Standard actions | `BaseButton` (`create`, `save`, `edit`, `delete`, …) |
| Decoration | `BaseDoodle` (drawings in `app/lib/doodles`), `BaseSquiggle`, `BaseAwning` |
| Tag-like labels | `sp-sticker` classes; `app/lib/recipe/sticker-tint.ts` gives a name a stable color |
| Surfaces and labels | `sp-paper`, `sp-inset`, `sp-rule-dashed`, `sp-icon-tile`, `sp-eyebrow`, `sp-hand` |

## Styling Vuetify

- Global restyling is `app/assets/styles/vuetify.scss`, in the `sp-components` cascade layer. Vuetify utility classes (`pa-2`, `rounded-0`) still override it.
- Default props (ripple off, primary selection controls, tonal alerts) are in `nuxt.config.ts` under `vuetify.vuetifyOptions.defaults`.
- A look wanted on every instance goes in those two places. A one-off goes in the component's scoped style.
- Icons come from `$globals.icons`.
- Vuetify translates label props such as `close-label` itself. Pass the message key, not `$t(...)`.

## Motion

Motion is part of the design: lists and grids rise in one after another, cards lift on hover and squish on press, and a few moments celebrate (favoriting, ticking an item, finishing a list).

- Movement animates `transform`, `opacity`, and SVG `stroke-dashoffset`, never layout properties. State feedback may also transition color properties (`color`, `background-color`, `border-color`, SVG `fill` and `stroke`, `text-decoration-color`) and `box-shadow` (as `sp-lift` does on hover).
- Use the utilities in `motion.css` (`sp-stagger`, `sp-stagger-item` with `--i`, `sp-rise-in`, `sp-pop-in`, `sp-press`, `sp-lift`) and the `v-reveal` directive. They already handle `prefers-reduced-motion`; custom animation handles it itself.
- An entrance animation on an element that also takes a hover or press transform (`sp-lift`, `sp-press`) uses `animation-fill-mode: backwards`. `both` or `forwards` pins `transform` and kills the hover and press.
- Page entrances come from `plugins/page-motion.client.ts`, which allows pages with several root elements. Nuxt's `pageTransition` does not.

## Layout

- The shell switches at 960px (`app/lib/theme/breakpoints.ts`): sidebar and top bar above, floating tab bar below. Use `useIsDesktopShell()` for shell-dependent layout.
- Anything fixed to the bottom sits above `--sp-bottom-inset`.
- A screen that needs the whole phone (cook mode, the editor) calls `useImmersiveMode()` to hide the tab bar.
- A new top-level destination is added to `topLinks` in `app/components/Layout/DefaultLayout.vue` (`app/layouts/admin.vue` for admin pages), which feeds both the sidebar and the phone's More sheet. The phone tab bar, create links, and account links live in `app/composables/use-app-navigation.ts`.
- Tap targets are at least 44px. Pages never scroll sideways at 400px.
- Each screen has one primary action. Every feature works without hover.

## Voice

UI text follows "UI Text" in `CONTRIBUTING.md`. Handwritten lines are short, friendly, and plain: "nothing planned yet".

## Print

Printed recipes are black ink on white. `print.css` hides doodles, awnings, squiggles, and shadows; add `sp-no-print` to new decoration.

## Checking your work

Look at the screen before calling it done: desktop (1400px) and phone (400px), light and dark. The `frontend-e2e` skill covers how.
