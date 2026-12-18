import { reactive } from 'vue'
import { api } from './api'
import { curMonth } from './utils'

const CART_KEY = 'cook_home_cart'
function loadCart() {
  try {
    const saved = JSON.parse(localStorage.getItem(CART_KEY) || '[]')
    if (!Array.isArray(saved)) return []
    return saved
      .filter(r => r && Number.isInteger(r.dish_id) && r.dish_id > 0 && Number.isInteger(r.quantity))
      .map(r => ({ dish_id: r.dish_id, quantity: Math.min(Math.max(r.quantity, 1), 99) }))
  } catch {
    return []
  }
}
function saveCart() {
  try {
    localStorage.setItem(CART_KEY, JSON.stringify(state.cart))
  } catch {
    // 无痕模式等无法写入时仅保留内存中的购物车
  }
}

export const state = reactive({
  tab: 'menu',
  category: '全部',
  search: '',
  month: curMonth(),
  dishes: [],
  categories: [],
  ingredients: [],
  budget: null,
  cart: loadCart(),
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
      // 菜单刷新后移除已删除的菜品，避免购物车里留下无法下单的条目
      const ids = new Set(data.items.map(d => d.id))
      const kept = state.cart.filter(r => ids.has(r.dish_id))
      if (kept.length !== state.cart.length) {
        state.cart = kept
        saveCart()
      }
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

const cartDish = dishId => state.dishes.find(d => d.id === dishId)
export function cartCount() {
  return state.cart.reduce((sum, r) => sum + (cartDish(r.dish_id) ? r.quantity : 0), 0)
}
export function cartTotal() {
  const cents = state.cart.reduce((sum, r) => {
    const dish = cartDish(r.dish_id)
    return dish ? sum + Math.round(dish.cost * 100) * r.quantity : sum
  }, 0)
  return cents / 100
}
export function addToCart(dish, quantity = 1) {
  if (!dish.ingredients?.length) {
    toast('这道菜还没配食材，暂时不能点', true)
    return false
  }
  const row = state.cart.find(r => r.dish_id === dish.id)
  const before = row ? row.quantity : 0
  const after = Math.min(99, before + Math.min(Math.max(quantity, 1), 99))
  if (row) row.quantity = after
  else state.cart.push({ dish_id: dish.id, quantity: after })
  saveCart()
  toast(after > before ? `已加入购物车：${dish.name} × ${after - before}` : `${dish.name} 已达单次上限 99 份`)
  return true
}
export function setCartQuantity(dishId, quantity) {
  const row = state.cart.find(r => r.dish_id === dishId)
  if (!row) return
  if (quantity < 1) return removeFromCart(dishId)
  row.quantity = Math.min(99, quantity)
  saveCart()
}
export function removeFromCart(dishId) {
  state.cart = state.cart.filter(r => r.dish_id !== dishId)
  saveCart()
}
export function clearCart() {
  state.cart = []
  saveCart()
}
export async function checkout(note = '') {
  if (state.saving) return
  if (!state.cart.length) return toast('购物车还是空的', true)
  state.saving = true
  try {
    const items = state.cart.map(r => ({ dish_id: r.dish_id, quantity: r.quantity }))
    const result = await api('/api/orders', 'POST', { items, note })
    state.cart = []
    saveCart()
    state.modal = null
    toast(`已下单 ${result.items.length} 道菜共 ${result.count} 份，记账 ¥${result.cost.toFixed(2)}`)
    await Promise.all(['menu', 'ingredient', 'budget'].map(t => refresh(t)))
  } catch (e) {
    toast(e.message, true)
  } finally {
    state.saving = false
  }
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
