<script setup>
import { computed, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue'

const props = defineProps({
  recipes: { type: Array, required: true },
})
const emit = defineEmits(['close', 'cook', 'detail'])

const dialog = ref(null)
const titleId = useId()
const pickedId = ref(null)
const rollKey = ref(0)
const coverFailed = ref(false)
const picked = computed(() => props.recipes.find(recipe => recipe.id === pickedId.value))
const alternatives = computed(() => props.recipes.filter(recipe => recipe.id !== pickedId.value))
const ingredients = computed(() => (picked.value?.ingredients ?? [])
  .filter(item => item.name && item.kind !== '调料')
  .slice(0, 4)
  .map(item => item.name)
  .join('、'))

function roll() {
  const options = alternatives.value
  if (!options.length) return

  pickedId.value = options[Math.floor(Math.random() * options.length)].id
  coverFailed.value = false
  rollKey.value += 1
}

watch([picked, alternatives], ([recipe, options]) => {
  if (!recipe && options.length) roll()
}, { immediate: true })
watch(() => picked.value?.cover, () => { coverFailed.value = false })

onMounted(() => dialog.value.showModal())
onBeforeUnmount(() => dialog.value.close())
</script>

<template>
  <dialog
    ref="dialog" class="tonight-dialog" :aria-labelledby="titleId"
    @cancel.prevent="emit('close')" @click.self="emit('close')"
  >
    <section class="tonight-panel">
      <header class="tonight-heading">
        <h2 :id="titleId">今晚吃什么？</h2>
        <button type="button" class="tonight-close" aria-label="关闭" autofocus @click="emit('close')">×</button>
      </header>

      <div aria-live="polite">
        <article v-if="picked" :key="rollKey" class="tonight-card">
          <div class="tonight-cover" aria-hidden="true">
            <img v-if="picked.cover && !coverFailed" :src="picked.cover" alt="" @error="coverFailed = true" />
            <span v-else>{{ picked.emoji || '🍲' }}</span>
          </div>
          <div class="tonight-info">
            <h3>{{ picked.name }}</h3>
            <p v-if="picked.minutes">约 {{ picked.minutes }} 分钟</p>
            <p v-if="ingredients">主要食材 · {{ ingredients }}</p>
            <ul v-if="picked.tags?.length" class="tonight-tags">
              <li v-for="tag in picked.tags" :key="tag.id ?? tag.name">{{ tag.name }}</li>
            </ul>
          </div>
        </article>
        <p v-else class="tonight-empty">食谱库还是空的，收藏一道菜后再来抽签吧。</p>
      </div>

      <footer v-if="picked" class="tonight-actions">
        <button type="button" :disabled="!alternatives.length" @click="roll">换一道</button>
        <button type="button" @click="emit('detail', picked)">看做法</button>
        <button type="button" class="tonight-cook" @click="emit('cook', picked.id)">就做这道 · 立即开火</button>
      </footer>
    </section>
  </dialog>
</template>

<style scoped>
.tonight-dialog {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  max-width: none;
  max-height: none;
  box-sizing: border-box;
  margin: 0;
  padding: clamp(.75rem, 4vw, 2rem);
  border: 0;
  overflow: auto;
  background: transparent;
  color: #463428;
}
.tonight-dialog[open] { display: grid; }
.tonight-dialog::backdrop { background: rgb(35 27 18 / 55%); }
.tonight-panel {
  width: min(100%, 30rem);
  box-sizing: border-box;
  margin: auto;
  padding: clamp(1rem, 4vw, 1.65rem);
  border: 1px solid #e5cba0;
  border-radius: 1.3rem;
  background: var(--craft-grain, none), radial-gradient(ellipse at top left, #fffaf0, #f3e5cf);
  box-shadow: var(--shadow-modal, 0 20px 55px rgb(43 30 16 / 25%));
}
.tonight-heading { display: flex; align-items: center; justify-content: space-between; gap: .75rem; margin-bottom: 1rem; }
.tonight-heading h2, .tonight-info h3 {
  margin: 0;
  font-family: 'Noto Serif SC', 'Songti SC', SimSun, serif;
}
.tonight-card {
  overflow: hidden;
  overflow-wrap: anywhere;
  border: 1px solid #e9d6b7;
  border-radius: 1rem;
  background: #fffaf0;
  animation: tonight-card-flip .56s cubic-bezier(.22, .85, .32, 1) both;
}
.tonight-cover {
  display: grid;
  place-items: center;
  height: clamp(7rem, 28vw, 11rem);
  overflow: hidden;
  background: radial-gradient(ellipse at 50% 20%, #fff5df, #efd7af);
  font-size: 3.5rem;
}
.tonight-cover img { display: block; width: 100%; height: 100%; object-fit: cover; }
.tonight-info { padding: 1rem; }
.tonight-info p { margin: .45rem 0 0; color: #765a42; font-size: .9rem; }
.tonight-tags {
  display: flex;
  flex-wrap: wrap;
  gap: .35rem;
  margin: .75rem 0 0;
  padding: 0;
  list-style: none;
}
.tonight-tags li {
  padding: .18rem .55rem;
  border-radius: 1rem;
  background: #f5e8d4;
  color: #6d4e36;
  font-size: .78rem;
}
.tonight-empty { margin: 0; padding: 1rem 0; }
.tonight-actions { display: grid; grid-template-columns: auto auto 1fr; gap: .5rem; margin-top: 1rem; }
.tonight-panel button {
  min-height: 2.75rem;
  padding: .45rem .7rem;
  border: 1px solid #ddc4a0;
  border-radius: .65rem;
  background: #fffaf0;
  color: inherit;
  font: inherit;
  cursor: pointer;
}
.tonight-panel button:hover:not(:disabled) { border-color: #916338; }
.tonight-panel button:focus-visible { outline: 2px solid #916338; outline-offset: 2px; }
.tonight-panel button:disabled { opacity: .5; cursor: default; }
.tonight-panel .tonight-close { width: 2.75rem; padding: 0; font-size: 1.4rem; }
.tonight-panel .tonight-cook { background: #70472d; border-color: #70472d; color: #fffaf0; font-weight: 700; }
.tonight-panel .tonight-cook:hover { background: #603b25; }

@keyframes tonight-card-flip {
  0% { opacity: 0; transform: perspective(700px) rotateY(-58deg) scale(.88); }
  66% { opacity: 1; transform: perspective(700px) rotateY(7deg) scale(1.025); }
  100% { opacity: 1; transform: perspective(700px) rotateY(0) scale(1); }
}
@media (max-width: 420px) {
  .tonight-actions { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tonight-cook { grid-column: 1 / -1; }
}
@media (prefers-reduced-motion: reduce) {
  .tonight-card { animation: none; }
}
</style>
