<template>
  <aside
    class="sidebar"
    :class="{ rail, overlay, phone }"
    :aria-label="t('nav.mainNavigation')"
  >
    <div class="sidebar-brand">
      <span class="brand-mark" aria-hidden="true">CC</span>
      <span class="brand-text">
        <span class="brand-name">{{ t('nav.companyName') }}</span>
        <span class="brand-sub">{{ t('nav.subtitle') }}</span>
      </span>
      <button
        v-if="phone"
        class="icon-btn sidebar-close"
        type="button"
        :aria-label="t('nav.closeMenu')"
        @click="$emit('close')"
      >
        <AppIcon name="x" />
      </button>
    </div>

    <nav class="sidebar-nav">
      <router-link
        v-for="item in items"
        :key="item.to"
        :to="item.to"
        class="nav-item"
        :class="{ active: isActive(item) }"
        :aria-current="isActive(item) ? 'page' : undefined"
        :aria-label="rail ? t(item.labelKey) : undefined"
        :title="rail ? t(item.labelKey) : undefined"
      >
        <AppIcon :name="item.icon" class="nav-icon" />
        <span class="nav-label">{{ t(item.labelKey) }}</span>
      </router-link>
    </nav>

    <div class="sidebar-footer">
      <ProfileMenu
        :compact="rail"
        @show-profile-details="$emit('show-profile-details')"
        @show-tasks="$emit('show-tasks')"
      />
      <button
        v-if="!phone"
        class="nav-item collapse-btn"
        type="button"
        :aria-expanded="!rail"
        :aria-label="rail ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
        :title="rail ? t('nav.expandSidebar') : undefined"
        @click="$emit('toggle')"
      >
        <AppIcon name="chevrons-left" class="nav-icon chevron" />
        <span class="nav-label">{{ t('nav.collapseSidebar') }}</span>
      </button>
    </div>
  </aside>
</template>

<script>
import { useRoute } from 'vue-router'
import { useI18n } from '../composables/useI18n'
import AppIcon from './AppIcon.vue'
import ProfileMenu from './ProfileMenu.vue'

// Same order as the previous top nav.
const items = [
  { to: '/', labelKey: 'nav.overview', icon: 'dashboard' },
  { to: '/inventory', labelKey: 'nav.inventory', icon: 'package' },
  { to: '/orders', labelKey: 'nav.orders', icon: 'cart' },
  { to: '/spending', labelKey: 'nav.finance', icon: 'wallet' },
  { to: '/demand', labelKey: 'nav.demandForecast', icon: 'trending' },
  { to: '/restocking', labelKey: 'nav.restocking', icon: 'truck' },
  { to: '/reports', labelKey: 'nav.reports', icon: 'file' }
]

export default {
  name: 'AppSidebar',
  components: { AppIcon, ProfileMenu },
  props: {
    rail: Boolean,
    overlay: Boolean,
    phone: Boolean
  },
  emits: ['toggle', 'close', 'show-profile-details', 'show-tasks'],
  setup() {
    const route = useRoute()
    const { t } = useI18n()
    // '/' must match exactly or it would be active on every page.
    const isActive = (item) =>
      item.to === '/' ? route.path === '/' : route.path.startsWith(item.to)
    return { t, items, isActive }
  }
}
</script>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  z-index: 40;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: var(--sidebar-bg);
  color: var(--sidebar-text);
}
/* Overlay: float above content at full width; the grid cell underneath stays rail-sized. */
.sidebar.overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: var(--sidebar-w);
  box-shadow: var(--shadow-md);
}
/* Phone: off-canvas until overlaid open. */
.sidebar.phone {
  position: fixed;
  top: 0;
  left: 0;
  width: min(var(--sidebar-w), 85vw);
  transform: translateX(-100%);
  visibility: hidden;
  transition: transform 0.2s ease, visibility 0s linear 0.2s;
}
.sidebar.phone.overlay {
  transform: none;
  visibility: visible;
  transition: transform 0.2s ease;
}

.sidebar-brand {
  height: var(--header-h);
  flex: none;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--sidebar-divider);
}
.brand-mark {
  flex: none;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-md);
  background: var(--accent);
  color: var(--on-accent);
  display: grid;
  place-items: center;
  font-weight: 700;
  font-size: var(--text-sm);
}
.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  line-height: 1.25;
}
.brand-name {
  color: var(--on-accent);
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.brand-sub {
  font-size: var(--text-xs);
  color: var(--gray-400);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.sidebar-close {
  margin-left: auto;
  color: var(--sidebar-text);
}
.sidebar-close:hover {
  background: var(--sidebar-hover);
  color: var(--on-accent);
}

.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  padding: var(--space-3);
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  height: 38px;
  padding: 0 var(--space-3);
  border: 0;
  border-radius: var(--radius-md);
  background: none;
  color: inherit;
  font: inherit;
  font-size: var(--text-base);
  text-decoration: none;
  cursor: pointer;
  white-space: nowrap;
}
.nav-item:hover {
  background: var(--sidebar-hover);
  color: var(--on-accent);
}
.nav-item.active {
  background: var(--sidebar-active);
  color: var(--on-accent);
  box-shadow: inset 3px 0 0 var(--accent);
}
.nav-item:focus-visible {
  box-shadow: var(--focus-ring);
}
.nav-icon {
  flex: none;
  width: 18px;
  height: 18px;
}

.sidebar-footer {
  flex: none;
  padding: var(--space-3);
  border-top: 1px solid var(--sidebar-divider);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}
.chevron {
  transition: transform 0.2s ease;
}

/* Rail: icons only, centered. */
.rail .nav-label,
.rail .brand-text {
  display: none;
}
.rail .sidebar-brand {
  justify-content: center;
  padding: 0;
}
.rail .nav-item {
  justify-content: center;
  padding: 0;
}
.rail .chevron {
  transform: rotate(180deg);
}

@media (prefers-reduced-motion: reduce) {
  .sidebar,
  .chevron {
    transition: none;
  }
}
</style>
