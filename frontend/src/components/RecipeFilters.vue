<script setup>
import { computed, ref } from 'vue'
import { SlidersHorizontal, X } from 'lucide-vue-next'
const props = defineProps({ catalog: Object, recipes: Array, selected: Array, count: Number })
const emit = defineEmits(['toggle', 'clear', 'manage'])
const expanded = ref(false)
const groups = computed(() => props.catalog.groups.map(group => ({
  ...group, tags: props.catalog.tags.filter(tag => tag.group_id === group.id),
})).filter(group => group.tags.length))
const selectedTags = computed(() => props.catalog.tags.filter(tag => props.selected.includes(tag.id)))
function matches(tag) {
  const conditions = [...new Set([...props.selected, tag.id])]
  return props.recipes.filter(recipe => conditions.every(id => recipe.tag_ids.includes(id))).length
}
</script>

<template>
  <section class="recipe-filters" aria-label="食谱标签筛选">
    <div class="filter-heading">
      <button type="button" class="secondary" :aria-expanded="expanded" aria-controls="recipe-tag-options" @click="expanded = !expanded">
        <SlidersHorizontal :size="15" /> 筛选标签{{ selected.length ? `（${selected.length}）` : '' }}
      </button>
      <span class="filter-result" role="status">{{ count }} 道食谱</span>
      <button type="button" class="text-button filter-manage" @click="emit('manage')">管理分组与标签</button>
    </div>
    <div v-if="selectedTags.length" class="filter-selected">
      <button v-for="tag in selectedTags" :key="tag.id" type="button" @click="emit('toggle', tag.id)" :aria-label="'取消筛选' + tag.name">{{ tag.name }} <X :size="12" /></button>
      <button type="button" class="text-button" @click="emit('clear')">清除筛选</button>
    </div>
    <div v-if="expanded" id="recipe-tag-options" class="filter-panel">
      <p>多选时，同时满足所有已选标签。</p>
      <div v-for="group in groups" :key="group.id" class="filter-group">
        <strong>{{ group.name }}</strong>
        <div>
          <button v-for="tag in group.tags" :key="tag.id" type="button" :aria-pressed="selected.includes(tag.id)" :class="{ chosen: selected.includes(tag.id) }" @click="emit('toggle', tag.id)">{{ tag.name }} <small>{{ matches(tag) }}</small></button>
        </div>
      </div>
      <p v-if="!groups.length">还没有标签，可以在“管理分组与标签”中创建，再在食谱编辑页添加。</p>
    </div>
  </section>
</template>

<style scoped>
.recipe-filters { margin: 12px 0 20px; }
.filter-heading, .filter-selected { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; }
.filter-result { color: var(--muted); font-size: 12px; }
.filter-manage { margin-left: auto; }
.filter-selected { margin-top: 10px; }
.filter-selected > button:not(.text-button) { display: inline-flex; align-items: center; gap: 8px; padding: 7px 11px; border-radius: 20px; background: #e5eddf; color: #294d3e; font-size: 12px; }
.filter-panel { margin-top: 12px; padding: 18px; border: 1px solid var(--border); border-radius: 14px; background: var(--surface); max-height: 300px; overflow: auto; }
.filter-panel p { color: var(--muted); font-size: 12px; line-height: 1.6; margin: 0 0 14px; }
.filter-group { display: grid; grid-template-columns: 85px 1fr; gap: 12px; margin-top: 14px; align-items: start; }
.filter-group strong { padding-top: 8px; font-size: 12px; }
.filter-group > div { display: flex; flex-wrap: wrap; gap: 8px; }
.filter-group button { max-width: 100%; overflow-wrap: anywhere; white-space: normal; border: 1px solid var(--border); border-radius: 8px; padding: 8px 12px; font-size: 12px; }
.filter-group button.chosen { background: #294d3e; color: #fff8e7; border-color: #294d3e; }
.filter-group small { opacity: .7; margin-left: 6px; }
@media (max-width: 600px) { .filter-group { grid-template-columns: 1fr; gap: 7px; } .filter-manage { margin-left: 0; } }
</style>
