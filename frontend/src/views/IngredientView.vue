<script setup>
import { computed, ref } from 'vue'
import { state, openModal } from '../store'
import { fmt, fmtPrice } from '../utils'
import IngredientPic from '../components/IngredientPic.vue'
import Icon from '../components/Icon.vue'

const gapsOnly = ref(false)
const search = ref('')
const total = computed(() => state.ingredients.reduce((s, i) => s + Math.max(i.value, 0), 0))
const gaps = computed(() => state.ingredients.filter(i => i.stock <= 0))
const items = computed(() => (gapsOnly.value ? gaps.value : state.ingredients)
  .filter(i => i.name.toLowerCase().includes(search.value.trim().toLowerCase())))
</script>

<template>
  <main class="workspace">
    <div class="heading">
      <h1>我的冰箱</h1>
      <button class="primary" @click="openModal('ingForm')"><Icon name="plus" :size="18" />添加食材</button>
    </div>
    <div class="stats">
      <div>食材种类<strong>{{ state.ingredients.length }} 种</strong></div>
      <div>库存价值<strong>¥{{ fmt(total) }}</strong></div>
      <div>待补货<strong :class="{ danger: gaps.length }">{{ gaps.length }} 种</strong></div>
    </div>
    <div class="toolbar">
      <div class="chips">
        <button class="chip" :aria-pressed="!gapsOnly" @click="gapsOnly = false">全部食材</button>
        <button class="chip" :aria-pressed="gapsOnly" @click="gapsOnly = true">待补货</button>
      </div>
      <label class="search">
        <Icon name="search" :size="18" />
        <input v-model="search" type="search" placeholder="搜索食材" aria-label="搜索食材" />
      </label>
    </div>
    <div class="list">
      <button v-for="i in items" :key="i.id" class="list-row" @click="openModal('ingForm', i)">
        <IngredientPic :name="i.name" :size="48" />
        <span class="summary"><b>{{ i.name }}</b><small>¥{{ fmtPrice(i.price) }}/{{ i.unit }} · {{ i.updated_at }} 更新</small></span>
        <span class="stock" :class="{ danger: i.stock <= 0 }">
          {{ i.stock < 0 ? '缺 ' : '' }}{{ Math.abs(i.stock) }} {{ i.unit }}
          <small>{{ i.stock < 0 ? '缺口价值 ' : '' }}¥{{ fmt(Math.abs(i.value)) }}</small>
        </span>
        <Icon name="right" :size="16" />
      </button>
      <div v-if="!items.length" class="empty">
        {{ search ? '没找到这项食材' : gapsOnly ? '暂时没有待补货的食材' : '冰箱空空，记下第一笔采购吧' }}
      </div>
    </div>
  </main>
</template>
