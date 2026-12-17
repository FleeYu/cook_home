<script setup>
import { ref } from 'vue'
import { api } from '../api'
import { state, closeModal, toast, submit } from '../store'
import { fmt } from '../utils'

const amount = ref(state.budget?.budget || '')

function save() {
  if (!Number.isFinite(amount.value) || amount.value < 0) return toast('请输入有效金额', true)
  submit(async () => {
    await api('/api/budget', 'PUT', { month: state.month, amount: amount.value })
    return amount.value ? '已设定预算 ¥' + fmt(amount.value) : '已取消预算'
  })
}
</script>

<template>
  <form @submit.prevent="save">
    <h2 id="modal-title">{{ state.month.replace('-', ' 年 ') }} 月伙食预算</h2>
    <div class="form-item">
      <label for="budget">预算金额（元，填 0 取消预算）</label>
      <input id="budget" v-model="amount" type="number" step="0.01" min="0" max="99999999.99" required placeholder="如 2000" />
    </div>
    <button class="btn-primary" :disabled="state.saving">保存预算</button>
    <button type="button" class="btn-ghost" @click="closeModal">取消</button>
  </form>
</template>
