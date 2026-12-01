<template>
  <div>
    <div class="row" style="justify-content:space-between">
      <h1>{{ store.isCustomer ? '我的工单' : store.isEngineer ? '我的待办' : '工单工作台' }}</h1>
      <div class="row">
        <button v-if="!store.isReviewer" class="ghost" @click="$router.push('/new')">+ 登记咨询</button>
        <button class="ghost" @click="load">刷新</button>
      </div>
    </div>

    <div v-if="error" class="alert error">{{ error }}</div>

    <div class="panel">
      <div class="row" style="margin-bottom:12px">
        <select v-model="filters.status" style="max-width:170px">
          <option value="">全部状态</option>
          <option v-for="s in meta.statuses" :key="s.value" :value="s.value">{{ s.label }}</option>
        </select>
        <select v-if="!store.isCustomer && !store.isEngineer" v-model="filters.customerId" style="max-width:230px">
          <option value="">全部客户</option>
          <option v-for="c in meta.customers" :key="c.id" :value="c.id">{{ c.orgName }}</option>
        </select>
        <select v-if="!store.isCustomer && !store.isEngineer" v-model="filters.assigneeId" style="max-width:190px">
          <option value="">全部责任人</option>
          <option v-for="h in meta.handlers" :key="h.id" :value="h.id">{{ h.name }}（{{ h.dept }}）</option>
        </select>
        <input v-model="filters.keyword" type="text" placeholder="工单号 / 主题 / 正文" style="max-width:240px" @keyup.enter="load" />
        <label class="row" style="gap:4px"><input v-model="filters.onlyOpen" type="checkbox" /> 只看未关闭</label>
        <button @click="load">筛选</button>
        <button class="ghost" @click="reset">重置</button>
      </div>

      <table>
        <thead>
          <tr>
            <th>工单号</th>
            <th>主题 / 客户</th>
            <th>状态</th>
            <th>优先级</th>
            <th>责任人</th>
            <th>时限</th>
            <th>更新时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="t in tickets" :key="t.id" :class="{ 'overdue-row': t.overdue }">
            <td class="nowrap">
              <router-link :to="`/tickets/${t.id}`">{{ t.ticketNo }}</router-link>
            </td>
            <td>
              <router-link :to="`/tickets/${t.id}`">{{ t.subject }}</router-link>
              <div class="muted">{{ t.customerOrg || t.category }}</div>
            </td>
            <td><span class="badge" :class="'st-' + t.status">{{ t.statusLabel }}</span></td>
            <td><span class="badge" :class="'pri-' + t.priority">{{ t.priorityLabel }}</span></td>
            <td class="nowrap">{{ t.assigneeName }}</td>
            <td class="nowrap">
              <span v-if="t.overdue" class="overdue-flag">已超时 {{ fmtDuration(-t.remainingSeconds) }}</span>
              <span v-else-if="t.paused" class="muted">计时暂停</span>
              <span v-else-if="t.dueAt">{{ fmtRemaining(t.remainingSeconds) }}</span>
              <span v-else class="muted">未起算</span>
            </td>
            <td class="nowrap">{{ fmtTime(t.updatedAt) }}</td>
          </tr>
          <tr v-if="!tickets.length">
            <td colspan="7" class="muted">没有符合条件的工单</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import store from '../store'
import { fmtDuration, fmtRemaining, fmtTime } from '../utils'

const tickets = ref([])
const error = ref('')
const meta = reactive({ statuses: [], customers: [], handlers: [] })
const filters = reactive({ status: '', customerId: '', assigneeId: '', keyword: '', onlyOpen: false })

async function load() {
  error.value = ''
  try {
    const params = {}
    if (filters.status) params.status = filters.status
    if (filters.customerId) params.customerId = filters.customerId
    if (filters.assigneeId) params.assigneeId = filters.assigneeId
    if (filters.keyword) params.keyword = filters.keyword
    if (filters.onlyOpen) params.onlyOpen = true
    const resp = await api.tickets(params)
    tickets.value = resp.data
  } catch (e) {
    error.value = e.message
  }
}

function reset() {
  filters.status = ''
  filters.customerId = ''
  filters.assigneeId = ''
  filters.keyword = ''
  filters.onlyOpen = false
  load()
}

onMounted(async () => {
  try {
    const m = await api.meta()
    Object.assign(meta, m.data)
  } catch (e) {
    error.value = e.message
  }
  load()
})
</script>
