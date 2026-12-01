<template>
  <div>
    <div class="row" style="justify-content:space-between">
      <h1>登记咨询</h1>
      <button class="ghost" @click="$router.push('/tickets')">返回列表</button>
    </div>
    <div v-if="error" class="alert error">{{ error }}</div>
    <div v-if="info" class="alert ok">{{ info }}</div>

    <div class="grid side">
      <div class="panel">
        <h2>咨询内容</h2>
        <form @submit.prevent="submit">
          <label class="field"><span>问题主题（4~100 字）</span>
            <input v-model="form.subject" type="text" maxlength="100" required placeholder="例如：异地寄样需要注意什么" />
          </label>

          <div class="grid two">
            <label class="field"><span>咨询分类</span>
              <select v-model="form.category">
                <option v-for="c in meta.categories" :key="c" :value="c">{{ c }}</option>
              </select>
            </label>
            <label class="field"><span>优先级（客户不可自设紧急）</span>
              <select v-model="form.priority">
                <option value="NORMAL">普通</option>
                <option value="LOW">低</option>
                <option v-if="store.isAgent" value="URGENT">紧急</option>
              </select>
            </label>
          </div>

          <div v-if="store.isAgent" class="grid two">
            <label class="field"><span>委托单位</span>
              <select v-model="form.customerId" required>
                <option value="">请选择</option>
                <option v-for="c in meta.customers" :key="c.id" :value="c.id">{{ c.orgName }}</option>
              </select>
            </label>
            <label class="field"><span>来源渠道</span>
              <select v-model="form.channel">
                <option value="PHONE">电话</option>
                <option value="EMAIL">邮件</option>
                <option value="COUNTER">现场</option>
              </select>
            </label>
          </div>

          <label class="field"><span>问题描述（至少 10 字）</span>
            <textarea v-model="form.questionText" required placeholder="请描述具体情况：样品、项目、时间要求等"></textarea>
          </label>

          <div class="row">
            <button type="submit" :disabled="loading">{{ loading ? '提交中…' : '提交登记' }}</button>
            <button type="button" class="ghost" @click="preview">查看知识推荐（客服）</button>
          </div>
        </form>
      </div>

      <div class="panel">
        <h2>知识推荐预览</h2>
        <p class="muted" style="margin-top:-6px">
          仅客服可用：按问题文本分词匹配已审核知识，命中可直接答复，未命中再建单。
        </p>
        <div v-if="reco.items.length">
          <div v-for="item in reco.items" :key="item.articleId" class="reco-item">
            <div class="q">{{ item.question }}<span class="score">得分 {{ item.score }}</span></div>
            <div class="a">{{ item.answer }}</div>
            <div class="muted" style="margin-top:6px">{{ item.articleNo }} · 命中：{{ (item.matchedKeywords || []).join('、') }}</div>
          </div>
        </div>
        <div v-else class="reco-empty">{{ recoMsg }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import store from '../store'

const router = useRouter()
const meta = reactive({ categories: [], customers: [] })
const form = reactive({
  subject: '', questionText: '', category: '送样与委托', priority: 'NORMAL',
  customerId: '', channel: 'PHONE', contactName: '', contactPhone: ''
})
const reco = reactive({ items: [] })
const recoMsg = ref('等待输入……')
const error = ref('')
const info = ref('')
const loading = ref(false)

async function preview() {
  if (!store.isAgent) {
    recoMsg.value = '当前角色不可查看知识推荐（仅客服可见）'
    return
  }
  if (!form.questionText || form.questionText.length < 4) {
    recoMsg.value = '请先填写问题描述（至少 4 个字）'
    return
  }
  try {
    const resp = await api.recommend(form.questionText)
    reco.items = resp.data.items
    recoMsg.value = '未匹配到已审核知识'
  } catch (e) {
    reco.items = []
    recoMsg.value = e.message
  }
}

async function submit() {
  error.value = ''
  info.value = ''
  loading.value = true
  try {
    const payload = {
      subject: form.subject,
      questionText: form.questionText,
      category: form.category,
      priority: form.priority,
      dedupKey: `web-${Date.now()}-${Math.random().toString(16).slice(2, 8)}`
    }
    if (store.isAgent) {
      payload.customerId = Number(form.customerId)
      payload.channel = form.channel
      payload.contactName = form.contactName
      payload.contactPhone = form.contactPhone
    }
    const resp = await api.createTicket(payload)
    router.push(`/tickets/${resp.data.id}`)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  try {
    const m = await api.meta()
    Object.assign(meta, m.data)
  } catch (e) {
    error.value = e.message
  }
})
</script>
