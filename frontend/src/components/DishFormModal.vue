<script setup>
import { onMounted, onUnmounted, reactive, ref } from 'vue'
import { api, uploadUrl } from '../api'
import { state, closeModal, toast, refresh, submit } from '../store'
import IngredientPic from './IngredientPic.vue'
import Icon from './Icon.vue'

const dish = state.modal.data
const form = reactive({
  name: dish?.name || '',
  category: dish?.category || (state.category === '全部' ? '其他' : state.category),
  description: dish?.description || '',
})
const rows = reactive((dish?.ingredients ?? [{ ingredient_id: '', quantity: '' }]).map(i => ({
  ingredient_id: i.ingredient_id, quantity: i.quantity,
})))

const file = ref(null)
const previewUrl = ref('')
const removed = ref(false)
const fileInput = ref(null)
function resetPhoto() {
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  previewUrl.value = ''
  file.value = null
  removed.value = true
  fileInput.value.value = ''
}
function onFile(e) {
  const f = e.target.files?.[0]
  if (!f) return
  if (f.size >= 12 * 1024 * 1024 || !/\.(jpe?g|png|webp)$/i.test(f.name)) {
    e.target.value = ''
    return toast('请选用小于 12 MB 的 JPG、PNG 或 WebP 图片', true)
  }
  resetPhoto()
  file.value = f
  removed.value = false
  previewUrl.value = URL.createObjectURL(f)
}
onUnmounted(() => { if (previewUrl.value) URL.revokeObjectURL(previewUrl.value) })
onMounted(() => refresh('ingredient'))

// 照片单独上传。照片失败时保留菜品 ID，重试时只更新原菜品。
let savedId = dish?.id
function save() {
  const name = form.name.trim()
  if (!name) return toast('请填写菜名', true)
  const ingredients = rows.filter(r => r.ingredient_id || r.quantity !== '')
  if (ingredients.some(r => !r.ingredient_id || !(r.quantity > 0))) {
    return toast('请选择食材并填写用量，或移除未填完的行', true)
  }
  if (new Set(ingredients.map(i => i.ingredient_id)).size !== ingredients.length) {
    return toast('同一种食材只能添加一次', true)
  }
  const body = { name, category: form.category, description: form.description.trim(), ingredients }
  submit(async () => {
    const resp = await api(savedId ? '/api/dishes/' + savedId : '/api/dishes', savedId ? 'PUT' : 'POST', body)
    savedId = resp.id
    if (state.category !== body.category) state.category = '全部'
    state.search = ''
    try {
      if (file.value) {
        const fd = new FormData()
        fd.append('file', file.value)
        await api('/api/dishes/' + savedId + '/image', 'POST', fd)
      } else if (removed.value && dish?.image) {
        await api('/api/dishes/' + savedId + '/image', 'DELETE')
      }
    } catch (e) {
      refresh('menu')
      throw new Error('菜品已保存，照片更新失败。' + e.message)
    }
    return '已保存「' + name + '」'
  })
}
</script>

<template>
  <form @submit.prevent="save">
    <h2 id="modal-title">{{ dish ? '编辑菜品' : '添加菜品' }}</h2>
    <div class="form-item">
      <button type="button" class="img-pick" @click="fileInput.click()">
        <img v-if="previewUrl || (dish?.image && !removed)" :src="previewUrl || uploadUrl(dish.image)" class="img-pick-preview" alt="" />
        <IngredientPic v-else :name="form.name || '菜'" :size="56" />
        {{ previewUrl || (dish?.image && !removed) ? '更换照片' : '拍照或上传菜品照片（选填）' }}
      </button>
      <input ref="fileInput" type="file" accept="image/jpeg,image/png,image/webp" hidden @change="onFile" />
      <button v-if="previewUrl || (dish?.image && !removed)" type="button" class="link-btn" @click="resetPhoto">移除照片</button>
    </div>
    <div class="form-grid">
      <div class="form-item">
        <label for="dish-name">菜名</label>
        <input id="dish-name" v-model="form.name" required maxlength="64" placeholder="如番茄炒蛋" />
      </div>
      <div class="form-item">
        <label for="category">分类</label>
        <select id="category" v-model="form.category">
          <option v-for="c in state.categories" :key="c">{{ c }}</option>
        </select>
      </div>
    </div>
    <div class="form-item">
      <label for="description">备注（选填）</label>
      <input id="description" v-model="form.description" placeholder="口味、做法…" />
    </div>
    <div class="form-item">
      <label>每份食材用量</label>
      <p v-if="state.error.ingredient" class="danger">
        {{ state.error.ingredient }}
        <button type="button" class="link-btn" @click="refresh('ingredient')">重新加载</button>
      </p>
      <div v-for="(r, idx) in rows" :key="idx" class="ing-row">
        <select v-model="r.ingredient_id" :aria-label="'食材 ' + (idx + 1)">
          <option value="" disabled>{{ state.ingredients.length ? '选择食材' : '请先添加食材' }}</option>
          <option v-for="i in state.ingredients" :key="i.id" :value="i.id"
                  :disabled="rows.some(other => other !== r && other.ingredient_id === i.id)">
            {{ i.name }}（{{ i.unit }}）
          </option>
        </select>
        <input v-model="r.quantity" type="number" step="0.01" min="0.01" placeholder="用量" :aria-label="'用量 ' + (idx + 1)" />
        <button class="remove" type="button" aria-label="移除食材" @click="rows.splice(idx, 1)"><Icon name="close" /></button>
      </div>
      <button type="button" class="link-btn" @click="rows.push({ ingredient_id: '', quantity: '' })">＋ 加一种食材</button>
    </div>
    <button class="btn-primary" :disabled="state.saving">保存菜品</button>
    <button type="button" class="btn-ghost" @click="closeModal">取消</button>
  </form>
</template>
