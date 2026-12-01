<template>
  <div>
    <div v-if="error" class="alert error">{{ error }}</div>
    <div v-if="info" class="alert ok">{{ info }}</div>

    <div v-if="ticket">
      <div class="row" style="justify-content:space-between">
        <div>
          <h1>{{ ticket.subject }}</h1>
          <div class="muted">
            工单号 <code>{{ ticket.ticketNo }}</code> · {{ ticket.category }} · 来源 {{ ticket.channelLabel }} ·
            客户 {{ ticket.customerOrg }} · 责任人 {{ ticket.assigneeName }}
            <span v-if="ticket.reopenCount"> · 已重开 {{ ticket.reopenCount }} 次</span>
          </div>
        </div>
        <div class="row">
          <span class="badge" :class="'st-' + ticket.status">{{ ticket.statusLabel }}</span>
          <span class="badge" :class="'pri-' + ticket.priority">{{ ticket.priorityLabel }}</span>
          <button class="ghost sm" @click="$router.push('/tickets')">返回列表</button>
        </div>
      </div>

      <div class="panel" style="margin-top:12px">
        <h2>时限与状态</h2>
        <div class="kpis">
          <div class="kpi" :class="{ alert: ticket.overdue }">
            <div class="n" style="font-size:16px">{{ ticket.overdue ? '已超时 ' + fmtDuration(-ticket.remainingSeconds) : fmtRemaining(ticket.remainingSeconds) }}</div>
            <div class="l">办理时限（{{ ticket.priorityLabel }}）</div>
          </div>
          <div class="kpi"><div class="n" style="font-size:16px">{{ fmtTime(ticket.dueAt) }}</div><div class="l">截止时间</div></div>
          <div class="kpi"><div class="n" style="font-size:16px">{{ ticket.paused ? '计时暂停中' : '计时进行中' }}</div><div class="l">客户等待</div></div>
          <div class="kpi"><div class="n" style="font-size:16px">{{ fmtTime(ticket.firstResponseAt) }}</div><div class="l">首次响应</div></div>
          <div class="kpi"><div class="n" style="font-size:16px">{{ confirmCount }}</div><div class="l">客户确认记录</div></div>
        </div>
        <div v-if="ticket.status === 'RESOLVED' || ticket.status === 'WAITING_CONFIRM'" class="alert info" style="margin-top:12px">
          关闭前置条件：必须已有“客户确认解决”记录。当前 {{ confirmCount }} 条，{{ confirmCount ? '可以回访关闭。' : '请客户在门户确认解决后再关闭。' }}
        </div>
      </div>

      <div class="grid side">
        <div>
          <div class="panel">
            <h2>问题描述</h2>
            <div style="white-space:pre-wrap">{{ ticket.questionText }}</div>
            <div class="muted" style="margin-top:8px">
              联系人 {{ ticket.contactName }} · {{ ticket.contactPhone }} ·
              创建于 {{ fmtTime(ticket.createdAt) }}
            </div>
          </div>

          <div class="panel">
            <h2>处理记录与处理意见</h2>
            <ul class="timeline">
              <li v-for="m in ticket.messages" :key="m.id" :class="{ internal: m.visibility === 'INTERNAL' }">
                <div class="meta">
                  <span v-if="m.visibility === 'INTERNAL'" class="badge st-PENDING">内部</span>
                  {{ m.authorName }}（{{ m.authorRole }}） · {{ fmtTime(m.createdAt) }} ·
                  {{ kindLabel(m.kind) }}
                </div>
                <div class="body">{{ m.body }}</div>
              </li>
              <li v-if="!ticket.messages.length" class="muted">暂无记录</li>
            </ul>
          </div>

          <div v-if="ticket.assignments" class="panel">
            <h2>责任段（派单 / 转派留痕）</h2>
            <table>
              <thead>
                <tr><th>#</th><th>原责任人</th><th>新责任人</th><th>理由</th><th>起算</th><th>截止</th><th>结束</th><th>有效时长</th><th>超时</th></tr>
              </thead>
              <tbody>
                <tr v-for="a in ticket.assignments" :key="a.seq">
                  <td>{{ a.seq }}</td>
                  <td>{{ a.fromName }}</td>
                  <td>{{ a.toName }}</td>
                  <td>{{ a.reason }}</td>
                  <td class="nowrap">{{ fmtTime(a.assignedAt) }}</td>
                  <td class="nowrap">{{ fmtTime(a.dueAt) }}</td>
                  <td class="nowrap">{{ a.closedAt ? fmtTime(a.closedAt) : '进行中' }}</td>
                  <td class="nowrap">{{ a.elapsedSeconds === null ? '—' : fmtDuration(a.elapsedSeconds) }}</td>
                  <td><span v-if="a.overdue" class="overdue-flag">超时</span><span v-else class="muted">未超时</span></td>
                </tr>
                <tr v-if="!ticket.assignments.length"><td colspan="9" class="muted">尚未派单</td></tr>
              </tbody>
            </table>
          </div>

          <div class="panel">
            <h2>客户确认与回访</h2>
            <table>
              <thead><tr><th>类型</th><th>内容</th><th>满意度</th><th>时间</th></tr></thead>
              <tbody>
                <tr v-for="(c, i) in ticket.confirmations" :key="'c' + i">
                  <td>{{ c.result === 'CONFIRM' ? '客户确认解决' : '客户表示未解决' }}</td>
                  <td>{{ c.content }}</td>
                  <td>{{ c.satisfaction || '—' }}</td>
                  <td class="nowrap">{{ fmtTime(c.createdAt) }}</td>
                </tr>
                <tr v-if="!ticket.confirmations.length"><td colspan="4" class="muted">暂无客户确认记录</td></tr>
              </tbody>
            </table>
            <p v-if="ticket.closeReason" class="muted" style="margin-top:8px">结案说明：{{ ticket.closeReason }}</p>
          </div>

          <div class="panel">
            <h2>附件</h2>
            <div class="row" style="margin-bottom:8px">
              <input ref="fileInput" type="file" style="max-width:280px" />
              <button class="ghost sm" @click="upload">上传附件</button>
            </div>
            <ul>
              <li v-for="a in ticket.attachments" :key="a.id">
                <a :href="downloadUrl(a.id)" target="_blank">{{ a.filename }}</a>
                <span class="muted">（{{ Math.round(a.sizeBytes / 1024) }} KB · {{ fmtTime(a.createdAt) }}）</span>
              </li>
              <li v-if="!ticket.attachments.length" class="muted">暂无附件</li>
            </ul>
          </div>
        </div>

        <div>
          <div v-if="store.isAgent" class="panel">
            <h2>知识推荐（仅客服可见）</h2>
            <p class="muted" style="margin-top:-6px">按问题文本分词后匹配已审核知识，客服核对后再回复客户。</p>
            <div v-if="reco.items.length">
              <div v-for="item in reco.items" :key="item.articleId" class="reco-item">
                <div class="q">
                  {{ item.question }}
                  <span class="score">得分 {{ item.score }}</span>
                </div>
                <div class="a">{{ item.answer }}</div>
                <div class="muted" style="margin-top:6px">
                  {{ item.articleNo }} · {{ item.category }} ·
                  命中：{{ (item.matchedKeywords || []).join('、') }} ·
                  <a href="#" @click.prevent="adopt(item)">采纳并回复</a>
                </div>
              </div>
            </div>
            <div v-else class="reco-empty">未匹配到已审核知识（可直接给出处理意见或转派）</div>
          </div>

          <div class="panel">
            <h2>可执行操作</h2>

            <template v-if="actions.assign">
              <h3>派单</h3>
              <label class="field"><span>处理人</span>
                <select v-model="forms.assigneeId">
                  <option value="">请选择</option>
                  <option v-for="h in meta.handlers" :key="h.id" :value="h.id">{{ h.name }}（{{ h.dept }}）</option>
                </select>
              </label>
              <label class="field"><span>派单说明</span>
                <input v-model="forms.reason" type="text" placeholder="例如：材料类问题转材料室" />
              </label>
              <button @click="doAssign">确认派单</button>
            </template>

            <template v-if="actions.transfer">
              <h3 style="margin-top:16px">转派</h3>
              <label class="field"><span>转派给</span>
                <select v-model="forms.transferTo">
                  <option value="">请选择</option>
                  <option v-for="h in meta.handlers" :key="h.id" :value="h.id">{{ h.name }}（{{ h.dept }}）</option>
                </select>
              </label>
              <label class="field"><span>转派理由（必填，记入责任段）</span>
                <input v-model="forms.transferReason" type="text" placeholder="例如：样品量需现场确认" />
              </label>
              <button class="warn" @click="doTransfer">确认转派</button>
            </template>

            <template v-if="actions.reply">
              <h3 style="margin-top:16px">处理意见 / 回复客户</h3>
              <textarea v-model="forms.reply" placeholder="面向客户的正式答复（客户可见），涉及费用与周期请以委托单约定为准"></textarea>
              <div class="row" style="margin-top:8px">
                <button class="ok" @click="doReply">发送回复</button>
              </div>
            </template>

            <template v-if="actions.requestSupplement">
              <h3 style="margin-top:16px">请客户补充</h3>
              <textarea v-model="forms.supplement" placeholder="需要客户补充的内容"></textarea>
              <button class="warn" style="margin-top:8px" @click="doRequestSupplement">转待补充（暂停计时）</button>
            </template>

            <template v-if="actions.propose">
              <h3 style="margin-top:16px">提交解决方案</h3>
              <textarea v-model="forms.propose" placeholder="给出可执行方案，等待客户确认"></textarea>
              <button style="margin-top:8px" @click="doPropose">提交待确认</button>
            </template>

            <template v-if="actions.note">
              <h3 style="margin-top:16px">内部备注（客户不可见）</h3>
              <textarea v-model="forms.note" placeholder="例如：已电话沟通，客户同意下周补样"></textarea>
              <button class="ghost" style="margin-top:8px" @click="doNote">记录备注</button>
            </template>

            <template v-if="actions.close">
              <h3 style="margin-top:16px">回访关闭</h3>
              <label class="field"><span>回访方式</span>
                <select v-model="forms.visitChannel">
                  <option>电话</option><option>邮件</option><option>现场</option><option>在线</option>
                </select>
              </label>
              <label class="field"><span>回访记录</span>
                <textarea v-model="forms.visitContent" placeholder="客户是否确认解决"></textarea>
              </label>
              <label class="field"><span>满意度（1~5）</span>
                <select v-model.number="forms.satisfaction">
                  <option :value="null">不评价</option>
                  <option v-for="n in [5,4,3,2,1]" :key="n" :value="n">{{ n }}</option>
                </select>
              </label>
              <button :disabled="!confirmCount" @click="doClose">回访关闭</button>
              <p v-if="!confirmCount" class="muted" style="font-size:12px">需先有客户确认记录才能关闭（后端同样会拦截）。</p>
            </template>

            <template v-if="actions.fromKb">
              <h3 style="margin-top:16px">整理为知识条目</h3>
              <label class="field"><span>标准问题</span><input v-model="forms.kbQuestion" type="text" /></label>
              <label class="field"><span>标准答案</span><textarea v-model="forms.kbAnswer"></textarea></label>
              <label class="field"><span>检索关键词（逗号分隔）</span><input v-model="forms.kbKeywords" type="text" placeholder="送样,送检,材料" /></label>
              <button class="ghost" @click="doFromTicket">生成知识草稿（待审核）</button>
            </template>

            <template v-if="actions.cancel">
              <h3 style="margin-top:16px">作废工单</h3>
              <input v-model="forms.cancelReason" type="text" placeholder="作废原因（必填）" />
              <button class="danger sm" style="margin-top:8px" @click="doCancel">作废</button>
            </template>

            <template v-if="actions.customerSupplement">
              <h3>补充资料</h3>
              <textarea v-model="forms.customerBody" placeholder="请补充工作人员要求的信息"></textarea>
              <button style="margin-top:8px" @click="doCustomerSupplement">提交补充</button>
            </template>

            <template v-if="actions.customerConfirm">
              <h3>确认结果</h3>
              <label class="field"><span>满意度</span>
                <select v-model.number="forms.confirmSatisfaction">
                  <option :value="null">不评价</option>
                  <option v-for="n in [5,4,3,2,1]" :key="n" :value="n">{{ n }}</option>
                </select>
              </label>
              <textarea v-model="forms.customerBody" placeholder="补充说明（可选）"></textarea>
              <div class="row" style="margin-top:8px">
                <button class="ok" @click="doConfirm">确认已解决</button>
                <button class="warn" @click="doReject">问题未解决</button>
              </div>
            </template>

            <template v-if="actions.reopen">
              <h3>重新开启</h3>
              <input v-model="forms.reopenReason" type="text" placeholder="重新开启原因（必填）" />
              <button class="warn sm" style="margin-top:8px" @click="doReopen">重新开启工单</button>
            </template>

            <p v-if="!hasAnyAction" class="muted">当前状态下你没有可执行的操作。</p>
          </div>
        </div>
      </div>
    </div>
    <p v-else class="muted">加载中…</p>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'
import store from '../store'
import { fmtDuration, fmtRemaining, fmtTime } from '../utils'

const route = useRoute()
const ticket = ref(null)
const error = ref('')
const info = ref('')
const meta = reactive({ handlers: [] })
const reco = reactive({ items: [] })
const fileInput = ref(null)
const downloadUrl = api.downloadUrl

const forms = reactive({
  assigneeId: '', reason: '', transferTo: '', transferReason: '',
  reply: '', supplement: '', propose: '', note: '',
  visitChannel: '电话', visitContent: '', satisfaction: null,
  kbQuestion: '', kbAnswer: '', kbKeywords: '',
  cancelReason: '', customerBody: '', confirmSatisfaction: null, reopenReason: ''
})

const confirmCount = computed(() =>
  (ticket.value?.confirmations || []).filter((c) => c.result === 'CONFIRM').length
)

const isAssignee = computed(() => ticket.value && store.user && ticket.value.assigneeId === store.user.id)
const closedLike = computed(() => ['RESOLVED', 'CLOSED'].includes(ticket.value?.status))

const actions = computed(() => {
  if (!ticket.value) return {}
  const st = ticket.value.status
  const staff = store.isAgent || store.isEngineer
  return {
    assign: store.isAgent && st === 'PENDING_ASSIGN',
    transfer: staff && !closedLike.value,
    reply: staff && isAssignee.value && ['PROCESSING', 'WAITING_CUSTOMER'].includes(st),
    requestSupplement: staff && isAssignee.value && ['PROCESSING', 'WAITING_CONFIRM'].includes(st),
    propose: staff && isAssignee.value && ['PROCESSING', 'WAITING_CUSTOMER'].includes(st),
    note: staff,
    close: store.isAgent && ['RESOLVED', 'WAITING_CONFIRM'].includes(st),
    fromKb: staff && closedLike.value,
    cancel: store.isAgent && st !== 'CLOSED',
    customerSupplement: store.isCustomer && st === 'WAITING_CUSTOMER',
    customerConfirm: store.isCustomer && st === 'WAITING_CONFIRM',
    reopen: (store.isCustomer || store.isAgent) && closedLike.value
  }
})

const hasAnyAction = computed(() => Object.values(actions.value).some(Boolean))

function kindLabel(kind) {
  return {
    REPLY: '回复客户', SUPPLEMENT: '补充/要求补充', NOTE: '内部备注',
    PROPOSAL: '解决方案', CONFIRM: '客户确认', SYSTEM: '系统'
  }[kind] || kind
}

async function load() {
  error.value = ''
  try {
    const resp = await api.ticket(route.params.id)
    ticket.value = resp.data
    if (store.isAgent) {
      const r = await api.recommend(resp.data.questionText)
      reco.items = r.data.items
    }
  } catch (e) {
    error.value = e.message
  }
}

async function run(fn, okMsg) {
  error.value = ''
  info.value = ''
  try {
    await fn()
    info.value = okMsg
    await load()
  } catch (e) {
    error.value = e.message
  }
}

const id = () => route.params.id
const doAssign = () => run(() => api.assign(id(), { assigneeId: forms.assigneeId, reason: forms.reason }), '派单成功，责任人已更新')
const doTransfer = () => run(() => api.transfer(id(), { assigneeId: forms.transferTo, reason: forms.transferReason }), '转派成功，责任段已更新')
const doReply = () => run(() => api.reply(id(), forms.reply), '回复已发送')
const doRequestSupplement = () => run(() => api.requestSupplement(id(), forms.supplement), '已转待补充，计时暂停')
const doPropose = () => run(() => api.propose(id(), forms.propose), '已提交解决方案，等待客户确认')
const doNote = () => run(() => api.note(id(), forms.note), '内部备注已记录')
const doClose = () => run(() => api.close(id(), {
  channel: forms.visitChannel, content: forms.visitContent, satisfaction: forms.satisfaction
}), '已回访关闭')
const doCancel = () => run(() => api.cancel(id(), forms.cancelReason), '已作废')
const doCustomerSupplement = () => run(() => api.supplement(id(), forms.customerBody), '资料已补充，工单回到处理中')
const doConfirm = () => run(() => api.confirm(id(), {
  content: forms.customerBody, satisfaction: forms.confirmSatisfaction
}), '已确认解决')
const doReject = () => run(() => api.reject(id(), { content: forms.customerBody }), '已提交“未解决”，工单退回处理中')
const doReopen = () => run(() => api.reopen(id(), forms.reopenReason), '工单已重新开启')

const doFromTicket = () => run(() => api.kbFromTicket(id(), {
  question: forms.kbQuestion || ticket.value.subject,
  answer: forms.kbAnswer,
  keywords: forms.kbKeywords
}), '已生成知识草稿（可在“知识条目”页提交审核）')

async function adopt(item) {
  await run(async () => {
    await api.kbAdopt(item.articleId)
    await api.reply(id(), item.answer)
  }, '已采纳该条目并回复客户')
}

async function upload() {
  const file = fileInput.value?.files?.[0]
  if (!file) {
    error.value = '请先选择文件'
    return
  }
  await run(() => api.upload(id(), file), '附件上传成功')
  fileInput.value.value = ''
}

onMounted(async () => {
  try {
    const m = await api.meta()
    meta.handlers = m.data.handlers
  } catch (e) { /* 客户账号无 meta.handlers 时忽略 */ }
  load()
})
</script>
