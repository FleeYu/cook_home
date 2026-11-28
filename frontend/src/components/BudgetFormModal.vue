<script setup>
import { ref } from 'vue'
import { api } from '../api'
import { state, closeModal, toast, refresh, cnMonth } from '../store'
import { fmt } from '../utils'

const amount = ref(state.budget?.budget ? String(state.budget.budget) : '')

async function save() {
  const value = parseFloat(amount.value)
  if (isNaN(value) || value < 0) return toast('请输入有效金额', true)
  try {
    await api('/api/budget', 'PUT', { month: state.month, amount: value })
    closeModal()
    toast(`已设定预算 ¥${fmt(value)}`)
    refresh('budget')
  } catch (e) {
    toast(e.message, true)
  }
}
</script>

<template>
  <div>
    <h2>{{ cnMonth(state.month) }}的伙食预算</h2>
    <div class="form-item">
      <label>打算花多少（元）</label>
      <input v-model="amount" type="number" step="0.01" min="0" placeholder="如 2000" />
    </div>
    <button class="btn-primary" @click="save">记下预算</button>
    <button class="btn-ghost" @click="closeModal">先不记</button>
  </div>
</template>
