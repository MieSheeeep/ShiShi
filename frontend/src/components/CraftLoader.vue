<script setup>
import ChefEmblem from './ChefEmblem.vue'

defineProps({
  label: { type: String, default: '正在小火慢炖…' },
  compact: { type: Boolean, default: false },
})
</script>

<template>
  <div class="craft-loader" :class="{ 'is-compact': compact }" role="status">
    <ChefEmblem class="loader-emblem" :size="compact ? 34 : 46" />
    <span>{{ label }}</span>
    <span class="loader-dots" aria-hidden="true">
      <i></i><i></i><i></i>
    </span>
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
.loader-emblem { animation: craft-loader-breathe 2.8s ease-in-out infinite; }
.loader-dots { display: flex; gap: .32rem; color: #a0733c; }
.loader-dots i {
  width: .27rem;
  height: .27rem;
  border-radius: 50%;
  background: currentColor;
  animation: craft-loader-pulse 1.35s ease-in-out infinite;
}
.loader-dots i:nth-child(2) { animation-delay: -.9s; }
.loader-dots i:nth-child(3) { animation-delay: -.45s; }

@keyframes craft-loader-breathe {
  0%, 100% { transform: rotate(-1.5deg) scale(.98); }
  50% { transform: translateY(-1px) rotate(1.5deg) scale(1.04); }
}
@keyframes craft-loader-pulse {
  0%, 100% { opacity: .35; transform: scale(.8); }
  50% { opacity: 1; transform: scale(1.15); }
}
@media (prefers-reduced-motion: reduce) {
  .loader-emblem, .loader-dots i { animation: none; }
}
</style>
