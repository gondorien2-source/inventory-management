import { ref, onMounted, onBeforeUnmount } from 'vue'

// Keep these two breakpoints in sync with the media queries in App.vue and AppSidebar.vue.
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
