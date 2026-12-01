<template>
  <div>
    <header class="topbar">
      <span class="brand">实验室客户咨询 · 工单</span>
      <nav v-if="store.user">
        <router-link to="/tickets">{{ navLabel }}</router-link>
        <router-link v-if="!store.isReviewer" to="/new">登记咨询</router-link>
        <router-link v-if="!store.isCustomer" to="/kb">知识条目</router-link>
        <router-link v-if="!store.isCustomer" to="/stats">统计</router-link>
      </nav>
      <span class="who">
        <template v-if="store.user">
          <span>{{ store.user.name }}</span>
          <span class="role-chip">{{ store.user.roleLabel }}</span>
          <button class="link" @click="logout">退出</button>
        </template>
        <router-link v-else to="/login" style="color:#cdd8e6">登录</router-link>
      </span>
    </header>
    <main>
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import store from './store'
import { api } from './api'

const router = useRouter()

const navLabel = computed(() => {
  if (store.isCustomer) return '我的工单'
  if (store.isEngineer) return '我的待办'
  return '工单工作台'
})

async function logout() {
  try {
    await api.logout()
  } catch (e) {
    /* 忽略 */
  }
  store.setUser(null)
  router.push({ name: 'login' })
}
</script>
