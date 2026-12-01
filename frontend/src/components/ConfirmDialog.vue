<script setup>
import { useId } from 'vue'
import AppDialog from './AppDialog.vue'
import { TriangleAlert, Info } from 'lucide-vue-next'

const props = defineProps({
  title: { type: String, required: true },
  message: { type: String, required: true },
  confirmLabel: { type: String, default: '确认' },
  cancelLabel: { type: String, default: '再想想' },
  danger: { type: Boolean, default: true },
  busy: Boolean,
})
const emit = defineEmits(['cancel', 'confirm'])
const titleId = useId()
const messageId = useId()

function cancel() {
  if (!props.busy) emit('cancel')
}

</script>

<template>
  <AppDialog size="small" :title-id="titleId" :busy="busy" :close-label="cancelLabel" @close="cancel">
    <section class="shared-confirm" :class="{ 'is-danger': danger }" :aria-describedby="messageId">
      <span class="craft-confirm-badge" aria-hidden="true">
        <TriangleAlert v-if="danger" :size="24" />
        <Info v-else :size="24" />
      </span>
      <h2 :id="titleId">{{ title }}</h2>
      <p :id="messageId">{{ message }}</p>
      <slot />
      <div class="craft-confirm-actions">
        <button type="button" class="secondary" autofocus :disabled="busy" @click="cancel">{{ cancelLabel }}</button>
        <button type="button" class="primary craft-confirm-action" :disabled="busy" @click="emit('confirm')">
          {{ busy ? '处理中…' : confirmLabel }}
        </button>
      </div>
    </section>
  </AppDialog>
</template>

<style scoped>
.shared-confirm h2 { margin: 0 24px 12px 0; font-size: 25px; }
.shared-confirm p { margin: 0; line-height: 1.75; overflow-wrap: anywhere; }
.shared-confirm.is-danger .craft-confirm-badge { background: #f7e2d9; color: #93382c; }
.shared-confirm.is-danger .craft-confirm-action { background: #943c30; color: #fff9ed; }
.shared-confirm.is-danger .craft-confirm-action:hover:enabled { background: #7f3026; }
.shared-confirm :deep(.craft-confirm-error) { margin-top: 10px; color: #93382c; }
</style>
