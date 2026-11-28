<script setup>
import { computed } from 'vue'
import { state, openModal } from '../store'
import { fmt } from '../utils'
import IngredientPic from '../components/IngredientPic.vue'

const total = computed(() => state.ingredients.reduce((s, i) => s + i.value, 0))
const gaps = computed(() => state.ingredients.filter((i) => i.stock < 0))
</script>

<template>
  <main>
    <p class="fridge-note">
      冰箱里共 <b>{{ state.ingredients.length }}</b> 种食材，加起来值
      <b style="color: var(--red)">¥{{ fmt(total) }}</b
      ><template v-if="gaps.length">
        ，<span class="warn">有 {{ gaps.length }} 样缺口要补：{{ gaps.map((g) => g.name).join('、') }}</span></template
      >。
    </p>

    <div class="list sheet">
      <div v-for="i in state.ingredients" :key="i.id" class="fridge-row" @click="openModal('ingForm', i)">
        <div class="fridge-main">
          <IngredientPic :name="i.name" :size="40" />
          <div class="fridge-body">
            <div class="fridge-line">
              <span class="name">{{ i.name }}</span>
              <span class="qty" :class="{ 'stock-out': i.stock <= 0 }">
                <span v-if="i.stock < 0" class="stock-out">缺 {{ -i.stock }} </span>
                <span v-else>还剩 {{ i.stock }} {{ i.unit }}</span>
              </span>
              <span class="leaders"></span>
              <span class="price">¥{{ fmt(i.value) }}</span>
            </div>
            <div class="fridge-meta">单价 ¥{{ i.price }}/{{ i.unit }}，{{ i.updated_at }} 记入</div>
          </div>
        </div>
      </div>
      <div v-if="!state.ingredients.length" class="empty">冰箱空空<br />点＋，把买回来的菜记进来</div>
    </div>
  </main>
</template>
