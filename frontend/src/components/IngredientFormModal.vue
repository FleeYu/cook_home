<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { api } from '../api'
import { state, closeModal, toast, submit, deleteIngredient } from '../store'
import { fmtPrice } from '../utils'

const item = state.modal.data
const form = reactive({
  name: item?.name || '',
  unit: item?.unit || '克',
  total: '',
  qty: '',
  stock: item?.stock ?? '',
})
const stockTouched = ref(!!item)
const unitPrice = computed(() => form.total > 0 && form.qty > 0 ? form.total / form.qty : null)
watch(() => form.qty, (q) => {
  if (!stockTouched.value) form.stock = q
})

function save() {
  const name = form.name.trim()
  if (!name || !form.unit.trim()) return toast('请填写名称和计量单位', true)
  const keepPrice = item && form.total === '' && form.qty === ''
  if (!keepPrice && !unitPrice.value) return toast('请同时填写采购金额和数量', true)
  const price = keepPrice ? item.price : unitPrice.value
  if (!keepPrice && price < 0.00005) return toast('单价太低，请调整计量单位', true)
  const body = { name, unit: form.unit.trim(), price, stock: form.stock }
  submit(async () => {
    await api(item ? '/api/ingredients/' + item.id : '/api/ingredients', item ? 'PUT' : 'POST', body)
    return '已保存「' + name + '」'
  })
}
</script>

<template>
  <form @submit.prevent="save">
    <h2 id="modal-title">{{ item ? '编辑食材' : '添加食材' }}</h2>
    <div class="form-grid">
      <div class="form-item">
        <label for="ingredient-name">名称</label>
        <input id="ingredient-name" v-model="form.name" required maxlength="64" placeholder="如五花肉" />
      </div>
      <div class="form-item">
        <label for="unit">计量单位</label>
        <input id="unit" v-model="form.unit" required maxlength="16" placeholder="克 / 个 / 毫升" />
      </div>
      <div class="form-item">
        <label for="total">采购金额（元）</label>
        <input id="total" v-model="form.total" type="number" step="0.01" min="0.01" :placeholder="item ? '选填' : '如 32'" />
      </div>
      <div class="form-item">
        <label for="quantity">采购数量（{{ form.unit }}）</label>
        <input id="quantity" v-model="form.qty" type="number" step="0.01" min="0.01" :placeholder="item ? '选填' : '如 1000'" />
      </div>
    </div>
    <p v-if="unitPrice || item" class="buy-preview">
      {{ unitPrice ? '采购单价' : '当前单价' }} ¥{{ fmtPrice(unitPrice ?? item.price) }}/{{ unitPrice ? form.unit : item.unit }}
    </p>
    <div class="form-item">
      <label for="stock">实际库存（{{ form.unit }}，负数表示缺口）</label>
      <input id="stock" v-model="form.stock" type="number" required step="0.01" placeholder="0" @input="stockTouched = true" />
      <button v-if="item && form.qty > 0" type="button" class="link-btn"
              @click="form.stock = +(item.stock + form.qty).toFixed(2)">按原库存加上本次采购</button>
    </div>
    <button class="btn-primary" :disabled="state.saving">保存食材</button>
    <button v-if="item" type="button" class="btn-ghost danger" @click="deleteIngredient(item)">删除食材</button>
    <button v-else type="button" class="btn-ghost" @click="closeModal">取消</button>
  </form>
</template>
