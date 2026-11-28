<script setup>
import { computed } from 'vue'
import { state, openModal } from '../store'
import { fmt } from '../utils'
import IngredientPic from '../components/IngredientPic.vue'

const cats = computed(() => ['全部', ...state.categories])
const filtered = computed(() =>
  state.dishes.filter((d) => state.category === '全部' || d.category === state.category)
)
const CAT_MARK = { 荤菜: '荤', 素菜: '素', 汤类: '汤', 主食: '饭', 其他: '其他' }
const preview = (d) => d.ingredients.map((i) => `${i.name}×${i.quantity}${i.unit}`).join('，')
</script>

<template>
  <main>
    <div class="chips">
      <button
        v-for="c in cats"
        :key="c"
        class="chip"
        :class="{ active: state.category === c }"
        @click="state.category = c"
      >
        {{ c }}
      </button>
    </div>

    <div class="list sheet">
      <div v-for="d in filtered" :key="d.id" class="menu-row" @click="openModal('dishDetail', d)">
        <div class="menu-main">
          <img v-if="d.image" :src="'/uploads/' + d.image" class="menu-pic" alt="" />
          <IngredientPic v-else :name="d.name" :size="44" />
          <div class="menu-body">
            <div class="menu-line">
              <span v-if="state.category === '全部'" class="cat-mark">〔{{ CAT_MARK[d.category] || '其他' }}〕</span>
              <span class="name">{{ d.name }}</span>
              <span class="leaders"></span>
              <span class="price">¥{{ fmt(d.cost) }}</span>
            </div>
            <div class="menu-sub">{{ preview(d) || '还没配食材，点开补上' }}</div>
          </div>
        </div>
      </div>
      <div v-if="!filtered.length" class="empty">菜单还空着<br />点右下角＋，写第一道菜</div>
    </div>
  </main>
</template>
