import { reactive } from 'vue'

const KEY = 'user'

function load() {
  try {
    return JSON.parse(sessionStorage.getItem(KEY) || 'null')
  } catch (e) {
    return null
  }
}

export const store = reactive({
  user: load(),
  setUser(user) {
    this.user = user
    if (user) {
      sessionStorage.setItem(KEY, JSON.stringify(user))
    } else {
      sessionStorage.removeItem(KEY)
    }
  },
  get role() {
    return this.user?.role || ''
  },
  get isAgent() {
    return this.role === 'AGENT' || this.role === 'ADMIN'
  },
  get isEngineer() {
    return this.role === 'ENGINEER'
  },
  get isReviewer() {
    return this.role === 'REVIEWER'
  },
  get isCustomer() {
    return this.role === 'CUSTOMER'
  }
})

export default store
