<script>
// Shared across mounted dialogs, so closing a nested dialog keeps the page locked.
let openDialogs = 0
let previousOverflow = ''
</script>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { X } from 'lucide-vue-next'

defineOptions({ inheritAttrs: false })
const props = defineProps({
  busy: { type: Boolean, default: false },
  titleId: { type: String, default: undefined },
  label: { type: String, default: undefined },
  size: { type: String, default: 'medium' },
  closeLabel: { type: String, default: '关闭' },
})
const emit = defineEmits(['close'])
const dialog = ref(null)
let trigger = null
let locked = false

// Contract: mount with v-if to open; close is a request, and the parent owns
// unmounting/unsaved-input confirmation. busy blocks every built-in dismissal.
// Classes/attributes belong to the content; the modal frame stays consistent.
function requestClose() {
  if (!props.busy) emit('close')
}
function backdropClick(event) {
  if (event.target !== dialog.value) return
  const rect = dialog.value.getBoundingClientRect()
  if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) requestClose()
}
onMounted(() => {
  trigger = document.activeElement
  if (openDialogs++ === 0) {
    previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
  }
  locked = true
  dialog.value.showModal()
})
onBeforeUnmount(() => {
  dialog.value?.close()
  if (locked && --openDialogs === 0) document.body.style.overflow = previousOverflow
  if (trigger?.isConnected) trigger.focus({ preventScroll: true })
})
</script>

<template>
  <Teleport to="body">
    <dialog ref="dialog" :class="['app-dialog', `app-dialog--${size}`]" :aria-labelledby="titleId" :aria-label="label" :aria-busy="busy || undefined" @keydown.esc.stop @cancel.prevent.stop="requestClose" @click="backdropClick">
      <button type="button" class="app-dialog-close" :aria-label="closeLabel" :disabled="busy" @click="requestClose"><X :size="20" /></button>
      <div class="app-dialog-content" v-bind="$attrs"><slot /></div>
    </dialog>
  </Teleport>
</template>

<style scoped>
.app-dialog { position: fixed; inset: 0; width: min(620px, calc(100% - 40px)); max-width: none; max-height: calc(100dvh - 64px); height: auto; margin: auto; padding: 0; border: 1px solid #e7eae2; border-radius: 18px; background: #fffefb; color: #293d33; overflow: auto; overscroll-behavior: contain; box-shadow: 0 24px 80px #1f302b38; }
.app-dialog--small { width: min(460px, calc(100% - 40px)); }
.app-dialog--wide { width: min(820px, calc(100% - 40px)); }
.app-dialog::backdrop { background: #1a282566; backdrop-filter: blur(5px); }
.app-dialog-content { min-width: 0; padding: 38px; overflow-wrap: anywhere; }
.app-dialog-close { position: sticky; top: 14px; z-index: 2; float: right; display: inline-flex; align-items: center; justify-content: center; width: 34px; height: 34px; padding: 0; margin: 14px 14px -48px 0; border: 1px solid #e5e8de; border-radius: 50%; color: #74816f; background: #fffefbf5; box-shadow: 0 2px 8px #293d3308; }
.app-dialog-close:hover { color: #293d33; background: #edf0e4; }
.app-dialog-content :deep(h2:first-child), .app-dialog-content :deep(header:first-child) { padding-right: 24px; }
@media (max-width: 600px) {
  .app-dialog, .app-dialog--wide, .app-dialog--small { width: calc(100% - 24px); max-height: calc(100dvh - 32px); border-radius: 16px; }
  .app-dialog-content { padding: 30px 22px 24px; }
  .app-dialog-close { top: 10px; margin-top: 10px; margin-right: 10px; }
}
</style>
