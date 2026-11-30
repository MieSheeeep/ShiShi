<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import RecipeEditor from './components/RecipeEditor.vue'
import RecipeDetail from './components/RecipeDetail.vue'
import ConfirmDialog from './components/ConfirmDialog.vue'
import TagManager from './components/TagManager.vue'
import LoginView from './components/LoginView.vue'
import DailyFeature from './components/DailyFeature.vue'
import AccountPanel from './components/AccountPanel.vue'
import CookingWorkspace from './components/CookingWorkspace.vue'
import KitchenFootprints from './components/KitchenFootprints.vue'
import { useCookingJournal } from './useCookingJournal.js'
import { blankRecipe, api, clearToken, getToken, onUnauthorized } from './recipeEditing'
import FridgeManager from './components/FridgeManager.vue'
import MenuReview from './components/MenuReview.vue'
import OnboardingWelcome from './components/OnboardingWelcome.vue'
import SpotlightTour from './components/SpotlightTour.vue'
import KitchenCommandHero from './components/KitchenCommandHero.vue'
import ChefEmblem from './components/ChefEmblem.vue'
import CraftLoader from './components/CraftLoader.vue'
import KitchenArtwork from './components/KitchenArtwork.vue'
import TonightPicker from './components/TonightPicker.vue'
import { loadOnboarding, saveOnboarding, markWelcomeDone, shouldShowPageGuide, markPageSeen, muteAllGuides, resetOnboarding } from './onboarding'
import { menuRecipes, restoreMenu, saveMenu } from './menuSelection'
import { setAtHome, editAmount } from './shoppingState'
import { notify, toast } from './toast'
import { Leaf, Refrigerator, ShoppingBasket, Plus, Search, ArrowUpRight, Clock3, X, Check, Link, Pencil, Trash2, ArrowRight, ChefHat, Flame, Download, Sparkles, House, NotebookPen } from 'lucide-vue-next'
const page=ref('recipes'), recipes=ref([]), query=ref(''), activeTags=ref([]), catalog=ref({groups:[],tags:[]}), tagManager=ref(false), selected=ref([]), detail=ref(null), editor=ref(null), importer=ref(false), url=ref(''), keyword=ref(''), aiPrompt=ref(''), importMeta=ref(null), busy=ref(false), notice=ref(''), error=ref(''), shopping=ref([]), have=ref([]), staples=ref([]), pantryStart=ref('inventory'), done=ref({}), barClosed=ref(false)
const journal=useCookingJournal(), journalStarting=ref(false)
const deleteTarget=ref(null), deleteBusy=ref(false), deleteError=ref('')
const cookingBusy=computed(()=>busy.value||journalStarting.value||journal.finalizing||journal.saving)
const accountOpen=ref(false), accountTab=ref('account'), aiDishes=ref([]), aiBusy=ref(false), aiError=ref(''), aiOpen=ref(true)
const user=ref(null), authReady=ref(false), avatarUrl=ref(''), nickname=ref('')
const onboarding=ref(loadOnboarding()), welcomeOpen=ref(false), newAccount=ref(false), recipesReady=ref(false)
const tonightOpen=ref(false)
const recipeCue = ref(0)
let recipeCueSerial = 0
function celebrateRecipe() {
  const cue = ++recipeCueSerial
  recipeCue.value = cue
  window.setTimeout(() => { if (recipeCue.value === cue) recipeCue.value = 0 }, 740)
}
const showPageGuide=computed(()=>Boolean(user.value&&!welcomeOpen.value&&!accountOpen.value&&!importer.value&&!editor.value&&!detail.value&&!tonightOpen.value&&shouldShowPageGuide(onboarding.value,page.value)))
const recipeNames=computed(()=>recipes.value.map(r=>r.name))
const draftDishName = computed(() => {
  const draft = journal.draft
  if (!draft) return ''
  return draft.dishes?.[0]?.name || draft.dishes?.[0]?.snapshot?.name || '当前一餐'
})
function syncOnboarding(next){
  if(!user.value)return
  onboarding.value=next
  saveOnboarding(user.value.id,next)
}
function closeWelcome(){welcomeOpen.value=false;syncOnboarding(markWelcomeDone(onboarding.value))}
async function completeWelcome(data){
  if (!welcomeOpen.value || !user.value) return
  const account = user.value.id
  const count = typeof data === 'number' ? data : (data?.importedCount ?? data?.count ?? 0)
  if (typeof data?.nickname === 'string') setNickname(data.nickname)
  const next = markWelcomeDone(onboarding.value)
  if (typeof data?.guidesMuted === 'boolean') next.guidesMuted = data.guidesMuted
  syncOnboarding(next)
  welcomeOpen.value = false
  if (data?.openAiSettings) openAiSettings()
  if (count) celebrateRecipe()
  notify(count ? `已加入 ${count} 道新手推荐菜` : '本次加入了 0 道新食谱')
  try{await load()}catch(e){if(user.value?.id===account)error.value='食谱刷新失败：'+e.message}
}
function dismissPageGuide(){syncOnboarding(markPageSeen(onboarding.value,page.value))}
function mutePageGuides(){syncOnboarding(muteAllGuides(onboarding.value))}
function replayOnboarding(){if(!user.value)return;onboarding.value=resetOnboarding(user.value.id);accountOpen.value=false;welcomeOpen.value=true}
const nav=[['recipes','首页',House,'首页'],['pantry','按食材搜菜',Refrigerator,'搜菜'],['today','厨房闯关',Flame,'闯关'],['records','下厨记录',NotebookPen,'记录']]
const pageLabel=computed(()=>({menu:'本次菜单',shopping:'采购清单'})[page.value]||nav.find(n=>n[0]===page.value)?.[1])
const selectionPage = computed(() => page.value === 'recipes' || page.value === 'pantry')
const hasSelection = computed(() => selectionPage.value && selected.value.length > 0 && !managing.value)
const showCookingPill = computed(() => journal.draft && page.value !== 'today' && page.value !== 'recipes')
watch(page,(value)=>{window.scrollTo({top:0});if(value==='records')journal.loadRecords({page:1,state:'completed',month:'',dish_key:''}).catch(()=>{})})
function navigate(value){page.value=value;error.value='';if(value==='pantry')pantryStart.value='inventory'}
function openCooking(){if(user.value&&journal.accountId===user.value.id&&journal.draft)page.value='today'}
async function beginCooking(ids){
  if(cookingBusy.value||!user.value)return
  const account=user.value.id
  journalStarting.value=true
  try{const session=await journal.start({recipe_ids:[...ids]});if(session&&user.value?.id===account&&journal.accountId===account){page.value='today';detail.value=null}}
  catch(e){if(user.value?.id===account)error.value=e.message}
  finally{if(user.value?.id===account)journalStarting.value=false}
}
const filterGroups=computed(()=>catalog.value.groups.map(g=>({...g,tags:catalog.value.tags.filter(t=>t.group_id===g.id)})).filter(g=>g.tags.length))
function toggleTag(id){activeTags.value=activeTags.value.includes(id)?activeTags.value.filter(t=>t!==id):[...activeTags.value,id]}
const filtered=computed(()=>recipes.value.filter(r=>activeTags.value.every(id=>r.tag_ids.includes(id))&&(r.name+r.ingredients.map(i=>i.name).join('')+r.tags.map(t=>t.group+t.name).join('')).includes(query.value)))
const PAGE_SIZE=11, listPage=ref(1)
const pageCount=computed(()=>Math.max(1,Math.ceil(filtered.value.length/PAGE_SIZE)))
const pagedRecipes=computed(()=>filtered.value.slice((listPage.value-1)*PAGE_SIZE,listPage.value*PAGE_SIZE))
watch([query,activeTags],()=>{listPage.value=1})
watch(pageCount,()=>{if(listPage.value>pageCount.value)listPage.value=pageCount.value})
function gotoPage(n){listPage.value=Math.min(Math.max(1,n),pageCount.value);document.querySelector('.library-tools')?.scrollIntoView({behavior:'smooth',block:'start'})}
const buyList=computed(()=>shopping.value.filter(i=>!i.pantry))
const pantryList=computed(()=>shopping.value.filter(i=>i.pantry))
const completed=computed(()=>buyList.value.filter(i=>i.checked).length)
const clearConfirm=ref(false),cancelConfirm=ref(false),shoppingSaving=ref(false)
watch(completed,()=>{if(completed.value!==buyList.value.length)clearConfirm.value=false})
function flash(msg){notice.value=msg;setTimeout(()=>notice.value='',3500)}
async function load(){const account=user.value?.id;const [rows,tags]=await Promise.all([api('/recipes'),api('/tags')]);if(!account||user.value?.id!==account)return;recipes.value=rows;recipesReady.value=true;catalog.value=tags;activeTags.value=activeTags.value.filter(id=>tags.tags.some(t=>t.id===id));if(detail.value)detail.value=rows.find(r=>r.id===detail.value.id)||null}
async function start(){const account=user.value?.id;if(!account)return;try{await Promise.all([load(),journal.loadAccount(account)]);if(user.value?.id!==account)return;selected.value=restoreMenu(localStorage,account).filter(id=>recipes.value.some(r=>r.id===id));const [items,settings,avatar,profileName]=await Promise.all([api('/shopping'),api('/settings'),api('/profile/avatar'),api('/profile/nickname')]);if(user.value?.id!==account)return;shopping.value=items;have.value=settings.ingredients;staples.value=settings.staples;avatarUrl.value=avatar.url||'';nickname.value=profileName.nickname||''}catch(e){if(user.value?.id===account)error.value=e.message}}
function setAvatar(value){avatarUrl.value=value||''}
function setNickname(value){nickname.value=value||''}
function inventoryChanged(settings){have.value=settings.ingredients;staples.value=settings.staples;aiDishes.value=[]}
function leave(){deleteTarget.value=null;journal.reset();journalStarting.value=false;user.value=null;page.value='recipes';pantryStart.value='inventory';recipes.value=[];catalog.value={groups:[],tags:[]};shopping.value=[];selected.value=[];done.value={};managing.value=false;picked.value=[];deleteConfirm.value=false;showMenu.value=false;detail.value=null;editor.value=null;tagManager.value=false;importer.value=false;have.value=[];staples.value=[];error.value='';activeTags.value=[];query.value='';listPage.value=1;barClosed.value=false;accountOpen.value=false;aiDishes.value=[];aiError.value='';avatarUrl.value='';nickname.value='';welcomeOpen.value=false;onboarding.value={welcomeDone:true,seenPages:[],guidesMuted:false}}
async function authenticated(data){
  leave()
  user.value=data.user
  onboarding.value=loadOnboarding(user.value.id)
  newAccount.value=Boolean(data.isNewUser)
  welcomeOpen.value=newAccount.value&&!onboarding.value.welcomeDone
  await start()
}
async function boot(){if(!getToken()){authReady.value=true;return}try{user.value=await api('/auth/me')}catch{clearToken()}authReady.value=true;if(user.value){onboarding.value=loadOnboarding(user.value.id);await start()}}
async function signOut(){try{await api('/auth/logout','POST')}catch{}clearToken();leave()}
onUnauthorized(leave)
onMounted(boot)
function sourceLabel(recipe){return recipe.source.platform==='xiaohongshu'?'小红书':recipe.source.platform==='douguo'?'豆果美食':(recipe.source.author==='掌勺计划示例'||recipe.source.author==='食拾示例')?'内置示例':(recipe.source.author==='掌勺计划精选'||recipe.source.author==='食拾精选')?'掌勺计划精选':recipe.source.author==='AI 生成草稿'?'AI 生成':'手动录入'}
function edit(r){editor.value=JSON.parse(JSON.stringify(r||blankRecipe()));importMeta.value=null;detail.value=null;error.value=''}
async function importLink(){busy.value=true;error.value='';try{editor.value=await api('/imports','POST',{url:url.value});importMeta.value=null;importer.value=false;flash('已提取，请核对材料和步骤后保存')}catch(e){error.value=e.message}finally{busy.value=false}}
async function searchImport(){busy.value=true;error.value='';try{const r=await api('/imports/search','POST',{keyword:keyword.value});editor.value=r.draft;importMeta.value=r.meta;importer.value=false;flash('已提取，请核对材料和步骤后保存')}catch(e){error.value=e.message}finally{busy.value=false}}
async function nextImport(){busy.value=true;error.value='';try{const r=await api('/imports/search','POST',{keyword:importMeta.value.keyword,index:importMeta.value.index+1});editor.value=r.draft;importMeta.value=r.meta}catch(e){error.value=e.message}finally{busy.value=false}}
async function aiGenerate(){busy.value=true;error.value='';try{editor.value=await api('/imports/generate','POST',{prompt:aiPrompt.value});importMeta.value=null;importer.value=false;flash('AI 已生成草稿，请核对后保存')}catch(e){error.value=e.message}finally{busy.value=false}}
async function save(value){busy.value=true;error.value='';try{const r=value||editor.value;await api('/recipes'+(r.id?'/'+r.id:''),r.id?'PUT':'POST',r);editor.value=null;importMeta.value=null;await load();celebrateRecipe();flash('已保存到我的食谱')}catch(e){error.value=e.message}finally{busy.value=false}}
function remove(recipe) {
  deleteError.value = ''
  deleteTarget.value = recipe
}

async function confirmRemove() {
  const recipe = deleteTarget.value
  const account = user.value
  if (!recipe || deleteBusy.value) return
  deleteBusy.value = true
  deleteError.value = ''
  try {
    await api('/recipes/' + recipe.id, 'DELETE')
    if (user.value !== account) return
    deleteTarget.value = null
    detail.value = null
    selected.value = selected.value.filter(id => id !== recipe.id)
    recipes.value = recipes.value.filter(item => item.id !== recipe.id)
    notify('食谱已删除')
    await load()
  } catch (e) {
    if (user.value !== account) return
    if (deleteTarget.value === recipe) deleteError.value = e.message
    else error.value = e.message
  } finally {
    deleteBusy.value = false
  }
}
function toggle(id){
  if(selected.value.includes(id)){selected.value=selected.value.filter(x=>x!==id);return}
  selected.value=[...selected.value,id];barClosed.value=false
}
function closeBar(){barClosed.value=true}
const showMenu=ref(false)
const selectedRecipes=computed(()=>menuRecipes(recipes.value,selected.value))
function openMenu(){showMenu.value=false;page.value='menu';error.value=''}
watch(selected,ids=>{if(user.value)saveMenu(localStorage,user.value.id,ids)},{flush:'sync'})
function removeSelected(id){selected.value=selected.value.filter(x=>x!==id);if(!selected.value.length)showMenu.value=false}
function clearSelected(){selected.value=[];showMenu.value=false}
const managing=ref(false), picked=ref([]), deleteConfirm=ref(false)
function startManage(){managing.value=true;picked.value=[];deleteConfirm.value=false}
function exitManage(){managing.value=false;picked.value=[];deleteConfirm.value=false}
function pickRecipe(id){picked.value=picked.value.includes(id)?picked.value.filter(x=>x!==id):[...picked.value,id];deleteConfirm.value=false}
async function removePicked(){busy.value=true;error.value='';try{const ids=picked.value.slice();for(const id of ids)await api('/recipes/'+id,'DELETE');selected.value=selected.value.filter(id=>!ids.includes(id));exitManage();await load();flash(`已删除 ${ids.length} 道食谱`)}catch(e){error.value=e.message}finally{busy.value=false}}
function goPantry(){pantryStart.value='match';page.value='pantry'}
async function generate(){busy.value=true;clearConfirm.value=false;cancelConfirm.value=false;try{shopping.value=await api('/shopping','POST',{ids:selected.value});page.value='shopping';detail.value=null;flash('已合并采购清单')}catch(e){error.value=e.message}finally{busy.value=false}}
async function aiSuggest(){aiBusy.value=true;aiError.value='';try{const data=await api('/ai/suggest','POST',{ingredients:have.value,staples:staples.value});aiDishes.value=data.dishes;aiOpen.value=true}catch(e){aiError.value=e.message}finally{aiBusy.value=false}}
async function openAiSettings(){accountTab.value='settings';accountOpen.value=true}
function openAccount(){accountTab.value='account';accountOpen.value=true}
async function persist(){shoppingSaving.value=true;try{await api('/shopping','PUT',{items:shopping.value})}catch(e){error.value='清单保存失败：'+e.message}finally{shoppingSaving.value=false}}
function markHome(item,value){if(shoppingSaving.value)return;Object.assign(item,setAtHome(item,value));clearConfirm.value=false;persist()}
function amountChanged(item){Object.assign(item,editAmount(item,item.amount));clearConfirm.value=false;persist()}
async function finishShopping(){try{await api('/shopping','PUT',{items:[]});shopping.value=[];clearConfirm.value=false;cancelConfirm.value=false;flash('采购完成，清单已清空')}catch(e){error.value=e.message}}
async function cancelShopping(){try{await api('/shopping','PUT',{items:[]});shopping.value=[];clearConfirm.value=false;cancelConfirm.value=false;flash('已取消本次采购，清单已清空')}catch(e){error.value=e.message}}
function exportList(){const text=buyList.value.map(i=>`${i.checked?'☑':'☐'} ${i.name} ${i.amount}`).join('\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));a.download='掌勺计划采购清单.txt';a.click();URL.revokeObjectURL(a.href)}
</script>

<template>
<div v-if="!authReady" class="auth-screen"><CraftLoader label="正在推开厨房门…" /></div>
<LoginView v-else-if="!user" @authenticated="authenticated"/>
<div v-else class="layout" :class="{
  'has-selection-bar': (hasSelection && !barClosed) || (managing && page === 'recipes'),
  'has-selection-tab': hasSelection && barClosed,
  'has-cooking-pill': showCookingPill,
}">
  <aside class="sidebar">
    <a class="brand" href="#" @click.prevent="page='recipes'"><span class="brand-symbol"><KitchenArtwork /></span><span>掌勺计划<small>CHEF PLAN</small></span></a>
    <div class="mobile-profile"><span class="mobile-nickname">{{ nickname || user.username }}</span><button class="mobile-avatar" @click="openAccount" :aria-label="'账号管理：' + (nickname || user.username)" title="账号管理"><img v-if="avatarUrl" :src="avatarUrl" alt="" /><template v-else>{{ (nickname || user.username).slice(0, 1) }}</template></button></div>
    <p class="sidebar-label">我的厨房</p>
    <nav aria-label="厨房导航"><button v-for="[id,label,icon,shortLabel] in nav" :key="id" :class="{active:page===id}" :aria-current="page===id?'page':undefined" @click="navigate(id)" :aria-label="label"><component :is="icon" :size="19"/><span class="nav-label">{{label}}</span><span class="mobile-nav-label" aria-hidden="true">{{shortLabel}}</span></button></nav>
    <div class="sidebar-note"><span>一餐一饭，好好生活。</span><p>把散落的好味道，<br>收进自己的小厨房。</p><Leaf :size="40" stroke-width="1"/></div>
    <div class="profile"><button class="avatar craft-tip-below" @click="openAccount" aria-label="账号管理" data-tip="账号管理、段位与引导"><img v-if="avatarUrl" :src="avatarUrl" alt="我的头像"/><template v-else>{{user.username.slice(0,1)}}</template></button><div class="profile-meta"><strong>{{nickname||user.username}}</strong><small class="profile-level">{{journal.summary.level.title}} · {{journal.summary.level.stars}} 星</small></div></div>
  </aside>
  <main>
    <header class="topbar"><span>我的厨房 <span class="slash">/</span> {{pageLabel}}</span><span class="top-right"><span class="top-tip"><Leaf :size="14"/> 每一份收藏，都是下一餐的灵感</span><button class="top-account top-account-btn" @click="openAccount" title="账号管理"><i></i>{{user.username}}</button></span></header>
    <div class="content">
      <SpotlightTour v-if="showPageGuide" :key="page" :page="page" @dismiss="dismissPageGuide" @mute-all="mutePageGuides" />
      <div v-if="error&&!editor&&!importer" class="alert" role="alert">{{error}}<button @click="error=''">×</button></div>
      <div :key="page" class="kitchen-page">
      <template v-if="page==='recipes'">
        <KitchenCommandHero
          :nickname="nickname || user.username" :level-title="journal.summary.level.title"
          :stars="journal.summary.level.stars" :meals="journal.summary.meals"
          :pantry-count="have.length + staples.length" :recipe-count="recipes.length"
          :draft-dish-name="draftDishName" :recipe-cue="recipeCue"
          @import="importer=true;error=''" @tonight="tonightOpen=true"
          @quest="navigate('today')" @resume-cooking="openCooking" @starter="welcomeOpen=true" />
        <section v-if="recipesReady&&!recipes.length" class="onboarding-empty art-sample">
          <KitchenArtwork class="home-empty-art" scene="kitchen" state="invite" />
          <h2>你的食谱库还是空的</h2>
          <div class="onboarding-actions">
            <button type="button" class="primary" @click="welcomeOpen=true">挑几道新手推荐菜</button>
            <button type="button" class="secondary" @click="importer=true;error=''">导入食谱</button>
            <button type="button" class="secondary" @click="edit()">手写食谱</button>
          </div>
        </section>
        <div class="home-utility-bar">
          <section class="library-tools" data-tour="recipe-search"><label class="search"><Search :size="16"/><input v-model="query" placeholder="搜索菜名、食材或标签" aria-label="搜索食谱"/></label></section>
          <DailyFeature data-tour="daily-strip" @collect="edit"/>
        </div>
        <div class="filter-toolbar"><div class="filter-groups"><div v-for="group in filterGroups" :key="group.id" class="tag-choice-group"><strong>{{group.name}}</strong><div class="tag-options"><button v-for="tag in group.tags" :key="tag.id" :class="{chosen:activeTags.includes(tag.id)}" :aria-pressed="activeTags.includes(tag.id)" @click="toggleTag(tag.id)">{{tag.name}}</button></div></div><button v-if="activeTags.length" class="text-button" @click="activeTags=[]">清除</button></div><div class="library-actions"><button class="text-button" @click="tagManager=true">标签</button><button class="text-button" @click="edit()"><Plus :size="14"/>手写</button><button v-if="!managing" class="text-button" @click="startManage">管理</button></div></div>
        <div class="recipe-grid" data-tour="recipe-grid"><article v-for="(r,index) in pagedRecipes" :key="r.id" class="recipe-card" :class="{picked:picked.includes(r.id)}" @click="managing?pickRecipe(r.id):detail=r"><div class="card-art" :class="['tone-'+(index%6),{'has-cover':r.cover}]"><img v-if="r.cover" class="card-cover" :src="r.cover" :alt="r.name+'成品图'" loading="lazy"/><span v-else class="food-emoji">{{r.emoji||'🍲'}}</span><span class="card-source">{{sourceLabel(r)}}</span><button class="select-recipe" :class="{checked:managing?picked.includes(r.id):selected.includes(r.id)}" @click.stop="managing?pickRecipe(r.id):toggle(r.id)" :aria-label="(managing?'选择删除':'选择')+r.name"><Check v-if="managing?picked.includes(r.id):selected.includes(r.id)" :size="16"/><Plus v-else :size="16"/></button></div><div class="card-body"><div class="card-title"><h3>{{r.name}}</h3><ArrowUpRight :size="16"/></div><p>{{r.ingredients.slice(0,3).map(i=>i.name).join(' · ')}}</p><div class="card-bottom"><span class="small-tag">{{r.tags.slice(0,2).map(t=>t.name).join(' · ')||'未分类'}}</span><span class="card-duration"><Clock3 :size="12"/>{{r.minutes? r.minutes+' 分钟':'未注明'}}</span><button v-if="!managing" type="button" class="card-cook-btn" :disabled="cookingBusy" :aria-label="'开火：' + r.name" @click.stop="beginCooking([r.id])"><Flame :size="13" aria-hidden="true"/> 开火</button></div></div></article><button class="add-card" @click="importer=true;error='' "><span><Plus :size="22"/></span><strong>导入新食谱</strong><p>豆果、小红书或 AI 生成</p></button></div>
        <div class="recipe-pager" v-if="pageCount>1"><button class="text-button" :disabled="listPage<=1" @click="gotoPage(listPage-1)">上一页</button><span class="pager-info">{{listPage}} / {{pageCount}}</span><button class="text-button" :disabled="listPage>=pageCount" @click="gotoPage(listPage+1)">下一页</button></div>
        <p v-if="recipes.length&&!filtered.length" class="empty">还没有匹配的食谱，换个词或导入一道新菜吧。</p>
      </template>
      <FridgeManager v-if="page==='pantry'" :recipes="recipes" :selected="selected" :initial-view="pantryStart" @change="inventoryChanged" @detail="detail=$event" @select="toggle" @cook="beginCooking([$event])" @generated="editor=$event;importMeta=null" @open-ai-settings="openAiSettings"/>
      <CookingWorkspace v-if="page==='today'" :journal="journal" :recipes="recipes" :pantry-count="have.length+staples.length" @browse="page='recipes'" @pantry="goPantry" @records="page='records'" @start-recipe="beginCooking([$event])"/>
      <KitchenFootprints v-if="page==='records'" :journal="journal" :recipes="recipes" @browse="page='recipes'" @cook="openCooking"/>
      <div v-if="page==='menu'||page==='shopping'" class="shopping-flow-nav" aria-label="菜单与采购"><button :class="{chosen:page==='menu'}" @click="openMenu">本次菜单（{{selected.length}}）</button><button :class="{chosen:page==='shopping'}" @click="page='shopping'">采购清单</button></div>
      <MenuReview v-if="page==='menu'" :recipes="selectedRecipes" :busy="busy" :has-list="shopping.length>0" @remove="removeSelected" @browse="page='recipes'" @match="goPantry" @generate="generate" @detail="detail=$event" @shopping="page='shopping'"/>
      <template v-if="page==='shopping'"><section class="page-heading"><div><div class="eyebrow">A LITTLE PREPARATION</div><h1>采购清单<span class="title-dot">.</span></h1><p>把几道菜的材料，整理成一次从容的采购。</p></div><div class="heading-actions"><button v-if="buyList.length" class="secondary" data-tour="shopping-export" @click="exportList"><Download :size="17"/> 导出清单</button></div></section><section v-if="shopping.length" class="shopping-panel"><div class="shopping-heading"><strong>这次要买的材料</strong><span>{{completed}} / {{buyList.length}} 已备齐</span></div><div class="progress"><span :style="{width:(buyList.length?completed/buyList.length*100:0)+'%'}"></span></div><div v-for="(item,index) in buyList" :key="index" class="shopping-row" :data-tour="index === 0 ? 'shopping-items' : undefined" :class="{isdone:item.checked}"><input type="checkbox" v-model="item.checked" :disabled="shoppingSaving" @change="persist" :aria-label="'已备齐'+item.name"/><div><strong>{{item.name}}</strong><button class="text-button pantry-toggle" :disabled="shoppingSaving" @click="markHome(item,true)">家里已备足</button><details><summary>{{item.sources.length}} 份用料来源</summary><p v-for="s in item.sources">{{s.recipe}}：{{s.original}}</p></details><p v-if="item.pantryNote" class="pantry-note">{{item.pantryNote}}</p></div><input class="amount-input" v-model="item.amount" :disabled="shoppingSaving" @change="amountChanged(item)" @keydown.enter="$event.target.blur()" :aria-label="item.name+'用量'"/></div><p v-if="!buyList.length" class="empty">这次的材料冰箱里都有了，不用再买。</p><div v-if="pantryList.length" class="pantry-have"><strong>冰箱里已有，不计入清单</strong><div class="chip-row"><span v-for="item in pantryList" :key="item.name" class="pantry-chip">{{item.name}}<em v-if="item.amount">{{item.amount}}</em><button type="button" :disabled="shoppingSaving" :aria-label="'改为采购'+item.name" @click="markHome(item,false)">改为采购</button></span></div></div><p class="muted">用量可直接修改；不同计量类别和模糊用量分别保留。</p><div class="shopping-foot" data-tour="shopping-finish"><button v-if="!clearConfirm&&!cancelConfirm" class="primary" :disabled="shoppingSaving||completed!==buyList.length" @click="clearConfirm=true"><Check :size="16"/> 完成并清空清单</button><button v-if="!clearConfirm&&!cancelConfirm" class="primary" @click="cancelConfirm=true">取消采购</button><template v-if="clearConfirm"><span class="muted">确认清空？已买的记录会一起移除。</span><button class="primary" @click="finishShopping">确定清空</button><button class="text-button" @click="clearConfirm=false">再想想</button></template><template v-else-if="cancelConfirm"><span class="muted">确认取消这次采购？清单会被清空。</span><button class="primary" @click="cancelShopping">确定取消</button><button class="text-button" @click="cancelConfirm=false">再想想</button></template></div></section><div v-else class="empty-panel"><ShoppingBasket :size="54" stroke-width="1"/><h2>下一餐，从选几道菜开始</h2><p>在食谱卡片上点「＋」，再生成合并采购清单。</p><div class="empty-actions"><button class="primary" data-tip="从食谱库选几道菜" @click="page='recipes'">去选菜 <ArrowRight :size="16"/></button><button class="primary" data-tip="用手边食材找菜" @click="goPantry"><Refrigerator :size="16"/> 去冰箱看看能做什么</button></div></div></template>
      </div>
    </div>
    <button v-if="showCookingPill" type="button" class="live-cooking-pill" @click="openCooking()">
      <ChefEmblem :size="18" />
      <span>正在掌勺：{{ draftDishName }} · 回到灶台</span>
    </button>
  </main>
  <div v-if="managing&&page==='recipes'" class="selection-bar"><span><strong>{{picked.length}}</strong> 道食谱已选</span><template v-if="!deleteConfirm"><button class="text-button" @click="exitManage">取消</button><button class="danger-button" :disabled="!picked.length||busy" @click="deleteConfirm=true">删除所选</button></template><template v-else><span>确认删除？删除后无法恢复。</span><button class="danger-button" :disabled="busy" @click="removePicked">确定删除</button><button class="text-button" @click="deleteConfirm=false">再想想</button></template></div>
  <template v-if="selectionPage">
    <Transition name="tab-pop"><button v-if="hasSelection && barClosed" class="bar-tab" @click="barClosed=false" :aria-label="`展开已选菜单，${selected.length} 道`"><ShoppingBasket :size="18"/><span>{{selected.length}}</span></button></Transition>
    <Transition name="fade-up"><div v-if="hasSelection && !barClosed && showMenu" class="selection-preview"><div class="preview-head"><strong>已选 {{selected.length}} 道</strong><div class="preview-head-actions"><button class="text-button danger-text" @click="clearSelected">清空</button><button class="text-button" @click="showMenu=false">关闭</button></div></div><div class="chip-row"><span v-for="r in selectedRecipes" :key="r.id" class="pantry-chip">{{r.name}}<button type="button" @click="removeSelected(r.id)" :aria-label="'移除'+r.name">×</button></span></div></div></Transition>
    <Transition name="bar-collapse"><div v-if="hasSelection && !barClosed" class="selection-bar"><span><strong>{{selected.length}}</strong> 道菜已选好</span><button class="text-button" @click="showMenu=!showMenu">{{showMenu?'隐藏':'查看'}}</button><button class="text-button" @click="closeBar">收起</button><button class="primary" :disabled="busy" @click="openMenu">确认菜单 <ArrowRight :size="16"/></button><button class="primary" :disabled="cookingBusy" @click="beginCooking(selected)">去做饭 <ChefHat :size="16"/></button></div></Transition>
  </template>
  <div v-if="notice" class="toast" role="status"><Check :size="17"/>{{notice}}</div>
  <div v-if="toast.message" class="toast app-toast" role="status"><Check :size="17"/>{{toast.message}}</div>
  <div v-if="importer" class="overlay" @click.self="!busy&&(importer=false)"><section class="modal import-modal"><button class="close" @click="importer=false" :disabled="busy" aria-label="关闭"><X/></button><span class="modal-icon"><Link :size="27"/></span><div class="eyebrow">SAVE YOUR NEXT FAVORITE</div><h2>留住一道好味道</h2><form @submit.prevent="importLink"><label>链接或分享文案<textarea v-model="url" required rows="2" placeholder="粘贴豆果菜谱链接、小红书完整分享链接或 xhslink.com 短链"/></label><button class="primary wide" :disabled="busy||!url.trim()">{{busy?'正在读取页面并提取…':'提取食谱'}} <ArrowRight :size="17"/></button></form><form class="import-search" @submit.prevent="searchImport"><label>按菜名在豆果搜索<textarea v-model="keyword" required maxlength="30" rows="2" placeholder="例如：番茄炒蛋"/></label><button class="primary wide" :disabled="busy||!keyword.trim()">{{busy?'正在搜索并提取…':'搜索豆果'}} <Search :size="17"/></button></form><form class="import-ai" @submit.prevent="aiGenerate"><label>让 AI 写一道菜<small>描述口味、人数或手边食材，AI 生成草稿后仍需你核对</small><textarea v-model="aiPrompt" required maxlength="120" rows="2" placeholder="例如：30 分钟能做完的两人份下饭菜"/></label><button class="primary wide" :disabled="busy||!aiPrompt.trim()">{{busy?'AI 正在写…':'AI 生成食谱'}} <Sparkles :size="17"/></button></form><div v-if="error" class="alert">{{error}}</div><button class="text-button" @click="importer=false;edit()">也可以手动录入一道菜 <Pencil :size="14"/></button></section></div>
  <RecipeEditor v-if="editor" :key="importMeta?importMeta.index:'editor'" :recipe="editor" :catalog="catalog" :busy="busy" :error="error" :search-meta="importMeta" @cancel="editor=null;importMeta=null" @save="save" @next="nextImport" @catalog-change="load" @manage-tags="tagManager=true"/>
  <RecipeDetail v-if="detail" :key="detail.id" :recipe="detail" :done="done" :selected="selected.includes(detail.id)" @close="detail=null" @edit="edit" @remove="remove" @toggle="toggle" @cook="beginCooking([$event])"/>
  <TagManager v-if="tagManager" :catalog="catalog" @close="tagManager=false" @changed="load"/>
  <AccountPanel v-if="accountOpen" :username="user.username" :nickname="nickname" :avatar="avatarUrl" :level="journal.summary.level" :meals="journal.summary.meals" :initial-tab="accountTab" @close="accountOpen=false" @logout="signOut" @avatar-changed="setAvatar" @nickname-changed="setNickname" @replay-onboarding="replayOnboarding"/>
  <OnboardingWelcome v-if="welcomeOpen" :existing-names="recipeNames"
    @close="closeWelcome" @completed="completeWelcome" @imported="completeWelcome"/>
  <TonightPicker v-if="tonightOpen" :recipes="recipes" @close="tonightOpen = false"
    @detail="detail = $event; tonightOpen = false" @cook="tonightOpen = false; beginCooking([$event])" />
  <ConfirmDialog v-if="deleteTarget" title="删除食谱"
    :message="`确定删除「${deleteTarget.name}」吗？删除后无法恢复。`"
    confirm-label="删除食谱" :busy="deleteBusy"
    @cancel="deleteTarget=null" @confirm="confirmRemove">
    <p v-if="deleteError" class="craft-confirm-error" role="alert">{{ deleteError }}</p>
  </ConfirmDialog>

</div>
</template>
<style>
.import-modal{padding:32px 34px}
.import-modal .close{border:1.5px solid #93a583;background:#fff}
.import-modal form{margin-top:16px}
.import-modal textarea{min-height:56px}
.import-modal label small{font-size:11px;color:#98a08e;letter-spacing:0;line-height:1.6;margin-top:-3px}
.provider-picks{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 4px}
.provider-pick{display:inline-flex;align-items:center;gap:5px;padding:8px 14px;border:1px solid var(--border);border-radius:999px;background:#fff;font:inherit;font-size:12px;font-weight:600;color:#4d5745;cursor:pointer}
.provider-pick.picked{border-color:#5e7a4e;background:#f2f5e6;color:#3f5334}
.provider-hint{margin:8px 0 0;font-size:11px;color:#8b937f}
.ai-actions{display:flex;gap:10px;margin-top:14px}
.ai-actions .primary,.ai-actions .secondary{flex:1}
.ai-ok{margin:10px 0 0;font-size:12px;color:#5e7a4e;font-weight:600}
.pantry-run{display:flex;gap:12px;margin-top:6px}
.pantry-run button{flex:1;justify-content:center}
.ai-dishes{margin-top:18px;padding-top:16px;border-top:1px dashed #e3e7d8}
.ai-dishes-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:4px}
.ai-dish{display:flex;align-items:center;justify-content:space-between;gap:14px;margin-top:10px;padding:12px 14px;border:1px solid #e6eadb;border-radius:10px;background:#fbfcf6}
.ai-dish h3{margin:0;font-size:15px}
.ai-dish p{margin:4px 0 0;font-size:12px;line-height:1.6;color:#7c8571}
.ai-setup{padding:34px 36px;max-height:88vh;overflow:auto}
.ai-setup label{margin-top:12px}
.ai-later{display:block;margin:14px auto 0;font-size:12px}
.account-panel{padding:34px 36px;max-height:88vh;overflow:auto}
.account-head{display:flex;align-items:center;gap:16px}
.base-line{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.base-line .secondary,.base-line .text-button{margin:0}
.account-username{margin:4px 0 12px;font-size:12.5px;color:#3f4a36}
.account-panel .nickname-line{display:flex;align-items:flex-end;gap:8px;margin:0}
.account-panel .nickname-line label{flex:1;min-width:0;margin:0}
.account-panel .nickname-line input{min-height:44px;width:100%}
.account-panel .nickname-line .primary{flex:none;margin:0;height:44px;padding:0 18px;white-space:nowrap}
.nickname-ok{margin:0;font-size:11px;color:#57783f}
.account-head .modal-icon{margin-bottom:0;flex:none}
.account-head-text{min-width:0}
.account-head-text h2{margin:2px 0 4px}
.account-head-text .muted{margin:0;font-size:11px}
.level-head{display:flex;align-items:center;justify-content:space-between;gap:14px}
.level-head .secondary{flex:none;margin:0}
.level-label{display:block;font-size:10px;letter-spacing:.12em;color:#98a08e}
.level-title{display:block;margin-top:3px;font-size:17px;font-family:'Noto Serif SC',Georgia,serif}
.level-hint{margin:4px 0 0;font-size:11px;color:#8b937f}
.level-bar{margin-top:12px;height:6px;border-radius:999px;background:#eceee5;overflow:hidden}
.level-bar span{display:block;height:100%;border-radius:999px;background:#8fa676;transition:width .3s ease}
.level-ladder{list-style:none;margin:14px 0 0;padding:0;display:grid;gap:8px}
.level-ladder li{display:flex;gap:10px;align-items:flex-start;padding:9px 11px;border:1px solid #eceee5;border-radius:9px}
.level-ladder li.current{border-color:#9aa88a;background:#f7f8f2}
.level-main{display:flex;align-items:center;gap:12px;min-width:0}
.level-text{min-width:0}
.level-badge{position:relative;flex:none;width:52px;height:52px;border-radius:14px;display:grid;place-items:center;color:#fff;font-size:24px;font-family:'Noto Serif SC',Georgia,serif;letter-spacing:0;box-shadow:inset 0 -6px 12px rgba(0,0,0,.12)}
.level-badge em{position:absolute;right:-6px;bottom:-7px;font-style:normal;font-size:9px;letter-spacing:1px;color:#b07c26;background:#fff;border:1px solid #eadfc8;border-radius:999px;padding:1px 5px}
.level-badge.is-bronze{background:linear-gradient(135deg,#a97655,#6d4632)}
.level-badge.is-silver{background:linear-gradient(135deg,#c2cbd2,#87939d)}
.level-badge.is-gold{background:linear-gradient(135deg,#e6bb63,#b17f28)}
.level-badge.is-platinum{background:linear-gradient(135deg,#7ecdc6,#3d8d88)}
.level-badge.is-diamond{background:linear-gradient(135deg,#93bdea,#4a7fc1)}
.level-badge.is-star{background:linear-gradient(135deg,#a291e6,#6952bd)}
.level-badge.is-king{background:linear-gradient(135deg,#eab254,#a4551d)}
.level-ladder .level-badge{width:28px;height:28px;border-radius:8px;font-size:14px;box-shadow:none}
.level-ladder .level-badge em{display:none}
.level-ladder strong{font-size:12.5px}
.level-ladder p{margin:2px 0 0;font-size:11px;line-height:1.6;color:#8b937f}
.level-rule{margin:12px 0 0;font-size:11px;color:#8b937f}
.account-tabs{display:flex;gap:6px;margin:18px 0 4px;padding:4px;border:1px solid #eceee5;border-radius:10px;background:#f7f8f2}
.account-tabs button{flex:1;padding:9px 12px;border:0;border-radius:8px;background:transparent;font:inherit;font-size:13px;font-weight:600;color:#7c8571;cursor:pointer}
.account-tabs button.chosen{background:#fff;color:#3f5334;box-shadow:0 1px 3px rgba(76,83,58,.12)}
.account-block{margin-top:22px;padding-top:18px;border-top:1px solid #eceee5}
.account-block h3{display:flex;align-items:center;gap:8px;margin:0 0 6px;font-size:15px}
.account-block label{margin-top:10px}
.account-block .small{margin:0 0 10px;font-size:11px;color:#8b937f}
.danger-block h3{color:#a4442f}
.danger-outline{width:100%;margin-top:8px;padding:12px;border:1.5px solid #c96a52;border-radius:8px;background:#fff;color:#a4442f;font:inherit;font-size:13px;font-weight:600;cursor:pointer}
.danger-solid{flex:1;padding:12px;border:0;border-radius:8px;background:#b4543c;color:#fff;font:inherit;font-size:13px;font-weight:700;cursor:pointer}
.danger-solid:disabled{opacity:.45;cursor:not-allowed}
.top-right{display:flex;align-items:center;gap:18px}
.top-account{display:flex;align-items:center;gap:8px;font-size:11px;color:#5d6f5f}
.top-account-btn{border:0;background:transparent;padding:4px 6px;border-radius:6px;cursor:pointer;font:inherit}
.top-account-btn:hover{background:var(--soft)}
.top-account i{display:inline-block;width:6px;height:6px;background:#73976b;border-radius:50%}
.mobile-profile{display:none}
.app-toast{z-index:80}
.primary.is-saved,.secondary.is-saved{background:#6f8f5f;border-color:#6f8f5f;color:#fff}
.profile{flex-wrap:wrap}
.profile .avatar{border:0;padding:0;overflow:hidden;cursor:pointer;font-size:19px;width:48px;height:48px;transition:box-shadow .15s ease}
.profile .avatar:hover{box-shadow:0 0 0 2px rgba(198,97,63,.35)}
.profile .avatar img{width:100%;height:100%;object-fit:cover;display:block}
.profile-meta{display:grid;gap:4px;min-width:0}
.profile-meta strong{font-size:12.5px;font-weight:600;color:var(--ink,#191816);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.profile-meta .profile-level{margin:0;font-size:10.5px;color:#897755}
.avatar-editor{display:grid;grid-template-columns:62px minmax(0,1fr);gap:16px;align-items:start;margin-top:12px}
.account-panel .avatar-preview{width:62px;height:62px;font-size:24px;overflow:hidden;background:#ece6d8;color:#897755;font-family:serif;border-radius:50%;display:grid;place-items:center}
.account-panel .avatar-preview img{width:100%;height:100%;object-fit:cover;display:block}
.avatar-actions{display:grid;gap:8px;min-width:0}
.avatar-actions .secondary{margin:0}
.avatar-actions .avatar-hint{margin:0;font-size:11px;color:#8b937f}
.avatar-file{display:none}
.auth-screen{min-height:100vh;display:grid;place-items:center;background:#f8f9f5}
.card-art.has-cover{background:#e9ece2}
.card-cover{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:1}
.card-art.has-cover .card-source{z-index:3}
.card-art.has-cover .select-recipe{z-index:4}
.detail-cover{height:210px;border-radius:10px;overflow:hidden;margin-bottom:24px;background:#edf0e3}
.detail-cover img{width:100%;height:100%;object-fit:cover;display:block}
@media(max-width:650px){.top-account{display:none}}
.import-search{margin-top:20px}
.pantry-form{display:grid;gap:14px}
.pantry-block{display:grid;gap:10px;padding:16px 18px;border:1px solid #c3cdae;border-radius:14px;background:#f2f5e6}
.pantry-block-head strong{font-size:13px;color:#3f4735}
.pantry-actions{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:6px}
.pantry-actions button{display:inline-flex;align-items:center;justify-content:center;gap:9px;margin:0;padding:16px 20px;font-size:14px;font-weight:600;border:1.5px solid #8a9a74;border-radius:12px;background:#fff;color:#3f4735;box-shadow:0 1px 3px rgba(76,83,58,.08)}
.pantry-actions button:hover{background:#eef2e3;border-color:#6f7f59}
@media(max-width:650px){.pantry-actions{grid-template-columns:1fr}}
.pantry-block-head{display:flex;align-items:baseline;justify-content:space-between;gap:12px}
.pantry-block-head .muted{font-size:11px;margin:0}
.picker-row{max-height:220px;overflow:auto;padding:12px;border:1px solid #c3cdae;border-radius:12px;background:#f2f5e6}
.picker-chip{border:1px solid #dfe4d5;background:#fff;border-radius:999px;padding:6px 12px;font-size:12px;cursor:pointer;color:#4c5340}
.picker-chip:hover{border-color:#9aa88a}
.picker-chip.picked{background:#eef2e3;border-color:#9aa88a;color:#6b7a52}
.picker-current{display:grid;gap:10px;margin-top:16px;padding-top:14px;border-top:1px dashed #e2e6d8}
.pantry-picker{max-height:86vh;overflow:auto}
.pantry-add{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.today-card{margin-top:22px;padding:26px 30px;background:#fff;border:1px solid var(--border);border-radius:12px}
.today-head{display:flex;align-items:flex-end;justify-content:space-between;gap:14px;margin-bottom:14px}
.today-head h2{margin:4px 0 0;font-size:24px}
.today-progress{margin:12px 0 0;font-size:12px;color:#5e7a4e;font-weight:600}
.today-actions{display:flex;align-items:center;gap:16px;margin-top:18px;flex-wrap:wrap}
@media (max-width:650px){.today-card{padding:20px 18px}}
.cook-finish{display:flex;align-items:center;gap:8px;margin:18px 0 0;font-size:13px;color:#5e7a4e;font-weight:600}
.empty-actions{display:flex;gap:12px;justify-content:center;flex-wrap:wrap;margin-top:20px}
.empty-panel .empty-actions .primary{margin-top:0}
.today-footer{margin-top:22px;padding-top:18px;border-top:1px solid var(--border)}
.today-footer .muted{margin:0 0 4px}
.today-footer-actions{display:flex;gap:10px;margin-top:12px;flex-wrap:wrap}
.today-footer-actions .primary{flex:1;min-width:140px;margin-top:0;justify-content:center}
.today-footer-actions .primary:disabled{opacity:.45;cursor:not-allowed}
.heading-actions{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.pantry-have{display:grid;gap:10px;margin-top:18px;padding:16px 18px;border:1px dashed #c3cdae;border-radius:12px;background:#f2f5e6}
.pantry-have strong{font-size:12px;color:#5e6d4c}
.pantry-note{margin:4px 0 0;font-size:12px;color:#7a8468}
.shopping-foot{display:flex;align-items:center;gap:10px;margin-top:16px;flex-wrap:wrap}
.shopping-foot .primary{flex:1;min-width:150px;margin-top:0;justify-content:center}
.shopping-foot .primary:disabled{opacity:.45;cursor:not-allowed}
.shopping-foot .muted{margin:0}
.bar-tab{position:fixed;left:260px;bottom:24px;z-index:40;display:flex;align-items:center;gap:7px;padding:11px 15px;border:none;border-radius:999px;background:var(--green);color:#fff;font-size:14px;font-weight:600;cursor:pointer;box-shadow:0 10px 24px rgba(46,61,38,.28)}
.bar-tab:hover{transform:translateY(-1px)}
.bar-tab span{display:inline-flex;min-width:18px;align-items:center;justify-content:center;font-variant-numeric:tabular-nums}
.selection-preview{position:fixed;left:calc(50% + 118px);bottom:88px;transform:translateX(-50%);z-index:21;background:#fff;border:2px solid #8fa676;border-radius:12px;box-shadow:0 14px 44px rgba(46,61,38,.22);padding:14px 18px;width:min(440px,calc(100vw - 48px));display:grid;gap:10px}
.preview-head{display:flex;align-items:center;justify-content:space-between;gap:12px}
.preview-head strong{font-size:13px;color:#41523c}
.preview-head-actions{display:flex;align-items:center;gap:12px}
.danger-text{color:#8c3f34}
.danger-text:hover{color:#6f3128}
.tab-pop-enter-active,.tab-pop-leave-active{transition:opacity .2s ease,transform .2s ease}
.tab-pop-enter-from,.tab-pop-leave-to{opacity:0;transform:translateY(10px) scale(.85)}
.bar-collapse-enter-active,.bar-collapse-leave-active{transition:opacity .18s ease,transform .18s ease}
.bar-collapse-enter-from,.bar-collapse-leave-to{opacity:0;transform:translateX(-50%) translateY(12px) scale(.94)}
.fade-up-enter-active,.fade-up-leave-active{transition:opacity .16s ease,transform .16s ease}
.fade-up-enter-from,.fade-up-leave-to{opacity:0;transform:translateX(-50%) translateY(8px)}
.recipe-card.picked{outline:2px solid var(--green);outline-offset:-2px}
.selection-bar .danger-button{background:#8c3f34;color:#fff;border:none;border-radius:999px;padding:10px 18px;font-size:13px;font-weight:600;cursor:pointer}
.selection-bar .danger-button:disabled{opacity:.45;cursor:not-allowed}
.pantry-add input{flex:1;min-width:170px;margin:0}
.pantry-add .pantry-amount{flex:none;width:76px;min-width:0}
.pantry-add .pantry-unit{flex:none;width:78px;margin:0;padding:10px 8px;border:1px solid #dfe4d5;border-radius:8px;background:#fff;font-size:13px;color:#4c5340}
.pantry-add button{flex:none;display:inline-flex;align-items:center;gap:6px;margin:0}
.chip-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.pantry-chip{display:inline-flex;align-items:center;gap:6px;padding:6px 10px;border:1px solid #dfe4d5;border-radius:999px;background:#f7f8f2;font-size:12px}
.pantry-chip em{font-style:normal;color:#6b7a52;font-size:11px}
.pantry-chip button{border:0;background:none;padding:0;cursor:pointer;color:#8a9078;font-size:14px;line-height:1}
.pantry-chip button:hover{color:#b4552f}
</style>
