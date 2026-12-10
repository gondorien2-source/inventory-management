# Templates

Starting points to adapt, not to paste blindly. Change colors to the app's brand, match the project's component style (`<script setup>` vs `setup()`, JS vs TS), swap in its i18n `t()` for literal strings, and use vue-router or the app's own view switching as appropriate.

Contents:
1. Design tokens (CSS)
2. Shell layout: root component
3. AppSidebar component
4. Inline icon set
5. Shared component classes (cards, tables, buttons, badges, page header)

---

## 1. Design tokens

```css
:root {
  /* Spacing: 4px grid */
  --space-1: 4px;  --space-2: 8px;   --space-3: 12px;  --space-4: 16px;
  --space-5: 20px; --space-6: 24px;  --space-8: 32px;  --space-10: 40px; --space-12: 48px;

  /* Type */
  --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --text-xs: 12px; --text-sm: 13px; --text-base: 14px; --text-md: 16px; --text-lg: 20px; --text-xl: 24px;
  --leading: 1.5;

  /* Radii and shadows */
  --radius-sm: 6px; --radius-md: 8px; --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgb(15 23 42 / 0.04);
  --shadow-md: 0 4px 12px rgb(15 23 42 / 0.08), 0 1px 3px rgb(15 23 42 / 0.06);

  /* Neutrals (slate) */
  --gray-25: #fcfcfd; --gray-50: #f8fafc; --gray-100: #f1f5f9; --gray-200: #e2e8f0;
  --gray-300: #cbd5e1; --gray-400: #94a3b8; --gray-500: #64748b; --gray-600: #475569;
  --gray-700: #334155; --gray-800: #1e293b; --gray-900: #0f172a;

  /* Semantic */
  --bg-app: var(--gray-50);
  --bg-surface: #ffffff;
  --border: var(--gray-200);
  --text: var(--gray-900);
  --text-muted: var(--gray-500);
  --accent: #2563eb;  --accent-hover: #1d4ed8;  --accent-soft: #eff6ff;
  --focus-ring: 0 0 0 3px rgb(37 99 235 / 0.35);

  --success: #16a34a; --success-soft: #f0fdf4;
  --info: #2563eb;    --info-soft: #eff6ff;
  --warning: #d97706; --warning-soft: #fffbeb;
  --danger: #dc2626;  --danger-soft: #fef2f2;

  /* Shell */
  --sidebar-w: 248px; --sidebar-w-collapsed: 68px; --header-h: 60px;
  --sidebar-bg: var(--gray-900); --sidebar-text: var(--gray-300);
  --sidebar-hover: rgb(255 255 255 / 0.06); --sidebar-active: rgb(255 255 255 / 0.10);
  --content-max: 1400px;
}

*, *::before, *::after { box-sizing: border-box; }
html, body { margin: 0; }
body {
  font-family: var(--font-sans); font-size: var(--text-base); line-height: var(--leading);
  color: var(--text); background: var(--bg-app); -webkit-font-smoothing: antialiased;
}
:focus-visible { outline: none; box-shadow: var(--focus-ring); border-radius: var(--radius-sm); }
```

Only load Inter if the project already loads web fonts; the system stack looks fine on its own.

---

## 2. Shell layout: root component

The sidebar has three modes that depend on screen width *and* on state, so compute the mode in one place and hand the result down:

| Width | Resting state | Toggle does |
|---|---|---|
| >= 1280px (wide) | expanded, or rail if the user collapsed it (persisted) | flips expanded / rail and saves the choice |
| 768-1279px (medium) | rail, always | opens the full sidebar as an overlay over the content |
| < 768px (phone) | hidden | (menu button in the header opens it as a drawer) |

### useViewport composable

```js
// composables/useViewport.js
import { ref, onMounted, onBeforeUnmount } from 'vue'

const QUERIES = { isWide: '(min-width: 1280px)', isPhone: '(max-width: 767px)' }

export function useViewport() {
  const state = {}
  const listeners = []
  for (const [key, query] of Object.entries(QUERIES)) {
    const mql = window.matchMedia(query)
    state[key] = ref(mql.matches)
    listeners.push([mql, (e) => { state[key].value = e.matches }])
  }
  onMounted(() => listeners.forEach(([mql, fn]) => mql.addEventListener('change', fn)))
  onBeforeUnmount(() => listeners.forEach(([mql, fn]) => mql.removeEventListener('change', fn)))
  return state // { isWide, isPhone }
}
```

Keep the breakpoints in this composable and in the CSS media queries in sync. They are the only two numbers that define the tiers.

### Root component

Router-based version. For an app without vue-router, replace `<router-view />` with whatever renders the current view, and watch the current-view state instead of `route.fullPath`.

```vue
<template>
  <div class="shell" :class="`shell--${columnMode}`">
    <AppSidebar
      :rail="rail"
      :overlay="overlayOpen"
      :phone="isPhone"
      @toggle="toggleSidebar"
      @close="overlayOpen = false"
    />
    <div v-if="overlayOpen" class="shell-backdrop" @click="overlayOpen = false" />

    <div class="shell-main">
      <header class="shell-header">
        <button v-if="isPhone" class="icon-btn" type="button" aria-label="Open menu"
                :aria-expanded="overlayOpen" @click="overlayOpen = true">
          <Icon name="menu" />
        </button>
        <h1 class="shell-title">{{ pageTitle }}</h1>
        <div class="shell-header-actions">
          <!-- language switcher, notifications, etc. -->
        </div>
      </header>
      <!-- optional: global filter toolbar -->
      <main class="shell-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import { useViewport } from './composables/useViewport'

const STORAGE_KEY = 'sidebar-collapsed'
const route = useRoute()
const { isWide, isPhone } = useViewport()

// The user's wide-screen preference. Medium screens ignore it (always rail) but keep it for later.
const collapsed = ref(localStorage.getItem(STORAGE_KEY) === '1')
// The full sidebar shown on top of the content: a drawer on phones, an expanded rail on medium screens.
const overlayOpen = ref(false)

// Labels are hidden whenever the sidebar is a rail and isn't currently overlaid open.
const rail = computed(() => {
  if (overlayOpen.value || isPhone.value) return false
  return isWide.value ? collapsed.value : true
})
// How much grid width the sidebar reserves. An overlay never reserves extra width.
const columnMode = computed(() => {
  if (isPhone.value) return 'phone'
  return isWide.value && !collapsed.value ? 'expanded' : 'rail'
})

const toggleSidebar = () => {
  if (isWide.value) {
    collapsed.value = !collapsed.value
    localStorage.setItem(STORAGE_KEY, collapsed.value ? '1' : '0')
  } else {
    overlayOpen.value = !overlayOpen.value
  }
}

// Close the overlay after navigating (so the new page is visible) and when the tier changes.
watch(() => route.fullPath, () => { overlayOpen.value = false })
watch([isWide, isPhone], () => { overlayOpen.value = false })

const onKey = (e) => { if (e.key === 'Escape') overlayOpen.value = false }
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))

const pageTitle = computed(() => route.meta?.title ?? '')
</script>

<style>
.shell { display: grid; min-height: 100vh; transition: grid-template-columns 0.2s ease; }
.shell--expanded { grid-template-columns: var(--sidebar-w) minmax(0, 1fr); }
.shell--rail     { grid-template-columns: var(--sidebar-w-collapsed) minmax(0, 1fr); }
.shell--phone    { grid-template-columns: minmax(0, 1fr); }

.shell-main { min-width: 0; display: flex; flex-direction: column; }
.shell-header {
  position: sticky; top: 0; z-index: 20;
  height: var(--header-h); display: flex; align-items: center; gap: var(--space-3);
  padding: 0 var(--space-8); background: rgb(255 255 255 / 0.85);
  backdrop-filter: saturate(180%) blur(8px); border-bottom: 1px solid var(--border);
}
.shell-title { font-size: var(--text-md); font-weight: 600; margin: 0; }
.shell-header-actions { margin-left: auto; display: flex; align-items: center; gap: var(--space-2); }

.shell-content {
  width: 100%; max-width: var(--content-max); margin: 0 auto;
  padding: var(--space-6) var(--space-8) var(--space-12);
}
.shell-backdrop { position: fixed; inset: 0; z-index: 39; background: rgb(15 23 42 / 0.45); }

@media (max-width: 767px) {
  .shell-header, .shell-content { padding-left: var(--space-4); padding-right: var(--space-4); }
}
</style>
```

---

## 3. AppSidebar

The sidebar doesn't know about breakpoints. It renders whatever mode the shell computed:

- `rail`: hide labels.
- `overlay`: float above the content, full width.
- `phone`: off-canvas unless overlaid.

```vue
<template>
  <aside class="sidebar" :class="{ rail, overlay, phone }" aria-label="Main navigation">
    <div class="sidebar-brand">
      <span class="brand-mark" aria-hidden="true">IM</span>
      <span class="brand-name">Product name</span>
      <button v-if="phone" class="icon-btn sidebar-close" type="button" aria-label="Close menu" @click="$emit('close')">
        <Icon name="x" />
      </button>
    </div>

    <nav class="sidebar-nav">
      <template v-for="group in groups" :key="group.label || 'main'">
        <div v-if="group.label" class="nav-group-label">{{ group.label }}</div>
        <router-link
          v-for="item in group.items" :key="item.to" :to="item.to"
          class="nav-item" :class="{ active: isActive(item) }"
          :aria-current="isActive(item) ? 'page' : undefined"
          :aria-label="rail ? item.label : undefined"
          :title="rail ? item.label : undefined"
        >
          <Icon :name="item.icon" class="nav-icon" />
          <span class="nav-label">{{ item.label }}</span>
        </router-link>
      </template>
    </nav>

    <div class="sidebar-footer">
      <!-- profile / account menu goes here -->
      <button v-if="!phone" class="nav-item collapse-btn" type="button" :aria-expanded="!rail"
              :aria-label="rail ? 'Expand sidebar' : 'Collapse sidebar'" :title="rail ? 'Expand sidebar' : undefined"
              @click="$emit('toggle')">
        <Icon name="chevrons-left" class="nav-icon chevron" />
        <span class="nav-label">Collapse</span>
      </button>
    </div>
  </aside>
</template>

<script setup>
import { useRoute } from 'vue-router'
defineProps({ rail: Boolean, overlay: Boolean, phone: Boolean })
defineEmits(['toggle', 'close'])

const route = useRoute()
const groups = [
  { label: '', items: [{ to: '/', label: 'Dashboard', icon: 'dashboard' }] },
  // { label: 'Operations', items: [...] },
]
// '/' must match exactly or it would be active on every page.
const isActive = (item) => item.to === '/' ? route.path === '/' : route.path.startsWith(item.to)
</script>

<style scoped>
.sidebar {
  position: sticky; top: 0; height: 100vh; z-index: 40; min-width: 0;
  display: flex; flex-direction: column; background: var(--sidebar-bg); color: var(--sidebar-text);
  overflow: hidden;
}
/* Overlay: float above content at full width; the grid column underneath stays rail-sized. */
.sidebar.overlay { position: fixed; left: 0; width: var(--sidebar-w); box-shadow: var(--shadow-md); }
/* Phone: off-canvas until overlaid open. */
.sidebar.phone { position: fixed; left: 0; width: min(var(--sidebar-w), 85vw); transform: translateX(-100%); transition: transform 0.2s ease; }
.sidebar.phone.overlay { transform: none; }

.sidebar-brand { height: var(--header-h); display: flex; align-items: center; gap: var(--space-3); padding: 0 var(--space-4); border-bottom: 1px solid rgb(255 255 255 / 0.06); }
.brand-mark { flex: none; width: 32px; height: 32px; border-radius: var(--radius-md); background: var(--accent); color: #fff; display: grid; place-items: center; font-weight: 700; font-size: var(--text-sm); }
.brand-name { color: #fff; font-weight: 600; white-space: nowrap; }
.sidebar-close { margin-left: auto; color: var(--sidebar-text); }

.sidebar-nav { flex: 1; overflow-y: auto; overflow-x: hidden; padding: var(--space-3); display: flex; flex-direction: column; gap: 2px; }
.nav-group-label { padding: var(--space-4) var(--space-3) var(--space-2); font-size: 11px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--gray-500); white-space: nowrap; }

.nav-item {
  display: flex; align-items: center; gap: var(--space-3); width: 100%;
  height: 38px; padding: 0 var(--space-3); border: 0; border-radius: var(--radius-md);
  background: none; color: inherit; font: inherit; font-size: var(--text-base);
  text-decoration: none; cursor: pointer; white-space: nowrap;
}
.nav-item:hover { background: var(--sidebar-hover); color: #fff; }
.nav-item.active { background: var(--sidebar-active); color: #fff; box-shadow: inset 3px 0 0 var(--accent); }
.nav-icon { flex: none; width: 18px; height: 18px; }

.sidebar-footer { padding: var(--space-3); border-top: 1px solid rgb(255 255 255 / 0.06); }
.chevron { transition: transform 0.2s ease; }

/* Rail: icons only, centered. */
.rail .nav-label, .rail .brand-name, .rail .nav-group-label { display: none; }
.rail .sidebar-brand { justify-content: center; padding: 0; }
.rail .nav-item { justify-content: center; padding: 0; }
.rail .chevron { transform: rotate(180deg); }

@media (prefers-reduced-motion: reduce) { .sidebar, .chevron { transition: none; } }
</style>
```

In rail mode, group labels disappear. If the nav is grouped, add a thin divider between groups (`.rail .nav-group-label { display:block; height:1px; padding:0; margin: var(--space-2) var(--space-3); background: rgb(255 255 255 / 0.08); font-size:0 }`) so the grouping still reads.

---

## 4. Inline icon set

A tiny dependency-free icon component. Use it only when the project has no icon library.

```vue
<template>
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75"
       stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" v-html="paths[name]" />
</template>

<script setup>
defineProps({ name: { type: String, required: true } })
const paths = {
  dashboard: '<rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/>',
  package:   '<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="M3 8l9 5 9-5"/><path d="M12 13v8"/>',
  list:      '<path d="M8 6h13M8 12h13M8 18h13"/><path d="M3 6h.01M3 12h.01M3 18h.01"/>',
  cart:      '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.7 12.4a1 1 0 0 0 1 .8h9.6a1 1 0 0 0 1-.8L21 7H6"/>',
  chart:     '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/>',
  trending:  '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
  wallet:    '<rect x="2" y="6" width="20" height="13" rx="2"/><path d="M16 12h.01"/><path d="M2 10h20"/>',
  truck:     '<path d="M3 7h11v9H3z"/><path d="M14 10h4l3 3v3h-7"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
  file:      '<path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z"/><path d="M14 3v5h5"/>',
  users:     '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7"/><path d="M18 14a6 6 0 0 1 3.5 6"/>',
  settings:  '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>',
  bell:      '<path d="M6 8a6 6 0 1 1 12 0c0 7 3 8 3 8H3s3-1 3-8"/><path d="M10 20a2 2 0 0 0 4 0"/>',
  search:    '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  filter:    '<path d="M3 5h18l-7 8v6l-4 2v-8z"/>',
  menu:      '<path d="M4 6h16M4 12h16M4 18h16"/>',
  x:         '<path d="M18 6 6 18M6 6l12 12"/>',
  'chevrons-left': '<path d="M11 17l-5-5 5-5M18 17l-5-5 5-5"/>',
  'chevron-down':  '<path d="m6 9 6 6 6-6"/>',
}
</script>
```

`v-html` is safe here because the strings are constants in the component, never user data.

---

## 5. Shared component classes

Put these in the global stylesheet once, then make views use them instead of scoped one-offs.

```css
/* Page header inside content */
.page-header { display: flex; align-items: flex-end; justify-content: space-between; gap: var(--space-4); margin-bottom: var(--space-6); }
.page-header h2 { font-size: var(--text-xl); font-weight: 600; margin: 0; letter-spacing: -0.01em; }
.page-header p { margin: var(--space-1) 0 0; color: var(--text-muted); }

/* Grid */
.grid { display: grid; gap: var(--space-4); }
.grid-kpi { grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); }
.grid-2 { grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); }

/* Card */
.card { background: var(--bg-surface); border: 1px solid var(--border); border-radius: var(--radius-lg); box-shadow: var(--shadow-sm); }
.card-header { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); padding: var(--space-4) var(--space-5); border-bottom: 1px solid var(--border); }
.card-title { font-size: var(--text-base); font-weight: 600; margin: 0; }
.card-body { padding: var(--space-5); }

/* KPI tile */
.kpi { padding: var(--space-5); }
.kpi-label { font-size: var(--text-sm); color: var(--text-muted); }
.kpi-value { font-size: var(--text-xl); font-weight: 600; margin-top: var(--space-1); font-variant-numeric: tabular-nums; }

/* Table */
.table-wrap { overflow-x: auto; }
.table { width: 100%; border-collapse: collapse; font-size: var(--text-base); }
.table th { text-align: left; font-size: var(--text-xs); font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; color: var(--text-muted); background: var(--gray-50); padding: var(--space-3) var(--space-4); border-bottom: 1px solid var(--border); white-space: nowrap; }
.table td { padding: var(--space-3) var(--space-4); border-bottom: 1px solid var(--gray-100); }
.table tbody tr:hover { background: var(--gray-25); }
.table tr:last-child td { border-bottom: 0; }
.num { text-align: right; font-variant-numeric: tabular-nums; }

/* Buttons and inputs */
.btn { display: inline-flex; align-items: center; justify-content: center; gap: var(--space-2); height: 36px; padding: 0 var(--space-4); border-radius: var(--radius-md); border: 1px solid transparent; font: inherit; font-weight: 500; cursor: pointer; transition: background 0.15s, border-color 0.15s; }
.btn-primary { background: var(--accent); color: #fff; }
.btn-primary:hover { background: var(--accent-hover); }
.btn-secondary { background: var(--bg-surface); color: var(--text); border-color: var(--border); }
.btn-secondary:hover { background: var(--gray-50); }
.btn-ghost { background: none; color: var(--text-muted); }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }
.icon-btn { display: inline-flex; align-items: center; justify-content: center; width: 36px; height: 36px; border: 0; border-radius: var(--radius-md); background: none; color: var(--text-muted); cursor: pointer; }
.icon-btn:hover { background: var(--gray-100); color: var(--text); }
.icon-btn svg { width: 20px; height: 20px; }
.input, .select { height: 36px; padding: 0 var(--space-3); border: 1px solid var(--border); border-radius: var(--radius-md); background: var(--bg-surface); font: inherit; color: var(--text); }

/* Badges */
.badge { display: inline-flex; align-items: center; height: 22px; padding: 0 var(--space-2); border-radius: 999px; font-size: var(--text-xs); font-weight: 600; }
.badge-success { background: var(--success-soft); color: var(--success); }
.badge-info    { background: var(--info-soft);    color: var(--info); }
.badge-warning { background: var(--warning-soft); color: var(--warning); }
.badge-danger  { background: var(--danger-soft);  color: var(--danger); }
```

If views already use class names like `.card` or `.stat-card`, restyle those existing names with tokens rather than renaming across every template. Fewer template edits means less risk of breaking behavior.
