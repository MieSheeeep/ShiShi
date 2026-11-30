<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { AlertTriangle, X } from 'lucide-vue-next'

const props = defineProps({ recipe: Object, busy: Boolean, error: String })
const emit = defineEmits(['cancel', 'confirm'])
const cancelButton = ref(null)
let previousFocus

function handleKeydown(event) {
  if (event.key === 'Escape' && !props.busy) {
    event.preventDefault()
    emit('cancel')
    return
  }
  if (event.key !== 'Tab') return
  const buttons = [...document.querySelectorAll('.recipe-delete-dialog button:not(:disabled)')]
  const first = buttons[0]
  const last = buttons.at(-1)
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last?.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first?.focus()
  }
}

onMounted(() => {
  previousFocus = document.activeElement
  cancelButton.value?.focus()
  document.addEventListener('keydown', handleKeydown)
})
onBeforeUnmount(() => {
  document.removeEventListener('keydown', handleKeydown)
  if (previousFocus?.isConnected) previousFocus.focus()
})
</script>

<template>
  <Teleport to="body">
    <div class="recipe-delete-backdrop" @click.self="!busy && emit('cancel')">
      <section class="recipe-delete-dialog" role="alertdialog" aria-modal="true" aria-labelledby="recipe-delete-title" aria-describedby="recipe-delete-description">
        <button class="recipe-delete-close" type="button" aria-label="取消删除" :disabled="busy" @click="emit('cancel')"><X :size="18" /></button>
        <span class="recipe-delete-icon"><AlertTriangle :size="21" /></span>
        <h2 id="recipe-delete-title">删除这道食谱？</h2>
        <p class="recipe-delete-name">「{{ recipe?.name }}」</p>
        <p id="recipe-delete-description">删除后无法恢复。已有的下厨记录会保留当时的菜谱快照。</p>
        <p v-if="error" class="recipe-delete-error" role="alert">{{ error }}</p>
        <div class="recipe-delete-actions">
          <button ref="cancelButton" class="secondary" type="button" :disabled="busy" @click="emit('cancel')">先保留</button>
          <button class="recipe-delete-submit" type="button" :disabled="busy" @click="emit('confirm')">{{ busy ? '正在删除…' : '确认删除' }}</button>
        </div>
      </section>
    </div>
  </Teleport>
</template>

<style scoped>
.recipe-delete-backdrop {
  position: fixed;
  inset: 0;
  z-index: 90;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgba(25, 24, 22, .52);
  backdrop-filter: blur(3px);
}
.recipe-delete-dialog {
  position: relative;
  width: min(420px, 100%);
  padding: 28px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: var(--surface);
  color: var(--ink);
  box-shadow: 0 18px 60px rgba(25, 24, 22, .22);
}
.recipe-delete-close {
  position: absolute;
  top: 12px;
  right: 12px;
  display: grid;
  width: 36px;
  height: 36px;
  place-items: center;
  border-radius: 50%;
  color: var(--muted);
}
.recipe-delete-close:hover { background: var(--soft); color: var(--ink); }
.recipe-delete-icon {
  display: grid;
  width: 42px;
  height: 42px;
  place-items: center;
  margin-bottom: 16px;
  border-radius: 10px;
  background: #fbefec;
  color: #a53e2c;
}
.recipe-delete-dialog h2 { margin: 0 42px 7px 0; font-size: 20px; }
.recipe-delete-name { margin: 0 0 8px; color: var(--ink); font-size: 14px; font-weight: 600; overflow-wrap: anywhere; }
#recipe-delete-description { margin: 0; color: var(--muted); font-size: 12px; line-height: 1.8; }
.recipe-delete-error { margin: 12px 0 0; color: #a53e2c; font-size: 12px; line-height: 1.6; }
.recipe-delete-actions { display: flex; justify-content: flex-end; gap: 10px; margin-top: 24px; }
.recipe-delete-actions button { min-height: 42px; padding: 0 15px; border-radius: 8px; font-size: 12px; font-weight: 600; }
.recipe-delete-submit { background: #a53e2c; color: #fff; }
.recipe-delete-submit:hover { background: #87301f; }
.recipe-delete-submit:disabled { opacity: .55; }
@media (max-width: 420px) {
  .recipe-delete-dialog { padding: 24px 20px; }
  .recipe-delete-actions button { flex: 1; }
}
@media (prefers-reduced-motion: reduce) {
  .recipe-delete-backdrop { backdrop-filter: none; }
}
</style>
