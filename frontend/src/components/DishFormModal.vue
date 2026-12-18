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
  steps: dish?.steps || '',
})
const rows = reactive((dish?.ingredients ?? [{ ingredient_id: '', quantity: '' }]).map(i => ({
  ingredient_id: i.ingredient_id, quantity: i.quantity, new_name: '', new_unit: '', hint: '',
})))

const norm = s => (s || '').trim().toLowerCase()

// ---- 本地菜谱库搜索 ----
const query = ref('')
const results = ref([])
const total = ref(0)
const recipeLoading = ref(false)
const recipeError = ref('')
const searched = ref(false)
let searchSeq = 0

async function searchRecipes() {
  const q = query.value.trim()
  if (!q) return toast('请输入菜名或食材', true)
  const seq = ++searchSeq
  recipeLoading.value = true
  recipeError.value = ''
  try {
    const data = await api('/api/recipes/search?q=' + encodeURIComponent(q) + '&limit=6')
    if (seq !== searchSeq) return
    results.value = data.items
    total.value = data.total
    searched.value = true
  } catch (e) {
    if (seq !== searchSeq) return
    recipeError.value = e.message
  } finally {
    if (seq === searchSeq) recipeLoading.value = false
  }
}

const ING_ALIASES = {
  番茄: ['西红柿'], 西红柿: ['番茄'], 土豆: ['马铃薯'], 马铃薯: ['土豆'],
  蒜: ['大蒜'], 大蒜: ['蒜'], 姜: ['生姜'], 生姜: ['姜'],
}

function findExisting(name, unit) {
  const target = norm(name)
  const exact = state.ingredients.find(i => norm(i.name) === target)
  if (exact) return exact
  const aliases = ING_ALIASES[target] || []
  const aliased = state.ingredients.find(i => aliases.includes(norm(i.name)))
  if (aliased) return aliased
  if (target.length < 2) return null
  const loose = state.ingredients.filter(i => {
    const n = norm(i.name)
    return n.length >= 2 && (n.includes(target) || target.includes(n))
  })
  if (loose.length === 1) return loose[0]
  const same = loose.filter(i => unit && i.unit === unit)
  return same.length === 1 ? same[0] : null
}

function buildRow(ing, placed) {
  const unit = ing.unit || ''
  const existing = findExisting(ing.name, unit)
  if (existing) {
    if (placed.some(r => r.ingredient_id === existing.id)) return null
    let quantity = ing.quantity == null ? '' : ing.quantity
    let hint = ''
    if (ing.quantity == null) {
      hint = '菜谱没写用量，请按需填写'
    } else if (unit && existing.unit !== unit) {
      quantity = ''
      hint = `菜谱用量 ${ing.quantity}${unit}，与现有食材单位「${existing.unit}」不同，请换算后填写`
    }
    return { ingredient_id: existing.id, quantity, new_name: '', new_unit: '', hint }
  }
  if (placed.some(r => !r.ingredient_id && norm(r.new_name) === norm(ing.name))) return null
  return {
    ingredient_id: '', quantity: ing.quantity == null ? '' : ing.quantity,
    new_name: ing.name.trim(), new_unit: unit || '份',
    hint: ing.quantity == null
      ? `将新建食材「${ing.name.trim()}」，请填写用量`
      : `保存时自动新建食材（单位：${unit || '份'}）`,
  }
}

async function applyRecipe(recipe) {
  if (!state.loaded.ingredient) await refresh('ingredient')
  form.name = recipe.name
  form.category = state.categories.includes(recipe.category) ? recipe.category : '其他'
  if (!form.description.trim() && recipe.description) form.description = recipe.description
  form.steps = (recipe.steps || []).join('\n')
  const next = []
  for (const ing of recipe.ingredients || []) {
    const row = buildRow(ing, next)
    if (row) next.push(row)
  }
  rows.splice(0, rows.length, ...next)
  results.value = []
  searched.value = false
  toast(`已套用「${recipe.name}」，请核对食材和做法`)
}

function pickExisting(r, value) {
  r.ingredient_id = value ? Number(value) : ''
  if (value) {
    r.new_name = ''
    r.new_unit = ''
    r.hint = ''
  }
}

const usedByOther = (iid, row) => rows.some(other => other !== row && other.ingredient_id === iid)

// ---- 照片 ----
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
  const active = rows.filter(r => r.ingredient_id || r.new_name || r.quantity !== '')
  for (const r of active) {
    if (!r.ingredient_id && !r.new_name) return toast('请选择食材并填写用量，或移除未填完的行', true)
    if (!(Number(r.quantity) > 0)) {
      const label = r.new_name || state.ingredients.find(i => i.id === r.ingredient_id)?.name || '食材'
      return toast(`请填写「${label}」的用量，或移除该行`, true)
    }
  }
  const keys = active.map(r => r.ingredient_id ? 'id:' + r.ingredient_id : 'new:' + norm(r.new_name))
  if (new Set(keys).size !== keys.length) return toast('同一种食材只能添加一次', true)
  submit(async () => {
    const ingredients = []
    for (const r of active) {
      if (r.ingredient_id) {
        ingredients.push({ ingredient_id: r.ingredient_id, quantity: Number(r.quantity) })
        continue
      }
      const newName = r.new_name.trim()
      let item = state.ingredients.find(i => norm(i.name) === norm(newName))
      if (!item) {
        try {
          item = await api('/api/ingredients', 'POST', {
            name: newName, unit: (r.new_unit || '份').trim() || '份', price: 0, stock: 0,
          })
          state.ingredients.push(item)
        } catch (e) {
          await refresh('ingredient')
          item = state.ingredients.find(i => norm(i.name) === norm(newName))
          if (!item) throw new Error(`新建食材「${newName}」失败：${e.message}`)
        }
      }
      ingredients.push({ ingredient_id: item.id, quantity: Number(r.quantity) })
    }
    if (new Set(ingredients.map(i => i.ingredient_id)).size !== ingredients.length) {
      throw new Error('同一种食材只能添加一次')
    }
    const body = {
      name, category: form.category, description: form.description.trim(),
      steps: form.steps.trim(), ingredients,
    }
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
    <div class="recipe-box">
      <label for="recipe-q">从菜谱库查做法（HowToCook）</label>
      <div class="recipe-search">
        <input id="recipe-q" v-model="query" type="search" maxlength="30"
               placeholder="输入菜名或食材，如 红烧肉 / 鸡蛋" @keydown.enter.prevent="searchRecipes" />
        <button type="button" class="recipe-go" :disabled="recipeLoading" @click="searchRecipes">
          {{ recipeLoading ? '搜索中…' : '搜索' }}
        </button>
      </div>
      <p v-if="recipeError" class="danger">{{ recipeError }}</p>
      <div v-if="results.length" class="recipe-list">
        <button v-for="r in results" :key="r.id" type="button" class="recipe-item" @click="applyRecipe(r)">
          <span class="recipe-main">
            <b>{{ r.name }}</b>
            <small>{{ r.category }} · {{ r.ingredients.length }} 种食材<template v-if="r.difficulty"> · 难度 {{ '★'.repeat(r.difficulty) }}</template></small>
          </span>
          <span class="recipe-use">套用</span>
        </button>
        <p v-if="total > results.length" class="recipe-more">共 {{ total }} 道相关菜谱，可换个更具体的关键词</p>
      </div>
      <p v-else-if="searched && !recipeLoading" class="recipe-empty">没找到相关菜谱，可以直接手填</p>
    </div>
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
      <div v-for="(r, idx) in rows" :key="idx" class="ing-item">
        <div class="ing-row">
          <select v-if="r.new_name" :value="r.ingredient_id || ''" :aria-label="'食材 ' + (idx + 1)"
                  @change="pickExisting(r, $event.target.value)">
            <option value="">新建「{{ r.new_name }}」（{{ r.new_unit }}）</option>
            <option v-for="i in state.ingredients" :key="i.id" :value="i.id" :disabled="usedByOther(i.id, r)">
              {{ i.name }}（{{ i.unit }}）
            </option>
          </select>
          <select v-else v-model="r.ingredient_id" :aria-label="'食材 ' + (idx + 1)">
            <option value="" disabled>{{ state.ingredients.length ? '选择食材' : '请先添加食材' }}</option>
            <option v-for="i in state.ingredients" :key="i.id" :value="i.id" :disabled="usedByOther(i.id, r)">
              {{ i.name }}（{{ i.unit }}）
            </option>
          </select>
          <input v-model="r.quantity" type="number" step="0.01" min="0.01" placeholder="用量" :aria-label="'用量 ' + (idx + 1)" />
          <button class="remove" type="button" aria-label="移除食材" @click="rows.splice(idx, 1)"><Icon name="close" /></button>
        </div>
        <small v-if="r.hint" class="ing-hint">{{ r.hint }}</small>
      </div>
      <button type="button" class="link-btn" @click="rows.push({ ingredient_id: '', quantity: '', new_name: '', new_unit: '', hint: '' })">＋ 加一种食材</button>
    </div>
    <div class="form-item">
      <label for="steps">做法步骤（选填，每行一步）</label>
      <textarea id="steps" v-model="form.steps" rows="4" maxlength="5000" placeholder="如：番茄切块&#10;鸡蛋打散"></textarea>
    </div>
    <button class="btn-primary" :disabled="state.saving">保存菜品</button>
    <button type="button" class="btn-ghost" @click="closeModal">取消</button>
  </form>
</template>
