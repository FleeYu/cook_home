import { reactive } from 'vue'
import { api } from './api'
import { curMonth } from './utils'

/* 楷字圆章：菜 / 冰 / 账 */
export const TAB_META = {
  menu: {
    title: '今晚吃什么',
    seal: '菜',
    label: '菜单',
    sub: (s) => (s.dishes.length ? `共 ${s.dishes.length} 味家常菜，想吃就点` : '菜单还空着'),
  },
  ingredient: {
    title: '冰箱里有什么',
    seal: '冰',
    label: '冰箱',
    sub: (s) => {
      const gaps = s.ingredients.filter((i) => i.stock < 0).length
      return gaps > 0 ? `${s.ingredients.length} 种食材，缺 ${gaps} 样要补` : `${s.ingredients.length} 种食材，都在`
    },
  },
  budget: {
    title: '这个月花多少',
    seal: '账',
    label: '账本',
    sub: (s) => cnMonth(s.month),
  },
}

const CN_DIGITS = ['〇', '一', '二', '三', '四', '五', '六', '七', '八', '九']

/** '2026-11' -> '二〇二六年十一月' */
export function cnMonth(month) {
  const [y, m] = month.split('-').map(Number)
  const cnY = String(y).split('').map((d) => CN_DIGITS[+d]).join('')
  const cnM = m === 10 ? '十' : m < 10 ? CN_DIGITS[m] : `十${CN_DIGITS[m % 10]}`
  return `${cnY}年${cnM}`
}

export const state = reactive({
  tab: 'menu',
  category: '全部',
  month: curMonth(),
  dishes: [],
  categories: [],
  ingredients: [],
  budget: null,
  modal: null, // { type: 'dishDetail'|'dishForm'|'ingForm'|'budgetForm', data? }
  toast: { msg: '', err: false, show: false },
})

let toastTimer
export function toast(msg, isErr = false) {
  state.toast.msg = msg
  state.toast.err = isErr
  state.toast.show = true
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (state.toast.show = false), 2400)
}

export async function refresh(tab) {
  try {
    if (tab === 'menu') {
      const data = await api('/api/dishes')
      state.dishes = data.items
      state.categories = data.categories
    } else if (tab === 'ingredient') {
      const data = await api('/api/ingredients')
      state.ingredients = data.items
    } else {
      state.budget = await api(`/api/budget?month=${state.month}`)
    }
  } catch (e) {
    toast(e.message, true)
  }
}

export function switchTab(tab) {
  state.tab = tab
  refresh(tab)
}

export function openModal(type, data = null) {
  state.modal = { type, data }
}

export function closeModal() {
  state.modal = null
}

/* ---- 业务动作（跨组件共用） ---- */
export async function placeOrder(dish, quantity, note = '') {
  const order = await api('/api/orders', 'POST', { dish_id: dish.id, quantity, note })
  closeModal()
  toast(`已下单：${order.dish_name} ×${order.quantity}，记了 ¥${order.cost.toFixed(2)}`)
  refresh(state.tab)
  return order
}

export async function deleteDish(dish) {
  if (!confirm(`把「${dish.name}」从菜单上划掉？`)) return
  try {
    await api(`/api/dishes/${dish.id}`, 'DELETE')
    closeModal()
    toast('已从菜单划掉')
    refresh('menu')
  } catch (e) {
    toast(e.message, true)
  }
}

export async function deleteIngredient(item) {
  if (!confirm(`把「${item.name}」从冰箱清单去掉？相关菜品的用量也会一并移除。`)) return
  try {
    await api(`/api/ingredients/${item.id}`, 'DELETE')
    closeModal()
    toast('已去掉')
    refresh('ingredient')
  } catch (e) {
    toast(e.message, true)
  }
}

export async function deleteOrder(order) {
  if (!confirm(`撤销「${order.dish_name} ×${order.quantity}」这笔？库存会按当前菜谱补回来。`)) return
  try {
    await api(`/api/orders/${order.id}`, 'DELETE')
    toast('这笔已撤销')
    refresh('budget')
  } catch (e) {
    toast(e.message, true)
  }
}

export function shiftMonth(delta) {
  const [y, m] = state.month.split('-').map(Number)
  const d = new Date(y, m - 1 + delta, 1)
  state.month = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
  refresh('budget')
}

export { curMonth }
