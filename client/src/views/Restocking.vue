<template>
  <div class="restocking">
    <div class="page-header">
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="budget-row">
          <label for="budget-slider" class="budget-label">{{ t('restocking.budgetLabel') }}</label>
          <span class="budget-readout">{{ money(budget) }}</span>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          type="range"
          min="0"
          :max="maxBudget"
          step="10"
          class="budget-slider"
        />
        <div class="budget-hint">{{ t('restocking.maxBudgetNote', { amount: money(maxBudget) }) }}</div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ money(budget) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.recommendedTotal') }}</div>
          <div class="stat-value">{{ money(recommendation ? recommendation.total_cost : 0, 2) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ money(recommendation ? recommendation.remaining_budget : budget, 2) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.leadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: longestLeadTime }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header restock-header">
          <h3 class="card-title">{{ t('restocking.recommendedItems') }} ({{ items.length }})</h3>
          <button class="place-order-btn" :disabled="items.length === 0 || submitting" @click="placeOrder">
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="submitError" class="inline-message inline-error">{{ submitError }}</div>
        <div v-if="placedOrder" class="inline-message inline-success">
          {{ t('restocking.orderPlaced', { orderNumber: placedOrder.order_number, date: formatDate(placedOrder.expected_delivery) }) }}
          <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
        </div>

        <div v-if="fetchError" class="inline-message inline-error">{{ fetchError }}</div>

        <div v-if="items.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.item_sku">
                <td><strong>{{ item.item_sku }}</strong></td>
                <td>{{ item.item_name }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>{{ item.quantity.toLocaleString('en-US') }}</td>
                <td>{{ money(item.unit_cost, 2) }}</td>
                <td><strong>{{ money(item.line_total, 2) }}</strong></td>
                <td>{{ item.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const DEBOUNCE_MS = 250

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const fetchError = ref(null)
    const budget = ref(0)
    // Slider max comes from the API (cost of covering every demand gap); anything above buys nothing more.
    const maxBudget = ref(0)
    const recommendation = ref(null)
    const submitting = ref(false)
    const submitError = ref(null)
    const placedOrder = ref(null)

    let debounceTimer = null
    let requestSeq = 0
    let ready = false

    const items = computed(() => (recommendation.value ? recommendation.value.items : []))

    // The order's lead time is the slowest item.
    const longestLeadTime = computed(() =>
      items.value.reduce((max, i) => Math.max(max, i.lead_time_days), 0)
    )

    // Slider values are USD; formatCurrency handles the JPY conversion for display.
    const money = (amount, decimals = 0) =>
      decimals > 0
        ? formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)
        : formatCurrency(amount, currentCurrency.value)

    const formatDate = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return '-'
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return date.toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
    }

    const fetchRecommendations = async () => {
      // Stale-response guard: only the latest request may update state.
      const seq = ++requestSeq
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (seq !== requestSeq) return
        recommendation.value = data
        fetchError.value = null
      } catch (err) {
        if (seq !== requestSeq) return
        fetchError.value = t('restocking.loadError')
        console.error('Load error:', err)
      }
    }

    const init = async () => {
      try {
        loading.value = true
        error.value = null
        // budget=0 is only used to learn max_budget.
        const data = await api.getRestockRecommendations(0)
        maxBudget.value = data.max_budget
        budget.value = Math.round(data.max_budget / 2 / 10) * 10
        await fetchRecommendations()
        ready = true
      } catch (err) {
        error.value = t('restocking.loadError')
        console.error('Load error:', err)
      } finally {
        loading.value = false
      }
    }

    watch(budget, () => {
      if (!ready) return
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(fetchRecommendations, DEBOUNCE_MS)
    })

    const placeOrder = async () => {
      if (items.value.length === 0 || submitting.value) return
      // Cancel any pending debounced fetch so the order matches what is displayed.
      clearTimeout(debounceTimer)
      submitting.value = true
      submitError.value = null
      placedOrder.value = null
      try {
        placedOrder.value = await api.createRestockingOrder({
          items: items.value.map(i => ({ item_sku: i.item_sku, quantity: i.quantity })),
          budget: recommendation.value.budget
        })
        await fetchRecommendations()
      } catch (err) {
        submitError.value = (err.response && err.response.data && err.response.data.detail) || t('restocking.submitError')
      } finally {
        submitting.value = false
      }
    }

    onMounted(init)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      loading,
      error,
      fetchError,
      budget,
      maxBudget,
      recommendation,
      items,
      longestLeadTime,
      submitting,
      submitError,
      placedOrder,
      money,
      formatDate,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: var(--space-5);
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: var(--space-3);
}

.budget-label {
  font-size: var(--text-base);
  font-weight: 600;
  color: var(--text);
}

.budget-readout {
  font-size: var(--text-xl);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--text);
}

.budget-slider {
  width: 100%;
  accent-color: var(--accent);
}

.budget-hint {
  margin-top: var(--space-2);
  font-size: var(--text-sm);
  color: var(--text-muted);
}

.restock-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.place-order-btn {
  background: var(--accent);
  color: var(--on-accent);
  border: none;
  border-radius: var(--radius-md);
  height: 36px;
  padding: 0 var(--space-4);
  font-size: var(--text-base);
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--accent-hover);
}

.place-order-btn:disabled {
  background: var(--gray-300);
  cursor: not-allowed;
}

.inline-message {
  margin: 0 var(--space-6) var(--space-4);
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-sm);
  font-size: var(--text-base);
}

.inline-success {
  background: var(--success-soft);
  color: var(--success-strong);
}

.inline-success a {
  margin-left: var(--space-2);
  color: var(--accent);
  font-weight: 600;
}

.inline-error {
  background: var(--danger-soft);
  color: var(--danger-strong);
}

.empty-state {
  padding: var(--space-8) var(--space-6);
  text-align: center;
  color: var(--text-muted);
}
</style>
