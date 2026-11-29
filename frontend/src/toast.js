import { reactive, readonly } from 'vue'

const state = reactive({ message: '' })
let timer = 0

/** 全局轻提示：2 秒后自动消失，重复触发会重新计时。 */
export function notify(message, ms = 2000) {
  state.message = message
  clearTimeout(timer)
  timer = setTimeout(() => { state.message = '' }, ms)
}

export const toast = readonly(state)
