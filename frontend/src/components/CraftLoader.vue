<script setup>
import KitchenArtwork from './KitchenArtwork.vue'

defineProps({
  label: { type: String, default: '正在小火慢炖…' },
  stage: { type: String, default: 'warming' },
  compact: { type: Boolean, default: false },
})
</script>

<template>
  <div class="craft-loader" :class="{ 'is-compact': compact }" role="status">
    <KitchenArtwork class="loader-emblem" :state="stage" />
    <span>{{ label }}</span>
  </div>
</template>

<style scoped>
.craft-loader {
  display: grid;
  justify-items: center;
  gap: .65rem;
  padding: 1.6rem 1rem;
  color: #765437;
  font: 1.05rem/1.4 'Noto Serif SC', 'Songti SC', SimSun, serif;
  text-align: center;
}

.craft-loader.is-compact { padding: .8rem; gap: .4rem; font-size: .9rem; }
.loader-emblem { width: 72px; }
.is-compact .loader-emblem { width: 52px; }
</style>
