<template>
  <div class="auth-wrap">
    <div class="panel auth-card">
      <h1>账号登录</h1>
      <div v-if="error" class="alert error">{{ error }}</div>
      <form @submit.prevent="submit">
        <label class="field">
          <span>账号</span>
          <input v-model="username" type="text" placeholder="请输入账号" autocomplete="username" required />
        </label>
        <label class="field">
          <span>密码</span>
          <input v-model="password" type="password" placeholder="请输入密码" autocomplete="current-password" required />
        </label>
        <div class="row" style="margin-top:6px">
          <button type="submit" style="flex:1" :disabled="loading">{{ loading ? '登录中…' : '登录' }}</button>
        </div>
      </form>
      <div class="hint">
        演示账号（密码统一 <code>123456</code>）：<br />
        <b>客户</b> <code>cus01</code> 赵工 · <code>cus02</code> 钱主任 · <code>cus03</code> 孙老师 · <code>cus04</code> 李经理<br />
        <b>客服</b> <code>agt01</code> 张丽 · <code>agt02</code> 周敏<br />
        <b>业务人员</b> <code>eng01</code> 王强（材料室） · <code>eng02</code> 李敏（化学室） · <code>eng03</code> 陈磊（微生物室）<br />
        <b>知识审核</b> <code>rev01</code> 刘洋 · <b>管理员</b> <code>adm01</code> 系统管理员
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import store from '../store'

const route = useRoute()
const router = useRouter()
const username = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    const resp = await api.login(username.value.trim(), password.value)
    store.setUser(resp.data)
    router.push(route.query.redirect || '/tickets')
  } catch (e) {
    error.value = e.message || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>
