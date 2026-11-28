<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { api } from '../api'
import { state, closeModal, toast, refresh, deleteIngredient } from '../store'
import { fmtPrice } from '../utils'

const item = state.modal.data
const isEdit = !!item

const form = reactive({
  name: item?.name || '',
  unit: item?.unit || '克',
  total: '', // 本次采购总价（元）
  qty: '', // 本次采购数量/重量
  stock: item ? String(item.stock) : '',
})
// 手动改过库存后，不再自动联动采购数量
const stockTouched = ref(isEdit)

/* 单价 = 总价 ÷ 数量；新增时必填，编辑时不填则维持现价 */
const unitPrice = computed(() => {
  const t = parseFloat(form.total)
  const q = parseFloat(form.qty)
  return t > 0 && q > 0 ? t / q : null
})

// 新增时，库存默认等于本次采购数量
watch(
  () => form.qty,
  (q) => {
    if (!stockTouched.value && !isEdit) form.stock = q
  }
)

const previewText = computed(() => {
  if (unitPrice.value !== null) {
    return `算下来 ¥${fmtPrice(unitPrice.value)}/${form.unit || '单位'}${
      !isEdit ? `，入库 ${parseFloat(form.qty)} ${form.unit || '单位'}` : ''
    }`
  }
  return isEdit ? `这次不填价，维持现价 ¥${fmtPrice(item.price)}/${item.unit}` : ''
})

async function save() {
  const name = form.name.trim()
  if (!name) return toast('先给食材起个名', true)
  const hasTotal = form.total !== '' && parseFloat(form.total) > 0
  const hasQty = form.qty !== '' && parseFloat(form.qty) > 0

  let price
  if (hasTotal && hasQty) {
    price = parseFloat(form.total) / parseFloat(form.qty)
  } else if (isEdit && !hasTotal && !hasQty) {
    price = item.price
  } else {
    return toast('总价和数量要一起填，才能算出单价', true)
  }

  const body = {
    name,
    unit: form.unit.trim() || '份',
    price,
    stock: parseFloat(form.stock) || 0,
  }
  try {
    await api(isEdit ? `/api/ingredients/${item.id}` : '/api/ingredients', isEdit ? 'PUT' : 'POST', body)
    closeModal()
    toast(isEdit ? '改好了' : `「${name}」记进了冰箱`)
    refresh('ingredient')
  } catch (e) {
    toast(e.message, true)
  }
}
</script>

<template>
  <div>
    <h2>{{ isEdit ? '改一改「' + item.name + '」' : '记进冰箱' }}</h2>

    <div class="form-grid">
      <div class="form-item">
        <label>名称</label>
        <input v-model="form.name" placeholder="如：五花肉" />
      </div>
      <div class="form-item">
        <label>计量单位</label>
        <input v-model="form.unit" placeholder="克 / 个 / 毫升" />
      </div>
    </div>

    <div class="form-grid">
      <div class="form-item">
        <label>买的时候花了多少（元）</label>
        <input v-model="form.total" type="number" step="0.01" min="0" :placeholder="isEdit ? '不填则维持现价' : '如 32'" />
      </div>
      <div class="form-item">
        <label>一共多重（{{ form.unit || '按单位' }}）</label>
        <input v-model="form.qty" type="number" step="0.1" min="0" :placeholder="isEdit ? '不填则维持现价' : '如 1000'" />
      </div>
    </div>

    <p v-if="previewText" class="buy-preview">{{ previewText }}</p>

    <div class="form-item">
      <label>
        现在冰箱里有多少（{{ form.unit || '单位' }}，负数表示缺口）
        <button
          v-if="isEdit"
          class="link-btn"
          style="margin-left: 8px"
          @click="
            stockTouched = true;
            form.stock = String((parseFloat(form.stock) || 0) + (parseFloat(form.qty) || 0));
          "
        >
          把这次采购并入库存
        </button>
      </label>
      <input v-model="form.stock" type="number" step="0.1" placeholder="0" @input="stockTouched = true" />
    </div>

    <button class="btn-primary" @click="save">记好了</button>
    <button v-if="isEdit" class="btn-ghost" style="color: var(--danger)" @click="deleteIngredient(item)">
      从冰箱去掉
    </button>
    <button v-else class="btn-ghost" @click="closeModal">先不记</button>
  </div>
</template>
