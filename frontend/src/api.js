/** 请求封装：非 2xx 抛出后端 error 信息；body 传 FormData 时不带 JSON 头，普通对象自动 JSON 序列化 */
export async function api(path, method = 'GET', body) {
  const isForm = body instanceof FormData
  const payload = isForm || body === undefined ? body : JSON.stringify(body)
  const res = await fetch(path, {
    method,
    headers: isForm ? undefined : { 'Content-Type': 'application/json' },
    body: payload,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.error || '请求失败，请稍后再试')
  return data
}
