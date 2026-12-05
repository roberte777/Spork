# Spork design guide

How Spork looks, moves, and reads. Follow it for any change a user can see.

## Direction

**Corner café**: warm, soft, a little hand-made. Oat-milk cream, espresso text, one berry-rose accent, pastel stickers, a barista's handwriting. Whimsy lives in color, type, shape, doodles, and motion. Finding, cooking, planning, and shopping stay obvious, and when charm and clarity conflict, clarity wins.

Phones are a first-class layout. Most cooking and shopping happens one-handed.

## Tokens

- Color, type, radius, shadow, motion, and layout values are `--sp-*` custom properties in `app/assets/styles/tokens.css`. Components use these, so dark mode and admin `THEME_*` overrides work without extra code.
- Palette defaults live in `app/lib/theme/palette.ts`. The seven brand colors are repeated in `spork/core/settings/themes.py`, `spork/schema/admin/about.py`, `frontend/template.env`, and the backend config docs. Change them together.
- Rose (`primary`) marks the main action and the current place. Matcha (`secondary`) is for edit and download. Caramel, lavender, and the soft tints are for stickers, icon tiles, and illustration.
- Text on a soft tint uses the `-ink` token (`--sp-primary-ink` on `--sp-primary-soft`). Plain rose on blush fails contrast.
- `--sp-ink-muted` is the lightest text color. `--sp-ink-faint` is below contrast for text and icons.
- Text and icons meet WCAG AA in both themes. Text is at least 13px.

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

- Animate `transform`, `opacity`, and SVG `stroke-dashoffset`.
- Use the utilities in `motion.css` (`sp-stagger`, `sp-stagger-item` with `--i`, `sp-rise-in`, `sp-pop-in`, `sp-press`, `sp-lift`) and the `v-reveal` directive. They already handle `prefers-reduced-motion`; custom animation handles it itself.
- Entrance animations use `animation-fill-mode: backwards`. `both` or `forwards` pins `transform` and kills hover and press.
- Page entrances come from `plugins/page-motion.client.ts`, which allows pages with several root elements. Nuxt's `pageTransition` does not.

## Layout

- The shell switches at 960px (`app/lib/theme/breakpoints.ts`): sidebar and top bar above, floating tab bar below. Use `useIsDesktopShell()` for shell-dependent layout.
- Anything fixed to the bottom sits above `--sp-bottom-inset`.
- A screen that needs the whole phone (cook mode, the editor) calls `useImmersiveMode()` to hide the tab bar.
- A new top-level destination is added in `app/composables/use-app-navigation.ts` and must be reachable from both the sidebar and the phone's More sheet.
- Tap targets are at least 44px. Pages never scroll sideways at 400px.
- Each screen has one primary action. Every feature works without hover.

## Voice

UI text follows "UI Text" in `CONTRIBUTING.md`. Handwritten lines are short, friendly, and plain: "nothing planned yet".

## Print

Printed recipes are black ink on white. `print.css` hides doodles, awnings, squiggles, and shadows; add `sp-no-print` to new decoration.

## Checking your work

Look at the screen before calling it done: desktop (1400px) and phone (400px), light and dark. The `frontend-e2e` skill covers how.
