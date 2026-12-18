<script setup>
import { computed, ref } from 'vue'
import { state, openModal, addToCart } from '../store'
import { fmt } from '../utils'
import DishPhoto from '../components/DishPhoto.vue'
import Icon from '../components/Icon.vue'

const icons = { 荤菜: 'poultry_leg', 素菜: 'leafy_green', 汤类: 'pot_of_food', 主食: 'cooked_rice', 其他: 'dumpling' }
const ready = d => d.ingredients.length && d.ingredients.every(i => i.stock >= i.quantity)
const available = computed(() => state.dishes.filter(ready))
const filtered = computed(() => {
  const term = state.search.trim().toLowerCase()
  return state.dishes.filter(d =>
    (state.category === '全部' || d.category === state.category) &&
    [d.name, ...d.ingredients.map(i => i.name)].some(name => name.toLowerCase().includes(term))
  )
})
function clearFilters() {
  state.category = '全部'
  state.search = ''
}
const lastPick = ref(null)
function choose() {
  const pool = available.value.length ? available.value : state.dishes
  const choices = pool.length > 1 ? pool.filter(d => d.id !== lastPick.value) : pool
  const dish = choices[Math.floor(Math.random() * choices.length)]
  lastPick.value = dish.id
  openModal('dishDetail', dish)
}
</script>

<template>
  <main>
    <section class="hero">
      <img class="hero-photo" src="/kitchen/cat-photo.png" width="681" height="819" alt="歪头坐着的灰白猫" />
      <h1>今天吃什么？<svg viewBox="0 0 140 12" aria-hidden="true"><path d="M2 10Q54 -3 138 6Q77 5 7 12Z" /></svg></h1>
      <p v-if="state.dishes.length">共 <b>{{ state.dishes.length }}</b> 道家常菜，<b>{{ available.length }}</b> 道食材齐全</p>
      <p v-else>把家人爱吃的菜记下来吧</p>
      <button v-if="state.dishes.length" class="primary random" @click="choose">
        <Icon name="dice" />帮我选一道
      </button>
      <button v-else class="primary" @click="openModal('dishForm')"><Icon name="plus" />添加第一道菜</button>
    </section>

    <div class="toolbar">
      <div class="chips" role="group" aria-label="菜品分类">
        <button v-for="c in ['全部', ...state.categories]" :key="c" class="chip"
                :aria-pressed="state.category === c" @click="state.category = c">
          <Icon v-if="c === '全部'" name="all" :size="16" />
          <img v-else :src="'/emoji/' + icons[c] + '_3d.png'" width="21" height="21" alt="" />
          {{ c }}
        </button>
      </div>
      <label class="search">
        <Icon name="search" :size="18" />
        <input v-model="state.search" type="search" placeholder="搜索菜名或食材" aria-label="搜索菜名或食材" />
      </label>
      <button class="primary" @click="openModal('dishForm')"><Icon name="plus" :size="18" />添加菜品</button>
    </div>

    <section class="menu-grid" aria-label="菜品">
      <button v-for="d in filtered" :key="d.id" class="dish-card" @click="openModal('dishDetail', d)">
        <DishPhoto :dish="d" />
        <span class="tag" :data-category="d.category">{{ d.category }}</span>
        <span class="dish-info">
          <span class="dish-name">{{ d.name }}</span>
          <span class="ingredients">{{ d.ingredients.map(i => i.name).join(' · ') || '待添加食材' }}</span>
          <span class="dish-footer">
            <span class="price"><small>¥</small>{{ fmt(d.cost) }}</span><span class="unit">/ 份</span>
            <span v-if="d.ingredients.length && !ready(d)" class="shortage">缺食材</span>
            <span class="add" title="加入购物车" @click.stop="addToCart(d, 1)"><Icon name="plus" :size="22" /></span>
          </span>
        </span>
      </button>
    </section>
    <div v-if="!filtered.length" class="empty">
      <template v-if="state.dishes.length">没有符合条件的菜品 <button class="link-btn" @click="clearFilters">查看全部</button></template>
      <template v-else>菜单还空着，可以先到冰箱添加食材，再搭配菜谱。</template>
    </div>
  </main>
</template>
