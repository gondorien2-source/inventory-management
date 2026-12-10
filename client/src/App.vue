<template>
  <div class="shell" :class="`shell--${columnMode}`">
    <div class="shell-side">
      <AppSidebar
        :rail="rail"
        :overlay="overlayOpen"
        :phone="isPhone"
        @toggle="toggleSidebar"
        @close="overlayOpen = false"
        @show-profile-details="showProfileDetails = true"
        @show-tasks="showTasks = true"
      />
    </div>
    <div v-if="overlayOpen" class="shell-backdrop" @click="overlayOpen = false" />

    <div class="shell-main">
      <header class="shell-header">
        <button
          v-if="isPhone"
          class="icon-btn"
          type="button"
          :aria-label="t('nav.openMenu')"
          :aria-expanded="overlayOpen"
          @click="overlayOpen = true"
        >
          <AppIcon name="menu" />
        </button>
        <h1 class="shell-title">{{ pageTitle }}</h1>
        <div class="shell-header-actions">
          <LanguageSwitcher />
        </div>
      </header>
      <FilterBar />
      <main class="shell-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import { useViewport } from './composables/useViewport'
import FilterBar from './components/FilterBar.vue'
import AppSidebar from './components/AppSidebar.vue'
import AppIcon from './components/AppIcon.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    AppSidebar,
    AppIcon,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const route = useRoute()
    const { isWide, isPhone } = useViewport()

    // Sidebar state. `collapsed` is the wide-screen preference (persisted);
    // medium screens ignore it (always a rail) but keep it for later.
    const STORAGE_KEY = 'sidebar-collapsed'
    const collapsed = ref(localStorage.getItem(STORAGE_KEY) === '1')
    // The full sidebar shown on top of content: a drawer on phones, an expanded rail on medium screens.
    const overlayOpen = ref(false)

    const rail = computed(() => {
      if (overlayOpen.value || isPhone.value) return false
      return isWide.value ? collapsed.value : true
    })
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

    watch(() => route.fullPath, () => { overlayOpen.value = false })
    watch([isWide, isPhone], () => { overlayOpen.value = false })

    const onKey = (e) => {
      if (e.key === 'Escape') overlayOpen.value = false
    }
    onMounted(() => window.addEventListener('keydown', onKey))
    onBeforeUnmount(() => window.removeEventListener('keydown', onKey))

    const pageTitle = computed(() => {
      const key = route.meta && route.meta.titleKey
      return key ? t(key) : ''
    })
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      rail,
      columnMode,
      overlayOpen,
      isPhone,
      toggleSidebar,
      pageTitle,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
/* ------------------------------------------------------------------
   Design tokens
   ------------------------------------------------------------------ */
:root {
  /* Spacing: 4px grid */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
  --space-10: 40px;
  --space-12: 48px;

  /* Type */
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  --text-xs: 12px;
  --text-sm: 13px;
  --text-base: 14px;
  --text-md: 16px;
  --text-lg: 20px;
  --text-xl: 24px;
  --leading: 1.5;

  /* Radii and shadows */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgb(15 23 42 / 0.04);
  --shadow-md: 0 4px 12px rgb(15 23 42 / 0.08), 0 1px 3px rgb(15 23 42 / 0.06);
  --shadow-lg: 0 10px 25px rgb(15 23 42 / 0.12);

  /* Neutrals (slate) */
  --gray-25: #fcfcfd;
  --gray-50: #f8fafc;
  --gray-100: #f1f5f9;
  --gray-200: #e2e8f0;
  --gray-300: #cbd5e1;
  --gray-400: #94a3b8;
  --gray-500: #64748b;
  --gray-600: #475569;
  --gray-700: #334155;
  --gray-800: #1e293b;
  --gray-900: #0f172a;

  /* Semantic */
  --bg-app: var(--gray-50);
  --bg-surface: #ffffff;
  --border: var(--gray-200);
  --text: var(--gray-900);
  --text-body: var(--gray-700);
  --text-muted: var(--gray-500);
  --on-accent: #ffffff;
  --accent: #2563eb;
  --accent-hover: #1d4ed8;
  --accent-soft: #eff6ff;
  --focus-ring: 0 0 0 3px rgb(37 99 235 / 0.35);
  --backdrop: rgb(15 23 42 / 0.45);

  --success: #059669;
  --success-soft: #d1fae5;
  --success-strong: #065f46;
  --info: #2563eb;
  --info-soft: #dbeafe;
  --info-strong: #1e40af;
  --warning: #d97706;
  --warning-soft: #fef3c7;
  --warning-strong: #92400e;
  --danger: #dc2626;
  --danger-soft: #fee2e2;
  --danger-strong: #991b1b;

  /* Shell */
  --sidebar-w: 248px;
  --sidebar-w-collapsed: 68px;
  --header-h: 60px;
  --filter-h: 52px;
  --sidebar-bg: var(--gray-900);
  --sidebar-text: var(--gray-300);
  --sidebar-hover: rgb(255 255 255 / 0.06);
  --sidebar-active: rgb(255 255 255 / 0.1);
  --sidebar-divider: rgb(255 255 255 / 0.08);
  --content-max: 1440px;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

html,
body {
  margin: 0;
}

* {
  margin: 0;
  padding: 0;
}

body {
  font-family: var(--font-sans);
  font-size: var(--text-base);
  line-height: var(--leading);
  background: var(--bg-app);
  color: var(--text-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
  border-radius: var(--radius-sm);
}

/* ------------------------------------------------------------------
   Shell
   ------------------------------------------------------------------ */
.shell {
  display: grid;
  min-height: 100vh;
  transition: grid-template-columns 0.2s ease;
}
.shell--expanded { grid-template-columns: var(--sidebar-w) minmax(0, 1fr); }
.shell--rail { grid-template-columns: var(--sidebar-w-collapsed) minmax(0, 1fr); }
.shell--phone { grid-template-columns: minmax(0, 1fr); }

/* Grid cell that reserves the sidebar width, even when the sidebar itself is a fixed overlay. */
.shell-side { min-width: 0; }
.shell--phone .shell-side { display: contents; }

.shell-main {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.shell-header {
  position: sticky;
  top: 0;
  z-index: 20;
  height: var(--header-h);
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 0 var(--space-8);
  background: rgb(255 255 255 / 0.9);
  backdrop-filter: saturate(180%) blur(8px);
  border-bottom: 1px solid var(--border);
}
.shell-title {
  font-size: var(--text-md);
  font-weight: 600;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.shell-header-actions {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.shell-content {
  flex: 1;
  width: 100%;
  max-width: var(--content-max);
  margin: 0 auto;
  padding: var(--space-6) var(--space-8) var(--space-12);
}

.shell-backdrop {
  position: fixed;
  inset: 0;
  z-index: 39;
  background: var(--backdrop);
}

@media (max-width: 767px) {
  .shell-header,
  .shell-content {
    padding-left: var(--space-4);
    padding-right: var(--space-4);
  }
}

@media (prefers-reduced-motion: reduce) {
  .shell { transition: none; }
}

/* ------------------------------------------------------------------
   Shared component classes
   ------------------------------------------------------------------ */
.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: 0;
  border-radius: var(--radius-md);
  background: none;
  color: var(--text-muted);
  cursor: pointer;
}
.icon-btn:hover { background: var(--gray-100); color: var(--text); }
.icon-btn svg { width: 20px; height: 20px; }

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  height: 36px;
  padding: 0 var(--space-4);
  border-radius: var(--radius-md);
  border: 1px solid transparent;
  font: inherit;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s;
}
.btn-primary { background: var(--accent); color: var(--on-accent); }
.btn-primary:hover { background: var(--accent-hover); }
.btn-secondary { background: var(--bg-surface); color: var(--text); border-color: var(--border); }
.btn-secondary:hover { background: var(--gray-50); }
.btn-ghost { background: none; color: var(--text-muted); }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }

/* Page description (the page title itself lives in the shell header) */
.page-header { margin-bottom: var(--space-6); }
.page-header p { color: var(--text-muted); font-size: var(--text-base); }

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-4);
}

/* Cards */
.card {
  background: var(--bg-surface);
  border-radius: var(--radius-lg);
  padding: var(--space-5);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  margin-bottom: var(--space-4);
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--border);
}
.card-title {
  font-size: var(--text-md);
  font-weight: 600;
  color: var(--text);
}

/* KPI tiles */
.stat-card {
  background: var(--bg-surface);
  padding: var(--space-5);
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}
.stat-label {
  color: var(--text-muted);
  font-size: var(--text-sm);
  font-weight: 500;
  margin-bottom: var(--space-1);
}
.stat-value {
  font-size: var(--text-xl);
  font-weight: 600;
  color: var(--text);
  line-height: 1.25;
  font-variant-numeric: tabular-nums;
}
.stat-card.warning .stat-value { color: var(--warning); }
.stat-card.success .stat-value { color: var(--success); }
.stat-card.danger .stat-value { color: var(--danger); }
.stat-card.info .stat-value { color: var(--info); }

/* Tables */
.table-container { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
thead {
  background: var(--gray-50);
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}
th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: 600;
  color: var(--text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.04em;
  white-space: nowrap;
}
td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--gray-100);
  color: var(--text-body);
  font-size: var(--text-base);
  font-variant-numeric: tabular-nums;
}
tbody tr { transition: background-color 0.15s ease; }
tbody tr:hover { background: var(--gray-50); }

/* Badges */
.badge {
  display: inline-flex;
  align-items: center;
  height: 22px;
  padding: 0 var(--space-2);
  border-radius: 999px;
  font-size: var(--text-xs);
  font-weight: 600;
  white-space: nowrap;
}
.badge.success, .badge.increasing { background: var(--success-soft); color: var(--success-strong); }
.badge.warning, .badge.medium { background: var(--warning-soft); color: var(--warning-strong); }
.badge.danger, .badge.decreasing, .badge.high { background: var(--danger-soft); color: var(--danger-strong); }
.badge.info, .badge.low { background: var(--info-soft); color: var(--info-strong); }
.badge.stable { background: var(--gray-100); color: var(--gray-600); }

/* States */
.loading {
  text-align: center;
  padding: var(--space-12);
  color: var(--text-muted);
  font-size: var(--text-base);
}
.error {
  background: var(--danger-soft);
  border: 1px solid var(--danger);
  color: var(--danger-strong);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-base);
}
</style>
