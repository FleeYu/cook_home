<script setup>
import { computed, ref } from 'vue'
import { state, closeModal, switchTab, clearCart, setCartQuantity, removeFromCart, checkout, cartCount, cartTotal } from '../store'
import { fmt } from '../utils'
import DishPhoto from './DishPhoto.vue'
import Icon from './Icon.vue'

const note = ref('')
const items = computed(() =>
  state.cart
    .map(row => ({ ...row, dish: state.dishes.find(d => d.id === row.dish_id) }))
    .filter(row => row.dish)
)
const total = computed(() => cartTotal())

function goMenu() {
  closeModal()
  switchTab('menu')
}
function clearAll() {
  if (confirm('确定清空购物车？')) clearCart()
}
</script>

<template>
  <div>
    <h2 id="modal-title">购物车 <small class="muted">{{ cartCount() }} 份</small></h2>
    <template v-if="items.length">
      <div class="cart-list">
        <div v-for="row in items" :key="row.dish_id" class="cart-row">
          <div class="cart-thumb"><DishPhoto :dish="row.dish" /></div>
          <div class="cart-main">
            <div class="cart-head">
              <b>{{ row.dish.name }}</b>
              <button class="cart-del" :aria-label="'移除' + row.dish.name" :disabled="state.saving"
                      @click="removeFromCart(row.dish_id)">
                <Icon name="close" :size="15" />
              </button>
            </div>
            <small>
              {{ row.dish.category }} · ¥{{ fmt(row.dish.cost) }}/份
              <span v-if="!row.dish.ingredients.length" class="danger">· 未配食材</span>
            </small>
            <div class="cart-line">
              <div class="stepper cart-stepper">
                <button aria-label="减一份" :disabled="state.saving" @click="setCartQuantity(row.dish_id, row.quantity - 1)">
                  <Icon name="minus" :size="16" />
                </button>
                <b>{{ row.quantity }}</b>
                <button aria-label="加一份" :disabled="state.saving || row.quantity >= 99"
                        @click="setCartQuantity(row.dish_id, row.quantity + 1)">
                  <Icon name="plus" :size="16" />
                </button>
              </div>
              <b>¥{{ fmt(row.dish.cost * row.quantity) }}</b>
            </div>
          </div>
        </div>
      </div>
      <input v-model.trim="note" class="note" placeholder="整单备注（选填）" aria-label="整单备注" maxlength="200" />
      <div class="cart-summary">
        <span>共 <b>{{ cartCount() }}</b> 份 · 合计</span>
        <b class="cart-total">¥{{ fmt(total) }}</b>
      </div>
      <button class="primary cart-submit" :disabled="state.saving" @click="checkout(note)">
        {{ state.saving ? '正在下单…' : `确认下单 ¥${fmt(total)}` }}
      </button>
      <div class="cart-foot">
        <button class="link-btn muted" :disabled="state.saving" @click="clearAll">清空购物车</button>
      </div>
    </template>
    <div v-else class="empty cart-empty">
      购物车还是空的 <button class="link-btn" @click="goMenu">去选菜</button>
    </div>
  </div>
</template>
