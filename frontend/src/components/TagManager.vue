<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { X, Plus, Trash2, Check } from 'lucide-vue-next'
import { api } from '../recipeEditing'
const props = defineProps({ catalog: Object })
const emit = defineEmits(['close', 'changed'])
const dialog = ref(null)
const error = ref('')
const groupName = ref('')
const groupId = ref('')
const tagName = ref('')
const busy = ref(false)
const renamed = ref({})
const activeGroup = computed(() => props.catalog.groups.find(group => group.id === groupId.value) || props.catalog.groups[0])
const activeTags = computed(() => props.catalog.tags.filter(tag => tag.group_id === activeGroup.value?.id))
let previousFocus
onMounted(() => { previousFocus = document.activeElement; dialog.value.showModal() })
onBeforeUnmount(() => { previousFocus?.focus?.() })
function close() { if (!busy.value) emit('close') }
async function act(path, method, body) {
  if (busy.value) return false
  busy.value = true
  error.value = ''
  try { await api(path, method, body); emit('changed'); return true }
  catch (failure) { error.value = failure.message; return false }
  finally { busy.value = false }
}
async function addGroup() {
  if (!groupName.value.trim()) return
  if (await act('/tag-groups', 'POST', { name: groupName.value.trim() })) groupName.value = ''
}
async function addTag() {
  if (!tagName.value.trim() || !activeGroup.value) return
  if (await act('/tags', 'POST', { group_id: activeGroup.value.id, name: tagName.value.trim() })) tagName.value = ''
}
async function removeTag(tag) {
  if (confirm('删除标签“' + tag.name + '”后，会同时移除它与所有食谱的关联。确定删除？')) await act('/tags/' + tag.id, 'DELETE')
}
function removeGroup() {
  const group = activeGroup.value
  if (!group) return
  if (activeTags.value.length) { error.value = '请先删除该分组内的标签，再删除空分组。'; return }
  if (confirm('删除空分组“' + group.name + '”？')) act('/tag-groups/' + group.id, 'DELETE')
}
</script>
<template>
  <dialog ref="dialog" class="tag-registry" aria-labelledby="tag-registry-title" @cancel.prevent="close" @click="event => { if (event.target === dialog) close() }">
    <header><div><h2 id="tag-registry-title">管理分组与标签</h2><p>修改名称会同步到关联食谱。</p></div><button class="icon-button" :disabled="busy" aria-label="关闭标签管理" @click="close"><X :size="18" /></button></header>
    <p v-if="error" class="alert" role="alert">{{ error }}</p>
    <div class="tag-registry-layout">
      <aside>
        <h3>标签分组</h3>
        <div class="tag-group-list"><button v-for="group in catalog.groups" :key="group.id" type="button" :aria-pressed="activeGroup?.id === group.id" @click="groupId = group.id; error = ''">{{ group.name }}<small>{{ catalog.tags.filter(tag => tag.group_id === group.id).length }}</small></button></div>
        <form @submit.prevent="addGroup"><input v-model="groupName" required maxlength="80" aria-label="新分组名称" placeholder="新分组名称" /><button class="secondary" :disabled="busy || !groupName.trim()"><Plus :size="14" />新建分组</button></form>
      </aside>
      <section v-if="activeGroup" class="tag-registry-content">
        <form class="tag-group-edit" @submit.prevent="act('/tag-groups/' + activeGroup.id, 'PATCH', { name: renamed[activeGroup.id] ?? activeGroup.name })">
          <label>分组名称<input :value="renamed[activeGroup.id] ?? activeGroup.name" required maxlength="80" @input="renamed[activeGroup.id] = $event.target.value" /></label>
          <button class="icon-button" :disabled="busy" aria-label="保存分组名称"><Check :size="17" /></button>
          <button type="button" class="icon-button danger" :disabled="busy" aria-label="删除当前分组" @click="removeGroup"><Trash2 :size="16" /></button>
        </form>
        <div class="tag-registry-tags">
          <form v-for="tag in activeTags" :key="tag.id" class="tag-registry-row" @submit.prevent="act('/tags/' + tag.id, 'PATCH', { name: renamed[tag.id] ?? tag.name })">
            <input :value="renamed[tag.id] ?? tag.name" required maxlength="80" :aria-label="'标签名称' + tag.name" @input="renamed[tag.id] = $event.target.value" />
            <button class="icon-button" :disabled="busy" :aria-label="'保存标签名称' + tag.name"><Check :size="16" /></button>
            <button type="button" class="icon-button danger" :disabled="busy" :aria-label="'删除标签' + tag.name" @click="removeTag(tag)"><Trash2 :size="16" /></button>
          </form>
          <p v-if="!activeTags.length">这个分组还没有标签。</p>
        </div>
        <form class="tag-registry-add" @submit.prevent="addTag"><input v-model="tagName" required maxlength="80" aria-label="管理页新标签名称" placeholder="在当前分组新建标签" /><button class="secondary" :disabled="busy || !tagName.trim()"><Plus :size="14" />新建标签</button></form>
      </section>
      <p v-else>先创建一个分组，再添加标签。</p>
    </div>
  </dialog>
</template>
<style scoped>
.tag-registry { width: min(800px, calc(100vw - 32px)); max-height: calc(100dvh - 40px); padding: 26px; border: 1px solid var(--border); border-radius: 18px; background: var(--surface); color: var(--ink); overflow: auto; }
.tag-registry::backdrop { background: #18291ec0; backdrop-filter: blur(5px); }
.tag-registry header { display: flex; align-items: start; justify-content: space-between; gap: 16px; }
.tag-registry h2 { font-size: 24px; margin: 0; }
.tag-registry p { font-size: 12px; color: var(--muted); line-height: 1.6; }
.tag-registry-layout { display: grid; grid-template-columns: 190px minmax(0, 1fr); gap: 26px; margin-top: 20px; }
.tag-registry h3 { font-size: 13px; margin: 0 0 12px; }
.tag-group-list { display: grid; gap: 6px; max-height: 240px; overflow: auto; }
.tag-group-list button { display: flex; justify-content: space-between; gap: 10px; padding: 10px 12px; text-align: left; border-radius: 8px; background: #eee9df; }
.tag-group-list button[aria-pressed=true] { background: #294d3e; color: #fff8e7; }
.tag-registry aside > form { display: grid; gap: 8px; margin-top: 16px; }
.tag-group-edit, .tag-registry-row { display: grid; grid-template-columns: minmax(0, 1fr) 36px 36px; gap: 8px; align-items: end; }
.tag-group-edit label { display: grid; gap: 8px; font-size: 12px; }
.tag-registry input { min-width: 0; width: 100%; }
.tag-registry-tags { max-height: 280px; overflow: auto; margin: 20px 0; display: grid; gap: 8px; }
.tag-registry-add { display: flex; gap: 8px; }
.tag-registry-add .secondary { flex: none; }
@media (max-width: 600px) {
  .tag-registry { padding: 20px; }
  .tag-registry-layout { grid-template-columns: minmax(0, 1fr); gap: 20px; }
  .tag-group-list { display: flex; overflow-x: auto; }
  .tag-group-list button { flex: none; }
  .tag-registry aside > form { display: flex; }
  .tag-registry aside > form .secondary { flex: none; }
  .tag-registry-tags { max-height: 220px; }
}
</style>
