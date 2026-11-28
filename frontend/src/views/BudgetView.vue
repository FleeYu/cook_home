<script setup>
import { computed } from 'vue'
import { state, openModal, shiftMonth, deleteOrder, cnMonth } from '../store'
import { fmtMoney } from '../utils'

const monthLabel = computed(() => cnMonth(state.month))
const hasBudget = computed(() => (state.budget?.budget ?? 0) > 0)
const pct = computed(() => {
  if (!hasBudget.value) return 0
  return Math.min(100, (state.budget.spent / state.budget.budget) * 100)
})
const barClass = computed(() => (pct.value >= 100 ? 'over' : pct.value >= 70 ? 'warn' : ''))
const balanceClass = computed(() => {
  if (!hasBudget.value) return ''
  if (state.budget.remaining < 0) return 'red'
  if (pct.value >= 70) return 'ginger'
  return 'green'
})
</script>

<template>
  <main v-if="state.budget">
    <div class="month-bar">
      <button class="month-btn" aria-label="上一月" @click="shiftMonth(-1)">‹</button>
      <span>{{ monthLabel }}</span>
      <button class="month-btn" aria-label="下一月" @click="shiftMonth(1)">›</button>
    </div>

    <div class="ledger">
      <div class="ledger-row">
        <span class="label">这个月伙食预算</span><span class="leaders"></span>
        <span class="amount">¥{{ fmtMoney(state.budget.budget) }}</span>
      </div>
      <div class="ledger-row">
        <span class="label">已经花掉</span><span class="leaders"></span>
        <span class="amount red">¥{{ fmtMoney(state.budget.spent) }}</span>
      </div>
      <div class="ledger-row balance">
        <span class="label">还剩可用</span><span class="leaders"></span>
        <button class="link-btn" @click="openModal('budgetForm')">{{ hasBudget ? '调整' : '记一笔预算' }}</button>
        <span class="amount" :class="balanceClass">
          ¥{{ fmtMoney(hasBudget ? state.budget.remaining : state.budget.spent) }}
        </span>
      </div>
    </div>
    <div v-if="hasBudget" class="ledger-progress">
      <i :class="barClass" :style="{ width: pct + '%' }"></i>
    </div>

    <h2 class="section-title">这个月的点菜记录</h2>
    <div class="list sheet">
      <div v-for="o in state.budget.orders" :key="o.id" class="record-row" @click="deleteOrder(o)">
        <div class="record-line">
          <span class="name">{{ o.dish_name }} ×{{ o.quantity }}</span>
          <span class="leaders"></span>
          <span class="price">¥{{ fmtMoney(o.cost) }}</span>
        </div>
        <div class="record-meta">{{ o.ordered_at }}{{ o.note ? '，' + o.note : '' }}，点这行可撤销</div>
      </div>
      <div v-if="!state.budget.orders.length" class="empty">这个月还没有点菜记录<br />去菜单里挑一道吧</div>
    </div>
  </main>
</template>
