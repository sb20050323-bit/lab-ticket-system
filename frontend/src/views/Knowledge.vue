<template>
  <div>
    <div class="row" style="justify-content:space-between">
      <h1>知识条目</h1>
      <div class="row">
        <button class="ghost" @click="load">刷新</button>
        <button v-if="store.isAgent" class="ghost" @click="showCreate = !showCreate">
          {{ showCreate ? '收起新建' : '+ 新建条目' }}
        </button>
      </div>
    </div>

    <div v-if="error" class="alert error">{{ error }}</div>
    <div v-if="info" class="alert ok">{{ info }}</div>

    <div v-if="showCreate" class="panel">
      <h2>新建知识条目（草稿）</h2>
      <label class="field"><span>标准问题</span><input v-model="createForm.question" type="text" /></label>
      <label class="field"><span>标准答案</span><textarea v-model="createForm.answer"></textarea></label>
      <div class="grid two">
        <label class="field"><span>分类</span>
          <select v-model="createForm.category">
            <option v-for="c in categories" :key="c" :value="c">{{ c }}</option>
          </select>
        </label>
        <label class="field"><span>检索关键词（逗号分隔）</span>
          <input v-model="createForm.keywords" type="text" placeholder="送样,送检,材料" />
        </label>
      </div>
      <button @click="createArticle">保存草稿</button>
    </div>

    <div class="panel">
      <div class="tabs">
        <button v-for="tab in tabs" :key="tab.value" :class="{ active: status === tab.value }"
                @click="status = tab.value; load()">{{ tab.label }}</button>
      </div>

      <table>
        <thead>
          <tr>
            <th>编号</th><th>标准问题</th><th>分类</th><th>状态</th>
            <th>来源工单</th><th>审核结果</th><th>更新时间</th><th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="a in items" :key="a.id">
            <td class="nowrap">{{ a.articleNo }}</td>
            <td>
              <div>{{ a.question }}</div>
              <div class="muted" style="max-width:520px">{{ a.answer.slice(0, 60) }}{{ a.answer.length > 60 ? '…' : '' }}</div>
            </td>
            <td class="nowrap">{{ a.category }}</td>
            <td><span class="badge" :class="'st-' + a.status">{{ a.statusLabel }}</span></td>
            <td class="nowrap">
              <router-link v-if="a.sourceTicketId" :to="`/tickets/${a.sourceTicketId}`">工单 #{{ a.sourceTicketId }}</router-link>
              <span v-else class="muted">—</span>
            </td>
            <td class="nowrap">
              <span v-if="a.reviewResult" class="badge" :class="a.reviewResult === 'APPROVED' ? 'st-PUBLISHED' : 'st-REJECTED'">
                {{ a.reviewResult === 'APPROVED' ? '审核通过' : '已退回' }}
              </span>
              <span v-else class="muted">未审核</span>
            </td>
            <td class="nowrap">{{ fmtTime(a.updatedAt) }}</td>
            <td class="nowrap">
              <button v-if="['DRAFT', 'REJECTED'].includes(a.status) && store.user.id === a.createdBy" class="ghost sm" @click="submit(a)">提交审核</button>
              <template v-if="store.isReviewer && a.status === 'PENDING'">
                <button class="ok sm" @click="review(a, 'APPROVED')">通过</button>
                <button class="warn sm" @click="review(a, 'REJECTED')">退回</button>
              </template>
              <button v-if="store.isReviewer && a.status === 'PUBLISHED'" class="ghost sm" @click="archive(a)">下线</button>
            </td>
          </tr>
          <tr v-if="!items.length"><td colspan="8" class="muted">没有符合条件的数据</td></tr>
        </tbody>
      </table>
      <p class="muted" style="margin-top:10px">
        只有“已发布”条目进入正式知识库并可被检索；审核结果与来源工单全程留痕。
      </p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import store from '../store'
import { fmtTime } from '../utils'

const items = ref([])
const status = ref('')
const error = ref('')
const info = ref('')
const showCreate = ref(false)
const categories = ref([])
const createForm = reactive({ question: '', answer: '', category: '其他咨询', keywords: '' })

const tabs = [
  { value: '', label: '全部' },
  { value: 'PENDING', label: '待审核' },
  { value: 'PUBLISHED', label: '已发布（正式库）' },
  { value: 'DRAFT', label: '草稿' },
  { value: 'REJECTED', label: '已退回' },
  { value: 'ARCHIVED', label: '已下线' }
]

async function load() {
  error.value = ''
  try {
    const params = {}
    if (status.value) params.status = status.value
    const resp = await api.kbList(params)
    items.value = resp.data
  } catch (e) {
    error.value = e.message
  }
}

async function createArticle() {
  error.value = ''
  info.value = ''
  try {
    await api.kbCreate(createForm)
    info.value = '草稿已创建，可在列表中提交审核'
    showCreate.value = false
    createForm.question = ''
    createForm.answer = ''
    createForm.keywords = ''
    await load()
  } catch (e) {
    error.value = e.message
  }
}

async function submit(a) {
  try {
    await api.kbSubmit(a.id)
    info.value = `${a.articleNo} 已提交审核`
    await load()
  } catch (e) {
    error.value = e.message
  }
}

async function review(a, result) {
  const comment = window.prompt(result === 'APPROVED' ? '审核意见（可留空）' : '退回原因（必填）', '') ?? ''
  if (result === 'REJECTED' && !comment.trim()) {
    error.value = '退回必须填写审核意见'
    return
  }
  try {
    await api.kbReview(a.id, result, comment)
    info.value = `${a.articleNo} 审核结果已记录：${result === 'APPROVED' ? '通过并进入正式知识库' : '退回修改'}`
    await load()
  } catch (e) {
    error.value = e.message
  }
}

async function archive(a) {
  if (!window.confirm(`确认下线 ${a.articleNo}？下线后不再参与检索。`)) return
  try {
    await api.kbArchive(a.id)
    info.value = `${a.articleNo} 已下线`
    await load()
  } catch (e) {
    error.value = e.message
  }
}

onMounted(async () => {
  try {
    const m = await api.meta()
    categories.value = m.data.categories
  } catch (e) { /* 忽略 */ }
  load()
})
</script>
