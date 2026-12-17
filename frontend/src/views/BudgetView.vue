<script setup>
import { computed } from 'vue'
import { state, openModal, setMonth, shiftMonth, deleteOrder } from '../store'
import { fmtMoney, curMonth } from '../utils'
import Icon from '../components/Icon.vue'

const budget = computed(() => state.budget)
const pct = computed(() => budget.value.budget ? budget.value.spent / budget.value.budget * 100 : 0)
</script>

<template>
  <main v-if="budget" class="workspace">
    <div class="heading">
      <h1>伙食账本</h1>
      <button class="primary" @click="openModal('budgetForm')">
        <Icon name="edit" :size="17" />{{ budget.budget ? '调整预算' : '设置预算' }}
      </button>
    </div>
    <div class="month-bar">
      <button aria-label="上一月" @click="shiftMonth(-1)"><Icon name="left" :size="16" /></button>
      <b>{{ state.month.replace('-', ' 年 ') }} 月</b>
      <button aria-label="下一月" @click="shiftMonth(1)"><Icon name="right" :size="16" /></button>
      <button v-if="state.month !== curMonth()" class="link-btn" @click="setMonth(curMonth())">回到本月</button>
    </div>
    <div class="stats">
      <div>当月预算<strong>{{ budget.budget ? '¥' + fmtMoney(budget.budget) : '未设置' }}</strong></div>
      <div>已花费<strong>¥{{ fmtMoney(budget.spent) }}</strong></div>
      <div>{{ pct > 100 ? '超出预算' : '剩余可用' }}
        <strong :class="{ danger: pct > 100 }">{{ budget.budget ? '¥' + fmtMoney(Math.abs(budget.remaining)) : '—' }}</strong>
      </div>
      <div v-if="budget.budget" class="progress">
        <progress :value="Math.min(pct, 100)" max="100" aria-label="预算使用比例" />已用 {{ +pct.toFixed(1) }}%
      </div>
    </div>
    <h2 class="section-title">点餐记录 <small>{{ budget.orders.length }} 笔</small></h2>
    <div class="list">
      <div v-for="o in budget.orders" :key="o.id" class="list-row">
        <span class="summary">
          <b>{{ o.dish_name }} × {{ o.quantity }}</b>
          <small>{{ o.ordered_at }}{{ o.note ? ' · ' + o.note : '' }}</small>
        </span>
        <b>¥{{ fmtMoney(o.cost) }}</b>
        <button class="link-btn" :disabled="state.saving" @click="deleteOrder(o)">撤销</button>
      </div>
      <div v-if="!budget.orders.length" class="empty">这个月还没有点餐记录</div>
    </div>
  </main>
</template>
