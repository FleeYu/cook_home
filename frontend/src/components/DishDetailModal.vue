<script setup>
import { computed, ref } from 'vue'
import { state, placeOrder, deleteDish, openModal, closeModal, addToCart } from '../store'
import { fmt, fmtPrice } from '../utils'
import DishPhoto from './DishPhoto.vue'
import Icon from './Icon.vue'

const dish = state.modal.data
const qty = ref(1)
const note = ref('')
// 用量保留两位、单价四位，先用整数累加，最后按分取整。
const rows = computed(() => dish.ingredients.map(i => {
  const units = Math.round(i.quantity * 100) * qty.value
  return {
    ...i, amount: units / 100,
    missing: (units - Math.round(i.stock * 100)) / 100,
    cost: units * Math.round(i.price * 10000),
  }
}))
const money = cost => fmt(Math.round(cost / 10000) / 100)
const total = computed(() => money(rows.value.reduce((sum, r) => sum + r.cost, 0)))
const canOrder = computed(() => rows.value.length > 0 && rows.value.every(r => r.missing <= 0))
const steps = computed(() => (dish.steps || '').split('\n').map(s => s.trim()).filter(Boolean))

function add() {
  if (addToCart(dish, qty.value)) closeModal()
}
</script>

<template>
  <div>
    <h2 id="modal-title">{{ dish.name }}</h2>
    <div class="actions">
      <button class="link-btn" @click="openModal('dishForm', dish)">编辑菜品</button>
      <button class="link-btn muted" @click="deleteDish(dish)">删除</button>
    </div>
    <DishPhoto :dish="dish" />
    <p v-if="dish.description" class="desc">{{ dish.description }}</p>
    <section v-if="steps.length" class="steps">
      <h3>做法步骤</h3>
      <ol>
        <li v-for="(s, i) in steps" :key="i">{{ s }}</li>
      </ol>
    </section>
    <table v-if="rows.length" class="detail-table">
      <thead>
        <tr><th>食材</th><th>{{ qty }} 份用量</th><th>单价</th><th>小计</th></tr>
      </thead>
      <tbody>
        <tr v-for="i in rows" :key="i.ingredient_id">
          <td>{{ i.name }}<small v-if="i.missing > 0" class="danger">缺 {{ i.missing }} {{ i.unit }}</small></td>
          <td>{{ i.amount }} {{ i.unit }}</td>
          <td>¥{{ fmtPrice(i.price) }}/{{ i.unit }}</td>
          <td>¥{{ money(i.cost) }}</td>
        </tr>
      </tbody>
    </table>
    <p v-else class="desc danger">还没添加食材，请先补充菜谱再点餐。</p>
    <input v-model.trim="note" class="note" placeholder="点餐备注（选填）" aria-label="点餐备注" maxlength="200" />
    <div class="order-row">
      <div class="stepper">
        <button aria-label="减一份" :disabled="qty === 1" @click="qty--"><Icon name="minus" /></button>
        <b>{{ qty }}</b>
        <button aria-label="加一份" :disabled="qty === 99" @click="qty++"><Icon name="plus" /></button>
      </div>
      <button class="primary" :disabled="state.saving || !canOrder" @click="add">
        <Icon name="cart" :size="19" />{{ canOrder ? `加入购物车 ¥${total}` : (rows.length ? '食材不足' : '请先补充食材') }}
      </button>
    </div>
    <button v-if="canOrder" class="link-btn direct-order" :disabled="state.saving" @click="placeOrder(dish, qty, note)">
      不想凑单？直接点餐并记账
    </button>
  </div>
</template>
