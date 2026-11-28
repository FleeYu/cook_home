export const fmt = (n) => Number(n || 0).toFixed(2)
// 千分位金额（账本大额数字用）
export const fmtMoney = (n) =>
  Number(n || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
// 单价保留真实精度（元/克等小单位有 3~4 位小数），去掉多余 0
export const fmtPrice = (n) => String(Number(Number(n || 0).toFixed(4)))

export const curMonth = () => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
}

export const monthOf = (dateStr) => String(dateStr || '').slice(0, 7)
