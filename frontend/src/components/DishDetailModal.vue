<script setup>
import { ref } from 'vue'
import { state, placeOrder, deleteDish, openModal } from '../store'
import { fmt, fmtPrice } from '../utils'

const dish = state.modal.data
const qty = ref(1)
const dec = () => (qty.value = Math.max(1, qty.value - 1))
const inc = () => (qty.value = Math.min(99, qty.value + 1))
</script>

<template>
  <div>
    <h2>
      {{ dish.name }}
      <button class="link-btn" style="float: right; color: var(--sub)" @click="deleteDish(dish)">划掉</button>
      <button class="link-btn" style="float: right" @click="openModal('dishForm', dish)">改一改</button>
    </h2>
    <p v-if="dish.description" class="desc">{{ dish.description }}</p>
    <img v-if="dish.image" :src="'/uploads/' + dish.image" class="dish-hero" alt="" />

    <table class="detail-table">
      <tr>
        <th>用到的食材</th><th class="num">用量</th><th class="num">单价</th><th class="num">小计</th>
      </tr>
      <tr v-for="i in dish.ingredients" :key="i.ingredient_id">
        <td>{{ i.name }} <span v-if="i.stock < i.quantity" class="stock-out">库存不够</span></td>
        <td class="num">{{ i.quantity }} {{ i.unit }}</td>
        <td class="num">{{ fmtPrice(i.price) }}/{{ i.unit }}</td>
        <td class="num">{{ fmt(i.subtotal) }}</td>
      </tr>
      <tr v-if="!dish.ingredients.length">
        <td colspan="4" style="color: var(--sub)">还没配食材明细，点「改一改」补上</td>
      </tr>
      <tr class="total-row">
        <td>做一份要花</td>
        <td colspan="3" class="num price">¥{{ fmt(dish.cost) }}</td>
      </tr>
    </table>

    <div class="btn-row" style="justify-content: space-between; align-items: center">
      <div class="stepper">
        <button aria-label="减一份" @click="dec">−</button><b>{{ qty }}</b><button aria-label="加一份" @click="inc">＋</button>
      </div>
      <button class="btn-primary" style="width: auto; padding: 12px 26px; letter-spacing: 4px" @click="placeOrder(dish, qty)">
        就吃这道
      </button>
    </div>
  </div>
</template>
