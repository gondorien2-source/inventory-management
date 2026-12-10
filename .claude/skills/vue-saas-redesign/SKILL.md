---
name: vue-saas-redesign
description: Redesign a Vue 3 application's UI into a modern, polished SaaS-style interface - a collapsible vertical navigation sidebar on the left in place of a top nav bar, a slim top header, a design-token based spacing and type scale, and consistent cards, tables, buttons and page headers across every view. Use this skill whenever someone wants to modernize, restyle, refresh, "make professional", or give a SaaS / admin-dashboard look to a Vue 3 (or Vite + Vue) frontend, wants to move navigation from a top bar into a sidebar, or complains that their Vue app looks dated, cluttered or inconsistent - even if they don't say "sidebar" or "SaaS".
---

# Vue 3 SaaS Redesign

Turn an existing Vue 3 app into a clean SaaS-style product UI: dark collapsible sidebar on the left, light content area, a slim header per page, and one consistent spacing, type and component scale everywhere.

The job is a **visual and structural** redesign. The app must do exactly what it did before: same routes, same data, same features, same text. People will judge the result by opening it in a browser, so every view has to look finished, not just the shell.

## Target layout

```
+-----------+------------------------------------------+
| Brand     | Page title            [global controls]  |  <- header (56-64px, sticky)
|-----------|------------------------------------------|
| Nav item  |                                          |
| Nav item  |   page content (max-width container,     |
| Nav item  |   consistent padding, cards on a grid)   |
|   ...     |                                          |
|-----------|                                          |
| User/foot |                                          |
+-----------+------------------------------------------+
  >= 1280px      expanded (240-256px) or icon rail (64-72px), user's choice, remembered
  768-1279px     icon rail by default; expanding it overlays the content instead of squeezing it
  < 768px        hidden; an off-canvas drawer opened from a menu button in the header
```

The three tiers exist because each solves a different problem. On wide screens there is room for labels, so it's the user's call. On tablets and small laptops a full sidebar steals too much width, but an icon rail keeps navigation one click away. On phones even a rail costs about a fifth of the screen, so navigation moves into a drawer.

Default look, unless the app's existing brand clearly says otherwise: slate-900 sidebar with slate-300 labels and a highlighted active item, slate-50 page background, white cards with a 1px slate-200 border and a very soft shadow, one accent color taken from the app's existing primary color (or blue-600 if it has none).

## Workflow

### 1. Survey before touching anything

Read enough to answer these, because each one changes the plan:

- **Project rules**: `CLAUDE.md` / `AGENTS.md` / contributing docs. They may require delegating `.vue` work to a particular agent, ban emojis, mandate a palette, or forbid new dependencies. Those rules win over this skill.
- **Entry and shell**: `main.js`/`main.ts`, the root component (usually `App.vue`), and where the current nav lives.
- **How navigation works**: `vue-router` routes, or a hand-rolled `currentView` ref / tabs / `v-if` chain. The sidebar must drive whichever mechanism exists. Don't add vue-router to an app that doesn't use it.
- **What else lives in the top bar**: language switchers, profile menus, notifications, search, global filters. Each needs a new home (see step 3).
- **Styling setup**: global CSS location, scoped vs global styles, Tailwind or a UI library, CSS variables already defined, existing colors and fonts.
- **Code conventions**: `<script setup>` vs `setup()` vs Options API, JS vs TS, i18n (`t('...')` calls and locale files), icon libraries already installed.
- **Every view and shared component**, at least skimmed. You're going to restyle them all, so list them now.

### 2. Establish design tokens

Create one global token layer (CSS custom properties on `:root`) and make everything else use it. This is what makes the result feel consistent: spacing and radius values stop being chosen one component at a time.

Use the token set in `references/templates.md` as the starting point and adapt the colors to the app. Put it where global styles already live, such as an unscoped `<style>` in `App.vue` or a `src/styles/tokens.css` imported from `main.js`.

- Spacing on a 4px grid (`--space-1` = 4px ... `--space-8` = 32px, `--space-12` = 48px).
- A short type scale (12 / 13 / 14 / 16 / 20 / 24px), with 14px as the body size for data-dense apps.
- Two or three radii, two shadows, a neutral ramp, an accent, and the four status colors (success, info, warning, danger) with soft background variants.

If the app uses Tailwind, express the same decisions through its config or utilities instead of a parallel CSS-variable system.

### 3. Build the app shell

Create an `AppSidebar` component and an `AppHeader` component, or a single `AppShell` if the app is small, and restructure the root component into `sidebar | (header / main)` with CSS Grid. `references/templates.md` has a working sidebar and shell to adapt.

Sidebar behavior that makes it feel like a real product rather than a restyled list:

- **Active state** that tracks the current route or view, with `aria-current="page"`.
- **An icon for every item.** Use the app's icon library if it has one; otherwise use the inline SVG icon set in the templates, so no dependency is added. Pick icons that match each item's meaning.
- **Icons-only rail**, driven by screen width as well as by the user:
  - **At 1280px and up**, a toggle button collapses the sidebar to the rail. Persist the choice in `localStorage`.
  - **From 768 to 1279px**, the rail is the default, regardless of the stored preference. The same toggle opens the full sidebar as an overlay with a backdrop, and it closes after navigating, on `Escape` or on a backdrop click.
  - **In rail mode**, labels and section headings hide. Each item keeps an accessible name (`aria-label`) and a `title` tooltip, and the active item stays clearly marked.
- **Phone drawer below 768px**: the sidebar is hidden and slides in over a backdrop, opened by a menu button in the header. It closes the same three ways.
- Read screen width in JS with `matchMedia` (see the `useViewport` composable in the templates), not only in CSS. The sidebar's mode depends on both width and state, and computing it in one place keeps the markup, the ARIA attributes and the styles in agreement.
- **Keyboard and focus**: real `<button>` and `<a>`/`router-link` elements, visible `:focus-visible` rings, and `aria-expanded` on toggles.
- **Grouping** only when it helps: with more than about seven items, split them into labeled sections such as "Operations" and "Finance". With fewer, a single list is cleaner.

Rehoming top-bar items:

- **Profile / account menu**: sidebar footer (avatar, name, role). Any dropdown opens upward from there. Alternatively, put it at the right of the header.
- **Language switcher, notifications, help**: right side of the header.
- **Global filters** (date range, location and the like): header row or a slim toolbar directly under it, on pages where they apply. Keep them visible; don't bury them in the sidebar.
- **Page title**: the header shows the current page's title, derived from route meta, the nav item label, or the existing view heading. If views already render their own big `<h1>`/`<h2>`, either remove the duplicate or demote it to a subtitle, so the title isn't shown twice.

Keep all existing behavior wired up: events, props, modals that hang off the old nav, and route guards.

### 4. Bring every view onto the system

The shell alone doesn't make the app look professional; inconsistent cards and tables underneath give it away. Go through each view and shared component:

- **Page container**: one max-width (about 1280-1440px) and one padding (`--space-6` to `--space-8`) for all pages, applied once in the shell, not per view.
- **Page header pattern**: title, optional description and right-aligned actions, the same everywhere.
- **Cards**: same radius, border, padding and header style. Use the same gap between cards on every grid.
- **KPI / stat tiles**: label (muted, 12-13px), value (24px, semibold, tabular numbers), optional delta. Equal heights in a row.
- **Tables**: sticky or clearly styled header row, 12-13px uppercase or muted header text, comfortable row height, subtle row dividers and hover, numbers right-aligned with `font-variant-numeric: tabular-nums`.
- **Buttons and inputs**: one height (about 36px), one radius, primary / secondary / ghost variants, and a consistent focus ring.
- **Badges / status pills**: map existing statuses onto the token status colors.
- **Modals and dropdowns**: same radius, shadow and padding as cards, and a backdrop that matches the drawer.

Prefer replacing hard-coded values with tokens in shared classes over rewriting templates. Change markup only where the structure itself is the problem. Leave charts' data logic alone; only restyle their colors, axes and containers.

### 5. Verify

Do all of these. Each one catches a different class of mistake:

1. **Build** (`npm run build`, or the project's equivalent) passes with no new warnings.
2. **Every route / view renders** in the dev server, including any that only open from a modal or dropdown. If a browser tool is available (Playwright, Chrome automation or a headless screenshot), look at each page at about 1440px wide (expanded and collapsed), about 1024px wide (rail, and the rail expanded as an overlay) and about 390px wide (drawer closed and open).
3. **Behavior is unchanged**: navigation, filters, modals, language switching and profile menus still work, and nothing that used to show is missing.
4. **No leftover top nav** and no duplicated page titles.
5. **Search for stragglers**: hard-coded hex colors and pixel paddings in the components you touched that should now be tokens.

### 6. Report

Tell the user, briefly:

- What the new structure is: the new components and where the tokens live.
- Where each former top-bar item moved.
- What you verified and how, including anything you couldn't check, such as "no browser available, so I didn't look at it rendered".
- Any judgment calls worth a second look, such as icon choices, grouping, or a view that needed markup changes.

## Things that go wrong

- **Restyling only the shell.** The sidebar looks great, but every page still has the old 1.5rem/2rem/24px mix of spacing. Step 4 is where most of the perceived polish comes from.
- **Losing features in the move.** A filter bar or language switcher that lived in the old header silently disappears. Make a checklist from the survey and tick each item off.
- **Double scrollbars and overflow.** Make the main column the scroll container, or the body, but not both, and give it `min-width: 0` so wide tables scroll inside their card instead of stretching the page.
- **Collapsed rail with no names.** Icons without `aria-label`/`title` make the collapsed sidebar unusable for screen readers and confusing for everyone.
- **New dependencies by reflex.** An icon library or UI kit is rarely needed for this. Add one only if the user asked or the project already uses it.
- **Untranslated new strings.** If the app is localized, every new label ("Collapse sidebar", "Menu", section names) goes into every locale file.
