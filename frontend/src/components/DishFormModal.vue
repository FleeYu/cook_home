<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { state, closeModal, toast, refresh } from '../store'
import IngredientPic from './IngredientPic.vue'

const dish = state.modal.data
const isEdit = !!dish

const form = reactive({
  name: dish?.name || '',
  category: dish?.category || '其他',
  description: dish?.description || '',
})
const rows = reactive(
  (dish?.ingredients || [{ ingredient_id: '', quantity: '' }]).map((i) => ({
    ingredient_id: String(i.ingredient_id ?? ''),
    quantity: String(i.quantity ?? ''),
  }))
)
const addRow = () => rows.push({ ingredient_id: '', quantity: '' })
const removeRow = (idx) => rows.splice(idx, 1)

// 菜品照片
const file = ref(null)
const previewUrl = ref(null)
const removed = ref(false)
const fileInput = ref(null)
function pick() {
  fileInput.value?.click()
}
function onFile(e) {
  const f = e.target.files?.[0]
  if (!f) return
  file.value = f
  removed.value = false
  previewUrl.value = URL.createObjectURL(f)
}
function removePic() {
  file.value = null
  previewUrl.value = null
  removed.value = true
  if (fileInput.value) fileInput.value.value = ''
}

// 菜谱下拉需要最新食材列表
onMounted(async () => {
  try {
    state.ingredients = (await api('/api/ingredients')).items
  } catch {}
})

async function save() {
  const name = form.name.trim()
  if (!name) return toast('请填写菜名', true)
  const ingredients = rows
    .map((r) => ({ ingredient_id: r.ingredient_id, quantity: parseFloat(r.quantity) || 0 }))
    .filter((r) => r.ingredient_id && r.quantity > 0)
  const body = { name, category: form.category, description: form.description.trim(), ingredients }
  try {
    const resp = await api(isEdit ? `/api/dishes/${dish.id}` : '/api/dishes', isEdit ? 'PUT' : 'POST', body)
    const dishId = resp.id ?? dish.id
    if (file.value) {
      const fd = new FormData()
      fd.append('file', file.value)
      await api(`/api/dishes/${dishId}/image`, 'POST', fd)
    } else if (removed.value && isEdit && dish.image) {
      await api(`/api/dishes/${dishId}/image`, 'DELETE')
    }
    closeModal()
    toast(isEdit ? '改好了' : `「${name}」写进了菜单`)
    refresh('menu')
  } catch (e) {
    toast(e.message, true)
  }
}
</script>

<template>
  <div>
    <h2>{{ isEdit ? '改一改「' + dish.name + '」' : '菜单上写道新菜' }}</h2>

    <div class="form-item">
      <label>菜品照片（可选）</label>
      <div class="img-pick" @click="pick">
        <img v-if="previewUrl" :src="previewUrl" class="img-pick-preview" />
        <img
          v-else-if="isEdit && dish.image && !removed"
          :src="'/uploads/' + dish.image"
          class="img-pick-preview"
        />
        <IngredientPic v-else :name="form.name || '菜'" :size="56" />
        <span class="img-pick-hint">{{
          previewUrl ? '已选好，点这里可以换' : '点这里拍一张 / 选一张'
        }}</span>
        <input ref="fileInput" type="file" accept="image/*" class="img-file-input" @change="onFile" />
      </div>
      <button
        v-if="previewUrl || (isEdit && dish.image && !removed)"
        class="link-btn"
        @click.stop="removePic"
      >
        移除照片
      </button>
    </div>

    <div class="form-item">
      <label>菜名</label>
      <input v-model="form.name" placeholder="如：番茄炒蛋" />
    </div>
    <div class="form-grid">
      <div class="form-item">
        <label>分类</label>
        <select v-model="form.category">
          <option v-for="c in state.categories" :key="c">{{ c }}</option>
        </select>
      </div>
      <div class="form-item">
        <label>备注（可选）</label>
        <input v-model="form.description" placeholder="口味、做法…" />
      </div>
    </div>

    <div class="form-item">
      <label>食材明细（做一份需要的量）</label>
      <div v-for="(r, idx) in rows" :key="idx" class="ing-row">
        <select v-model="r.ingredient_id">
          <option value="" disabled>{{ state.ingredients.length ? '选择食材' : '请先添加食材' }}</option>
          <option v-for="i in state.ingredients" :key="i.id" :value="String(i.id)">
            {{ i.name }}（{{ i.unit }}）
          </option>
        </select>
        <input v-model="r.quantity" type="number" step="0.1" min="0" placeholder="用量" />
        <button class="remove" @click="removeRow(idx)">✕</button>
      </div>
      <button class="link-btn" @click="addRow">＋ 加一种食材</button>
    </div>

    <button class="btn-primary" @click="save">写上菜单</button>
    <button class="btn-ghost" @click="closeModal">取消</button>
  </div>
</template>
