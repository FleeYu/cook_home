import { reactive } from 'vue'
import { api } from './api'
import { curMonth } from './utils'

export const state = reactive({
  tab: 'menu',
  category: '全部',
  search: '',
  month: curMonth(),
  dishes: [],
  categories: [],
  ingredients: [],
  budget: null,
  loaded: {},
  error: {},
  modal: null,
  saving: false,
  toast: { msg: '', err: false, show: false },
})

let toastTimer
export function toast(msg, isErr = false) {
  state.toast = { msg, err: isErr, show: true }
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (state.toast.show = false), 2600)
}

// 同一页面仅采纳最后一次请求，避免快速切换月份时旧结果覆盖新账单。
const requests = {}
export async function refresh(tab) {
  const token = requests[tab] = Symbol()
  state.error[tab] = ''
  const paths = { menu: '/api/dishes', ingredient: '/api/ingredients', budget: '/api/budget?month=' + state.month }
  try {
    const data = await api(paths[tab])
    if (requests[tab] !== token) return
    if (tab === 'menu') {
      state.dishes = data.items
      state.categories = data.categories
    } else if (tab === 'ingredient') {
      state.ingredients = data.items
    } else {
      state.budget = data
    }
    state.loaded[tab] = true
  } catch (e) {
    if (requests[tab] === token) state.error[tab] = e.message
  }
}

export function switchTab(tab) {
  state.toast.show = false
  state.tab = tab
  window.scrollTo(0, 0)
  refresh(tab)
}

export function openModal(type, data = null) {
  state.toast.show = false
  if (!state.saving) state.modal = { type, data }
}

export function closeModal() {
  if (!state.saving) state.modal = null
}

export async function submit(action, tab = state.tab) {
  if (state.saving) return
  state.saving = true
  try {
    const message = await action()
    state.modal = null
    toast(message)
    await refresh(tab)
  } catch (e) {
    toast(e.message, true)
  } finally {
    state.saving = false
  }
}

export function placeOrder(dish, quantity, note) {
  return submit(async () => {
    const order = await api('/api/orders', 'POST', { dish_id: dish.id, quantity, note })
    return `已点 ${order.dish_name} × ${order.quantity}，记账 ¥${order.cost.toFixed(2)}`
  })
}

export function deleteDish(dish) {
  if (!confirm(`确定删除「${dish.name}」？已有点菜记录会保留。`)) return
  return submit(async () => {
    await api('/api/dishes/' + dish.id, 'DELETE')
    return '已删除菜品'
  })
}

export function deleteIngredient(item) {
  if (!confirm(`确定删除「${item.name}」？相关菜谱中的用量也会一并移除。`)) return
  return submit(async () => {
    await api('/api/ingredients/' + item.id, 'DELETE')
    return '已删除食材'
  })
}

export function deleteOrder(order) {
  const hint = order.has_snapshot ? '将按下单用量回补仍在冰箱且单位未变的食材。' : '这笔旧记录将按当前菜谱回补库存。'
  if (!confirm(`撤销「${order.dish_name} × ${order.quantity}」？${hint}`)) return
  return submit(async () => {
    await api('/api/orders/' + order.id, 'DELETE')
    return '已撤销点餐'
  })
}

export function setMonth(month) {
  state.month = month
  state.loaded.budget = false
  refresh('budget')
}

export function shiftMonth(delta) {
  const [y, m] = state.month.split('-').map(Number)
  const d = new Date(y, m - 1 + delta, 1)
  setMonth(`${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`)
}
