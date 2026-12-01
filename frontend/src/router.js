import { createRouter, createWebHashHistory } from 'vue-router'
import Login from './views/Login.vue'
import TicketList from './views/TicketList.vue'
import TicketDetail from './views/TicketDetail.vue'
import TicketNew from './views/TicketNew.vue'
import Knowledge from './views/Knowledge.vue'
import Stats from './views/Stats.vue'

// 用 hash 路由：打包后由 Spring Boot 静态目录托管，刷新不需要额外的服务端 rewrite。
const routes = [
  { path: '/', redirect: '/tickets' },
  { path: '/login', name: 'login', component: Login, meta: { public: true } },
  { path: '/tickets', name: 'tickets', component: TicketList },
  { path: '/tickets/:id', name: 'ticket-detail', component: TicketDetail, props: true },
  { path: '/new', name: 'ticket-new', component: TicketNew },
  { path: '/kb', name: 'kb', component: Knowledge },
  { path: '/stats', name: 'stats', component: Stats }
]

const router = createRouter({ history: createWebHashHistory(), routes })

router.beforeEach((to) => {
  const raw = sessionStorage.getItem('user')
  if (!to.meta.public && !raw) {
    return { name: 'login', query: to.fullPath === '/' ? {} : { redirect: to.fullPath } }
  }
  if (to.name === 'login' && raw) {
    return { name: 'tickets' }
  }
  return true
})

export default router
