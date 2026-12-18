<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { state, switchTab, closeModal, refresh, openModal, cartCount, cartTotal } from './store'
import { fmt } from './utils'
import Icon from './components/Icon.vue'
import MenuView from './views/MenuView.vue'
import IngredientView from './views/IngredientView.vue'
import BudgetView from './views/BudgetView.vue'
import DishDetailModal from './components/DishDetailModal.vue'
import DishFormModal from './components/DishFormModal.vue'
import IngredientFormModal from './components/IngredientFormModal.vue'
import BudgetFormModal from './components/BudgetFormModal.vue'
import CartModal from './components/CartModal.vue'

const tabs = { menu: '菜单', ingredient: '冰箱', budget: '账本' }
const modals = {
  dishDetail: DishDetailModal,
  dishForm: DishFormModal,
  ingForm: IngredientFormModal,
  budgetForm: BudgetFormModal,
  cart: CartModal,
}
const count = computed(() => cartCount())
const total = computed(() => cartTotal())
const today = new Date().toLocaleDateString('zh-CN', { month: 'long', day: 'numeric', weekday: 'long' })
const dialog = ref(null)
watch(() => state.modal, (modal) => {
  if (!modal) return dialog.value.close()
  if (!dialog.value.open) dialog.value.showModal()
  dialog.value.scrollTop = 0
}, { flush: 'post' })

onMounted(() => refresh('menu'))
</script>

<template>
  <header class="topbar">
    <div class="container header-inner">
      <div class="brand"><img src="/kitchen/pot.svg" alt="" width="42" height="42" />Paper Kitchen</div>
      <nav aria-label="主导航">
        <button v-for="(label, tab) in tabs" :key="tab" :aria-current="tab === state.tab ? 'page' : null"
                @click="switchTab(tab)">
          <Icon :name="tab" :size="22" />{{ label }}
        </button>
      </nav>
      <div class="date"><Icon name="calendar" :size="18" />{{ today }}</div>
    </div>
  </header>

  <div class="container content">
    <div v-if="state.error[state.tab]" class="notice" role="alert">
      {{ state.error[state.tab] }}
      <button class="link-btn" @click="refresh(state.tab)">重试</button>
    </div>
    <div v-else-if="!state.loaded[state.tab]" role="status" class="empty">正在加载{{ tabs[state.tab] }}…</div>
    <div v-show="state.loaded[state.tab] && !state.error[state.tab]">
      <MenuView v-show="state.tab === 'menu'" />
      <IngredientView v-show="state.tab === 'ingredient'" />
      <BudgetView v-show="state.tab === 'budget'" />
    </div>
  </div>

  <button v-if="count" class="cart-fab" aria-label="打开购物车" @click="openModal('cart')">
    <span class="cart-ico"><Icon name="cart" :size="23" /><b class="badge">{{ count }}</b></span>
    <span class="sum">合计 <b>¥{{ fmt(total) }}</b></span>
    <span class="go">去结算</span>
  </button>

  <dialog ref="dialog" aria-labelledby="modal-title" @cancel.prevent="closeModal" @click.self="closeModal">
    <div v-if="state.modal" class="sheet">
      <button class="close" aria-label="关闭" @click="closeModal"><Icon name="close" /></button>
      <component :is="modals[state.modal.type]" :key="state.modal.type + (state.modal.data?.id ?? '')" />
    </div>
  </dialog>
  <Teleport v-if="dialog" :to="state.modal ? dialog : 'body'">
    <div v-if="state.toast.show" role="status" class="toast" :class="{ err: state.toast.err }">{{ state.toast.msg }}</div>
  </Teleport>
</template>
