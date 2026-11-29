<script setup>
import { FLAVOR_QUICK_NOTES, appendQuickNote } from '../keepsakeNarrative.js'

const props = defineProps({
  note: { type: String, default: '' },
  disabled: Boolean,
})
defineEmits(['pick'])

const isSelected = chip => {
  const note = props.note ?? ''
  return appendQuickNote(note, chip) === note
}
</script>

<template>
  <div class="flavor-chips" role="group" aria-label="快捷味觉记录">
    <button
      v-for="chip in FLAVOR_QUICK_NOTES"
      :key="chip"
      type="button"
      :aria-pressed="isSelected(chip)"
      :disabled="disabled"
      @click="$emit('pick', chip)"
    >
      {{ chip }}
    </button>
  </div>
</template>

<style scoped>
.flavor-chips { display: flex; flex-wrap: wrap; gap: .5rem; }
.flavor-chips button {
  min-height: 44px;
  padding: .5rem .85rem;
  border: 1px solid #e2c8ae;
  border-radius: 999px;
  background: #fff8eb;
  color: #68412e;
  font: inherit;
  cursor: pointer;
  transition: transform 220ms cubic-bezier(.2, 1.7, .5, 1), background-color 160ms;
}
.flavor-chips button[aria-pressed="true"] { background: #863e29; border-color: #863e29; color: #fff8eb; }
.flavor-chips button:active:not(:disabled) { transform: scale(.93); }
.flavor-chips button:disabled { opacity: .55; cursor: default; }
@media (prefers-reduced-motion: reduce) {
  .flavor-chips button { transition: none; }
}
</style>
