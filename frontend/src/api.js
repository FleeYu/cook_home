// 业务接口与用户上传的照片来自同一后端。未指定时由当前站点代理。
const base = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '')

export function uploadUrl(filename) {
  return base + '/uploads/' + encodeURIComponent(filename)
}

/** 请求封装：上传照片由浏览器填写 multipart 边界。 */
export async function api(path, method = 'GET', body) {
  const json = body !== undefined && !(body instanceof FormData)
  let res
  try {
    res = await fetch(base + path, {
      method,
      headers: json ? { 'Content-Type': 'application/json' } : undefined,
      body: json ? JSON.stringify(body) : body,
    })
  } catch {
    throw new Error('暂时无法连接厨房服务，请检查网络')
  }
  const data = await res.json().catch(() => null)
  if (!data || !res.ok) throw new Error(data?.error || '请求失败，请稍后再试')
  return data
}
