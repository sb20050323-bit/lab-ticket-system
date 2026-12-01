// 时间与时长格式化工具（前端只做展示，业务计算全部在后端完成）
export function fmtTime(value) {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return String(value)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

export function fmtDuration(seconds) {
  if (seconds === null || seconds === undefined) return '—'
  const s = Math.abs(Math.round(seconds))
  if (s < 60) return `${s} 秒`
  const m = Math.floor(s / 60)
  if (m < 60) return `${m} 分钟`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h} 小时 ${m % 60} 分`
  return `${Math.floor(h / 24)} 天 ${h % 24} 小时`
}

export function fmtRemaining(seconds) {
  if (seconds === null || seconds === undefined) return '未起算'
  return seconds < 0 ? `已超时 ${fmtDuration(-seconds)}` : `剩余 ${fmtDuration(seconds)}`
}

export function fmtHours(hours) {
  if (hours === null || hours === undefined) return '—'
  return `${hours} 小时`
}
