<template>
  <div>
    <div class="row" style="justify-content:space-between">
      <h1>工单统计</h1>
      <button class="ghost" @click="load">刷新</button>
    </div>
    <div v-if="error" class="alert error">{{ error }}</div>

    <div class="panel">
      <div class="row" style="margin-bottom:12px">
        <select v-model="filters.customerId" style="max-width:230px">
          <option value="">全部客户</option>
          <option v-for="c in meta.customers" :key="c.id" :value="c.id">{{ c.orgName }}</option>
        </select>
        <select v-model="filters.assigneeId" style="max-width:200px">
          <option value="">全部责任人</option>
          <option v-for="h in meta.handlers" :key="h.id" :value="h.id">{{ h.name }}</option>
        </select>
        <button @click="load">应用筛选</button>
        <span class="muted">口径：服务量＝受理工单总数；完结量＝已关闭；处理时长＝关闭时间−创建时间</span>
      </div>

      <div v-if="summary" class="kpis">
        <div class="kpi"><div class="n">{{ summary.serviceCount }}</div><div class="l">服务量（受理总数）</div></div>
        <div class="kpi"><div class="n">{{ summary.openCount }}</div><div class="l">未关闭</div></div>
        <div class="kpi"><div class="n">{{ summary.closedCount }}</div><div class="l">完结量</div></div>
        <div class="kpi"><div class="n">{{ summary.resolvedCount }}</div><div class="l">已解决待关闭</div></div>
        <div class="kpi alert"><div class="n">{{ summary.overdueCount }}</div><div class="l">超时未关闭</div></div>
        <div class="kpi"><div class="n">{{ summary.avgHandleHours ?? '—' }}</div><div class="l">平均处理时长（小时）</div></div>
        <div class="kpi"><div class="n">{{ summary.avgFirstResponseHours ?? '—' }}</div><div class="l">平均首次响应（小时）</div></div>
      </div>
    </div>

    <div class="panel">
      <h2>明细（可与人工汇总核对）</h2>
      <table>
        <thead>
          <tr><th>工单号</th><th>主题</th><th>状态</th><th>创建时间</th><th>关闭时间</th>
              <th>处理时长(h)</th><th>首次响应(h)</th><th>责任段有效时长</th><th>超时</th></tr>
        </thead>
        <tbody>
          <tr v-for="row in summary?.detail || []" :key="row.ticketNo">
            <td class="nowrap">{{ row.ticketNo }}</td>
            <td>{{ row.subject }}</td>
            <td class="nowrap"><span class="badge" :class="'st-' + row.status">{{ statusLabel(row.status) }}</span></td>
            <td class="nowrap">{{ fmtTime(row.createdAt) }}</td>
            <td class="nowrap">{{ row.closedAt ? fmtTime(row.closedAt) : '—' }}</td>
            <td class="nowrap">{{ row.handleHours ?? '—' }}</td>
            <td class="nowrap">{{ row.firstResponseHours ?? '—' }}</td>
            <td class="nowrap">{{ row.segmentSeconds ? fmtDuration(row.segmentSeconds) : '—' }}</td>
            <td class="nowrap"><span v-if="row.overdue" class="overdue-flag">超时</span><span v-else class="muted">—</span></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { fmtDuration, fmtTime } from '../utils'

const summary = ref(null)
const error = ref('')
const meta = reactive({ customers: [], handlers: [], statuses: [] })
const filters = reactive({ customerId: '', assigneeId: '' })

function statusLabel(v) {
  return (meta.statuses.find((s) => s.value === v) || {}).label || v
}

async function load() {
  error.value = ''
  try {
    const params = {}
    if (filters.customerId) params.customerId = filters.customerId
    if (filters.assigneeId) params.assigneeId = filters.assigneeId
    const resp = await api.stats(params)
    summary.value = resp.data
  } catch (e) {
    error.value = e.message
  }
}

onMounted(async () => {
  try {
    const m = await api.meta()
    Object.assign(meta, m.data)
  } catch (e) { /* 忽略 */ }
  load()
})
</script>
