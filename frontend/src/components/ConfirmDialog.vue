<script setup>
import { onBeforeUnmount, onMounted, ref, useId } from 'vue'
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
const dialog = ref(null)
const titleId = useId()
const messageId = useId()

function cancel() {
  if (!props.busy) emit('cancel')
}

onMounted(() => dialog.value.showModal())
onBeforeUnmount(() => dialog.value.close())
</script>

<template>
  <dialog ref="dialog" class="craft-confirm" :class="{ 'is-danger': danger }"
    role="alertdialog" aria-modal="true" :aria-labelledby="titleId"
    :aria-describedby="messageId" :aria-busy="busy"
    @cancel.prevent="cancel" @click.self="cancel">
    <section class="craft-confirm-card">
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
  </dialog>
</template>
