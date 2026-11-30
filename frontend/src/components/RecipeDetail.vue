<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { X, Clock3, Users, Pencil, Trash2, ArrowUpRight, Plus, Flame, ChevronLeft, ChevronRight } from 'lucide-vue-next'
const props = defineProps({ recipe: Object, selected: Boolean, done: Object, selectionEnabled: { type: Boolean, default: true } })
defineEmits(['close', 'edit', 'remove', 'toggle', 'cook'])
const sourceName = () => props.recipe.source.platform === 'xiaohongshu' ? '小红书' : '豆果美食'
const previewIndex = ref(-1)
const closePreviewButton = ref(null)
const previewTrigger = ref(null)
let previousBodyOverflow = null
const previewImages = computed(() => {
  const images = []
  const seen = new Set()
  const add = (url, alt) => {
    if (!url || seen.has(url)) return
    seen.add(url)
    images.push({ url, alt })
  }
  add(props.recipe.cover, `${props.recipe.name}成品图`)
  for (const [index, url] of (props.recipe.images || []).entries()) add(url, `图集图片${index + 1}`)
  for (const [stepIndex, step] of (props.recipe.steps || []).entries()) {
    for (const [pictureIndex, url] of (step.images || []).entries()) {
      add(url, `步骤${stepIndex + 1}配图${pictureIndex + 1}`)
    }
  }
  return images
})
const activePreview = computed(() => previewImages.value[previewIndex.value] || null)

async function openPreview(event, url) {
  const index = previewImages.value.findIndex(image => image.url === url)
  if (index < 0) return
  previewTrigger.value = event.currentTarget
  previewIndex.value = index
  await nextTick()
  closePreviewButton.value?.focus()
}
async function closePreview() {
  previewIndex.value = -1
  await nextTick()
  if (previewTrigger.value?.isConnected) previewTrigger.value.focus()
}
function movePreview(delta) {
  const count = previewImages.value.length
  if (count > 1) previewIndex.value = (previewIndex.value + delta + count) % count
}
function previewKeys(event) {
  if (!activePreview.value) return
  if (event.key === 'Escape') {
    event.preventDefault()
    event.stopPropagation()
    closePreview()
  } else if (event.key === 'ArrowLeft') {
    event.preventDefault()
    movePreview(-1)
  } else if (event.key === 'ArrowRight') {
    event.preventDefault()
    movePreview(1)
  } else if (event.key === 'Tab') {
    const buttons = [...document.querySelectorAll('.recipe-image-viewer button:not(:disabled)')]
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
}
watch(activePreview, preview => {
  if (preview && previousBodyOverflow === null) {
    previousBodyOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
  } else if (!preview && previousBodyOverflow !== null) {
    document.body.style.overflow = previousBodyOverflow
    previousBodyOverflow = null
  }
})
onMounted(() => document.addEventListener('keydown', previewKeys))
onBeforeUnmount(() => {
  document.removeEventListener('keydown', previewKeys)
  if (previousBodyOverflow !== null) document.body.style.overflow = previousBodyOverflow
})
</script>
<template>
  <div class="overlay detail-overlay" :class="{ 'image-preview-open': activePreview }" @click.self="$emit('close')">
    <section class="modal detail">
      <button class="close" @click="$emit('close')" aria-label="关闭详情"><X /></button>
      <button v-if="recipe.cover" type="button" class="detail-cover detail-cover-button" :aria-label="'放大查看' + recipe.name + '成品图'" @click="openPreview($event, recipe.cover)"><img :src="recipe.cover" :alt="recipe.name + '成品图'" /></button>
      <div v-else class="detail-emoji">{{ recipe.emoji || '🍲' }}</div>
      <h2>{{ recipe.name }}</h2>
      <div class="detail-meta">
        <span><Clock3 :size="15" />{{ recipe.minutes ? recipe.minutes + ' 分钟' : '耗时未注明' }}</span>
        <span><Users :size="15" />{{ recipe.servings || '份数未注明' }}</span>
        <span>{{ recipe.source.author || '自建菜谱' }}</span>
      </div>
      <div v-if="recipe.tags.length" class="selected-tags detail-tags">
        <span v-for="tag in recipe.tags" :key="tag.id" class="selected-tag">{{ tag.group }} · {{ tag.name }}</span>
      </div>
      <div class="detail-actions">
        <button class="primary" @click="$emit('cook', recipe.id)"><Flame :size="15" />开始做菜</button>
        <button v-if="selectionEnabled" class="secondary" @click="$emit('toggle', recipe.id)"><Plus :size="15" />{{ selected ? '移出菜单' : '加入菜单' }}</button>
        <button class="secondary" @click="$emit('edit', recipe)"><Pencil :size="15" />编辑</button>
        <a v-if="recipe.source.url" :href="recipe.source.url" target="_blank" rel="noopener noreferrer" class="secondary">{{ sourceName() }}原文<ArrowUpRight :size="15" /></a>
        <button class="icon-button danger" @click="$emit('remove', recipe)" aria-label="删除食谱"><Trash2 :size="17" /></button>
      </div>
      <details v-if="recipe.source.original_text" class="source-text"><summary>查看导入原文</summary><p class="original-body">{{ recipe.source.original_text }}</p></details>
      <section v-if="recipe.images.length" class="original-gallery">
        <h3>图集</h3>
        <div class="image-grid"><button v-for="(url, index) in recipe.images" :key="url" type="button" class="image-preview-trigger" :aria-label="'放大查看图集图片' + (index + 1)" @click="openPreview($event, url)"><img :src="url" :alt="'图集图片' + (index + 1)" loading="lazy" /></button></div>
      </section>
      <h3>准备材料 <span>{{ recipe.ingredients.length }} 项</span></h3>
      <div v-for="item in recipe.ingredients" :key="item.id" class="ingredient-line"><span>{{ item.name }}<small v-if="item.kind === '调料'">调料</small></span><strong>{{ item.amount || '适量' }}</strong></div>
      <h3>步骤 <span>{{ recipe.steps.length }} 步</span></h3>
      <label v-for="(step, index) in recipe.steps" :key="step.id" class="cooking-step" :class="{ isdone: done[step.id] }">
        <input type="checkbox" v-model="done[step.id]" />
        <span class="step-number">{{ String(index + 1).padStart(2, '0') }}</span>
        <div class="cooking-step-content">
          <p>{{ step.text }}</p>
          <div v-if="step.images.length" class="step-pictures"><button v-for="(url, pictureIndex) in step.images" :key="url" type="button" class="image-preview-trigger" :aria-label="'放大查看步骤' + (index + 1) + '配图' + (pictureIndex + 1)" @click.stop="openPreview($event, url)"><img :src="url" :alt="'步骤' + (index + 1) + '配图' + (pictureIndex + 1)" loading="lazy" /></button></div>
        </div>
      </label>
      <div v-if="recipe.notes" class="recipe-note"><strong>备注</strong><p>{{ recipe.notes }}</p></div>
      <button class="primary wide" @click="$emit('cook', recipe.id)"><Flame :size="17" />开始做这道菜</button>
    </section>
  </div>
  <Teleport to="body">
    <Transition name="recipe-image">
      <div v-if="activePreview" class="recipe-image-backdrop" @click.self="closePreview">
        <section class="recipe-image-viewer" role="dialog" aria-modal="true" aria-labelledby="recipe-image-caption">
          <header class="recipe-image-toolbar">
            <div class="recipe-image-heading"><span>食谱图片</span><strong>{{ recipe.name }}</strong></div>
            <div class="recipe-image-tools">
              <span v-if="previewImages.length > 1" class="recipe-image-count">{{ previewIndex + 1 }} / {{ previewImages.length }}</span>
              <button ref="closePreviewButton" type="button" class="recipe-image-close" aria-label="关闭图片预览" @click="closePreview"><X :size="19" /></button>
            </div>
          </header>
          <div class="recipe-image-stage" :class="{ 'is-single-image': previewImages.length <= 1 }">
            <button v-if="previewImages.length > 1" type="button" class="recipe-image-nav" aria-label="上一张图片" @click="movePreview(-1)"><ChevronLeft :size="21" /></button>
            <div class="recipe-image-frame"><img :src="activePreview.url" :alt="activePreview.alt" /></div>
            <button v-if="previewImages.length > 1" type="button" class="recipe-image-nav" aria-label="下一张图片" @click="movePreview(1)"><ChevronRight :size="21" /></button>
          </div>
          <footer class="recipe-image-caption"><span id="recipe-image-caption" aria-live="polite">{{ activePreview.alt }}</span><span v-if="previewImages.length > 1" class="recipe-image-hint">可用键盘左右键切换</span></footer>
        </section>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.detail-cover-button {
  display: block;
  width: 100%;
  padding: 0;
  border: 0;
  background: transparent;
  cursor: zoom-in;
}
.detail-cover-button img {
  display: block;
  width: 100%;
  max-height: 360px;
  object-fit: cover;
  border-radius: 10px;
}
.image-preview-trigger {
  display: block;
  width: 100%;
  padding: 0;
  border: 0;
  border-radius: 8px;
  overflow: hidden;
  background: transparent;
  cursor: zoom-in;
}
.image-preview-trigger:hover img { filter: brightness(.94); }
.step-pictures .image-preview-trigger img { cursor: inherit; }
.detail-overlay.image-preview-open { overflow: hidden; }
.recipe-image-backdrop {
  position: fixed;
  inset: 0;
  z-index: 120;
  display: grid;
  place-items: center;
  overflow: hidden;
  padding: 28px;
  background: rgba(25, 26, 23, .86);
  backdrop-filter: blur(12px);
  color: #fff;
}
.recipe-image-viewer {
  position: relative;
  display: grid;
  grid-template-rows: 64px minmax(0, 1fr) 50px;
  width: min(100%, 1480px);
  height: min(100%, 980px);
  min-height: 0;
  padding: 0 20px;
  border: 1px solid rgba(255, 255, 255, .14);
  border-radius: 16px;
  background: rgba(35, 36, 32, .84);
  box-shadow: 0 24px 80px rgba(0, 0, 0, .38);
}
.recipe-image-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  min-width: 0;
  border-bottom: 1px solid rgba(255, 255, 255, .12);
}
.recipe-image-heading { display: grid; gap: 3px; min-width: 0; }
.recipe-image-heading>span { color: #d7bd91; font-size: 10px; }
.recipe-image-heading strong { overflow: hidden; color: #fff; font-size: 14px; font-weight: 600; text-overflow: ellipsis; white-space: nowrap; }
.recipe-image-tools { display: flex; flex: none; align-items: center; gap: 12px; }
.recipe-image-count {
  min-width: 58px;
  padding: 6px 10px;
  border: 1px solid rgba(255, 255, 255, .18);
  border-radius: 999px;
  color: #f4f0e9;
  font-size: 11px;
  text-align: center;
}
.recipe-image-close {
  display: grid;
  width: 38px;
  height: 38px;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, .22);
  border-radius: 50%;
  background: rgba(255, 255, 255, .08);
  color: #fff;
}
.recipe-image-stage {
  display: grid;
  grid-template-columns: 42px minmax(0, 1fr) 42px;
  align-items: center;
  justify-items: center;
  gap: 18px;
  min-height: 0;
  padding: 18px 0;
}
.recipe-image-stage.is-single-image { grid-template-columns: minmax(0, 1fr); }
.recipe-image-frame {
  display: grid;
  width: 100%;
  height: 100%;
  min-width: 0;
  min-height: 0;
  place-items: center;
  overflow: hidden;
  padding: 10px;
  border: 1px solid rgba(255, 255, 255, .14);
  border-radius: 12px;
  background: #171815;
}
.recipe-image-frame img {
  display: block;
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  border-radius: 6px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, .22);
}
.recipe-image-nav {
  display: grid;
  width: 38px;
  height: 38px;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, .2);
  border-radius: 50%;
  background: rgba(255, 255, 255, .08);
  color: #fff;
}
.recipe-image-nav:hover,.recipe-image-close:hover { background: #ffffff2b; }
.recipe-image-caption {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 14px;
  min-width: 0;
  margin: 0;
  color: #f3f0e9;
  font-size: 12px;
  line-height: 1.5;
  text-align: center;
}
.recipe-image-hint { color: rgba(255, 255, 255, .55); font-size: 10px; }
.recipe-image-enter-active .recipe-image-viewer,.recipe-image-leave-active .recipe-image-viewer {
  transition: opacity .2s ease, transform .2s ease;
}
.recipe-image-enter-from .recipe-image-viewer,.recipe-image-leave-to .recipe-image-viewer {
  opacity: 0;
  transform: translateY(8px) scale(.99);
}
.recipe-image-enter-active,.recipe-image-leave-active { transition: opacity .18s ease; }
.recipe-image-enter-from,.recipe-image-leave-to { opacity: 0; }
@media (max-width: 600px) {
  .recipe-image-backdrop { padding: 10px; }
  .recipe-image-viewer { grid-template-rows: 58px minmax(0, 1fr) 44px; height: min(100%, 100dvh); padding: 0 10px; border-radius: 12px; }
  .recipe-image-stage { grid-template-columns: 32px minmax(0, 1fr) 32px; gap: 6px; padding: 12px 0; }
  .recipe-image-frame { padding: 5px; border-radius: 8px; }
  .recipe-image-nav { width: 32px; height: 32px; }
  .recipe-image-close { width: 34px; height: 34px; }
  .recipe-image-tools { gap: 7px; }
  .recipe-image-count { min-width: 48px; padding: 5px 7px; font-size: 10px; }
  .recipe-image-heading strong { max-width: 42vw; font-size: 12px; }
  .recipe-image-caption { gap: 6px; font-size: 10px; }
  .recipe-image-hint { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  .recipe-image-enter-active,.recipe-image-leave-active,.recipe-image-enter-active .recipe-image-viewer,.recipe-image-leave-active .recipe-image-viewer { transition: none; }
}
</style>
