<script setup>
import { computed, onMounted, onBeforeUnmount, ref } from 'vue'
import { Clock3, Users, Pencil, Trash2, ArrowUpRight, Plus, Flame, ChevronLeft, ChevronRight } from 'lucide-vue-next'
import AppDialog from './AppDialog.vue'
const props = defineProps({ recipe: Object, selected: Boolean, done: Object, selectionEnabled: { type: Boolean, default: true } })
defineEmits(['close', 'edit', 'remove', 'toggle', 'cook'])
const sourceName = () => props.recipe.source.platform === 'xiaohongshu' ? '小红书' : '豆果美食'
const previewIndex = ref(-1)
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

function openPreview(event, url) {
  const index = previewImages.value.findIndex(image => image.url === url)
  if (index >= 0) previewIndex.value = index
}
function closePreview() { previewIndex.value = -1 }
function movePreview(delta) {
  const count = previewImages.value.length
  if (count > 1) previewIndex.value = (previewIndex.value + delta + count) % count
}
function previewKeys(event) {
  if (!activePreview.value) return
  if (event.key === 'ArrowLeft') { event.preventDefault(); movePreview(-1) }
  else if (event.key === 'ArrowRight') { event.preventDefault(); movePreview(1) }
}
onMounted(() => document.addEventListener('keydown', previewKeys))
onBeforeUnmount(() => document.removeEventListener('keydown', previewKeys))
</script>
<template>
  <AppDialog size="wide" title-id="recipe-detail-title" close-label="关闭详情" @close="$emit('close')">
    <section class="modal detail">
      <button v-if="recipe.cover" type="button" class="detail-cover detail-cover-button" :aria-label="'放大查看' + recipe.name + '成品图'" @click="openPreview($event, recipe.cover)"><img :src="recipe.cover" :alt="recipe.name + '成品图'" /></button>
      <div v-else class="detail-emoji">{{ recipe.emoji || '🍲' }}</div>
      <h2 id="recipe-detail-title">{{ recipe.name }}</h2>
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
  </AppDialog>
  <AppDialog v-if="activePreview" size="wide" title-id="recipe-image-caption" close-label="关闭图片预览" @close="closePreview">
        <section class="recipe-image-viewer">
          <header class="recipe-image-toolbar">
            <div class="recipe-image-heading"><span>食谱图片</span><strong>{{ recipe.name }}</strong></div>
            <div class="recipe-image-tools">
              <span v-if="previewImages.length > 1" class="recipe-image-count">{{ previewIndex + 1 }} / {{ previewImages.length }}</span>
            </div>
          </header>
          <div class="recipe-image-stage" :class="{ 'is-single-image': previewImages.length <= 1 }">
            <button v-if="previewImages.length > 1" type="button" class="recipe-image-nav" aria-label="上一张图片" @click="movePreview(-1)"><ChevronLeft :size="21" /></button>
            <div class="recipe-image-frame"><img :src="activePreview.url" :alt="activePreview.alt" /></div>
            <button v-if="previewImages.length > 1" type="button" class="recipe-image-nav" aria-label="下一张图片" @click="movePreview(1)"><ChevronRight :size="21" /></button>
          </div>
          <footer class="recipe-image-caption"><span id="recipe-image-caption" aria-live="polite">{{ activePreview.alt }}</span><span v-if="previewImages.length > 1" class="recipe-image-hint">可用键盘左右键切换</span></footer>
        </section>
  </AppDialog>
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
.modal.detail { width: 100%; max-width: none; margin: 0; padding: 0; border: 0; border-radius: 0; background: transparent; box-shadow: none; }
.detail > h2 { padding-right: 24px; }
.detail-cover-button { margin-bottom: 24px; }
.detail-actions { flex-wrap: wrap; }
.recipe-image-viewer { display: grid; gap: 20px; min-width: 0; }
.recipe-image-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding-right: 24px; }
.recipe-image-heading { display: grid; gap: 5px; min-width: 0; }
.recipe-image-heading > span { color: #8a967d; font-size: 11px; }
.recipe-image-heading strong { font-family: 'Noto Serif SC', 'Songti SC', serif; font-size: 22px; overflow-wrap: anywhere; }
.recipe-image-count { flex: none; border: 1px solid #e1e5d9; border-radius: 999px; padding: 6px 10px; color: #74816f; font-size: 12px; }
.recipe-image-stage { display: grid; grid-template-columns: 38px minmax(0, 1fr) 38px; gap: 12px; align-items: center; min-width: 0; }
.recipe-image-stage.is-single-image { grid-template-columns: minmax(0, 1fr); }
.recipe-image-frame { display: grid; place-items: center; min-width: 0; padding: 10px; background: #f1f2e9; border: 1px solid #e6e8dc; border-radius: 12px; }
.recipe-image-frame img { display: block; max-width: 100%; max-height: 55dvh; object-fit: contain; border-radius: 8px; }
.recipe-image-nav { width: 38px; height: 38px; padding: 0; border: 1px solid #dce2d6; border-radius: 50%; color: #52734a; background: #fffefb; }
.recipe-image-nav:hover { background: #edf0e4; }
.recipe-image-caption { display: flex; justify-content: center; flex-wrap: wrap; gap: 8px 16px; color: #74816f; font-size: 12px; line-height: 1.6; text-align: center; }
.recipe-image-hint { color: #929b89; font-size: 11px; }
@media (max-width: 600px) {
  .recipe-image-toolbar { padding-right: 20px; gap: 10px; }
  .recipe-image-heading strong { font-size: 19px; }
  .recipe-image-stage { grid-template-columns: 30px minmax(0, 1fr) 30px; gap: 6px; }
  .recipe-image-nav { width: 30px; height: 30px; }
  .recipe-image-frame { padding: 5px; }
  .recipe-image-hint { display: none; }
}
</style>
