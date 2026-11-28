<script setup>
import { computed, onMounted } from 'vue'
import { TAB_META, state, switchTab, openModal } from './store'
import MenuView from './views/MenuView.vue'
import IngredientView from './views/IngredientView.vue'
import BudgetView from './views/BudgetView.vue'
import DishDetailModal from './components/DishDetailModal.vue'
import DishFormModal from './components/DishFormModal.vue'
import IngredientFormModal from './components/IngredientFormModal.vue'
import BudgetFormModal from './components/BudgetFormModal.vue'

const tabs = Object.entries(TAB_META).map(([key, m]) => ({ key, seal: m.seal, label: m.label }))
const meta = computed(() => TAB_META[state.tab])
const subtitle = computed(() => meta.value.sub(state))

const MODALS = {
  dishDetail: DishDetailModal,
  dishForm: DishFormModal,
  ingForm: IngredientFormModal,
  budgetForm: BudgetFormModal,
}
const modalComponent = computed(() => MODALS[state.modal?.type])

const FAB = { menu: 'dishForm', ingredient: 'ingForm', budget: 'budgetForm' }
const fabAction = () => openModal(FAB[state.tab])

onMounted(() => switchTab('menu'))
</script>

<template>
  <div id="app">
    <header id="topbar">
      <h1>{{ meta.title }}</h1>
      <svg class="board-underline" :key="state.tab" viewBox="0 0 128 8" aria-hidden="true">
        <path d="M2 5 C 34 1.5, 64 7.5, 126 3.5" />
      </svg>
      <p :key="'s' + state.tab">{{ subtitle }}</p>
    </header>

    <MenuView v-show="state.tab === 'menu'" />
    <IngredientView v-show="state.tab === 'ingredient'" />
    <BudgetView v-show="state.tab === 'budget'" />

    <button id="fab" aria-label="添加" @click="fabAction">＋</button>

    <nav id="tabbar">
      <button
        v-for="t in tabs"
        :key="t.key"
        class="tab-btn"
        :class="{ active: state.tab === t.key }"
        @click="switchTab(t.key)"
      >
        <span class="seal">{{ t.seal }}</span>{{ t.label }}
      </button>
    </nav>

    <div id="modal-mask" v-if="state.modal" @click.self="state.modal = null">
      <div id="modal-sheet">
        <div id="modal-handle"></div>
        <component :is="modalComponent" :key="state.modal.type + (state.modal.data?.id ?? '')" />
      </div>
    </div>

    <div id="toast" v-show="state.toast.show" :class="{ err: state.toast.err }">{{ state.toast.msg }}</div>
  </div>
</template>
