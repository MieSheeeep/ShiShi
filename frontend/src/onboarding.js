export const INTEREST_GROUPS = ['全部推荐', '快手菜', '家常菜', '早餐', '轻食']

export const PAGE_GUIDES = {
  recipes: {
    title: '这里是你的食谱库',
    subtitle: '把散落各处的好做法收进自己的小厨房。',
    tips: [
      '点右上角「导入食谱」可粘贴豆果/小红书链接、按菜名搜索或让 AI 生成草稿，也能随时手写录入。',
      '勾选想做的几道菜，底部会浮出菜单栏，一键确认菜单或生成采购清单。',
      '还没有菜谱时，点「挑几道新手推荐菜」就能按口味自选起步。',
    ],
  },
  pantry: {
    title: '冰箱库存与按食材搜菜',
    subtitle: '看看家里有什么，决定下一顿做什么。',
    tips: [
      '先在冰箱里录入现有食材与常用调料，系统会自动按食材匹配能做的菜。',
      '也可以直接搜菜名，或让 AI 结合冰箱库存推荐 4 道灵感菜式。',
    ],
  },
  today: {
    title: '厨房闯关与沉浸做菜',
    subtitle: '从第一次开火开始，一步步练出自己的拿手菜。',
    tips: [
      '既可以按「三章九关」挑战内置新手菜，也可以直接开做你在食谱库选好的菜。',
      '开火后可按步骤勾选、开启倒计时并随手记下火候与调味心得。',
    ],
  },
  records: {
    title: '下厨记录与食光月报',
    subtitle: '每一顿认真做完的饭，都会在这里留下足迹。',
    tips: [
      '通过月历回看每日下厨照片与心得，漏记的日子也能点「补记这一天」。',
      '同一道菜做过多次后可查看首末对比，还能一键生成本月食光海报。',
    ],
  },
  menu: {
    title: '确认本次菜单',
    subtitle: '开火或买菜前，先核对好这一顿要做的菜。',
    tips: [
      '确认无误后可一键合并所有用料生成采购清单，重复食材会自动汇总。',
      '材料齐备的话，也可以直接点「开始做菜」进入沉浸步骤。',
    ],
  },
  shopping: {
    title: '智能采购清单',
    subtitle: '把多道菜的用料合在一张清单里，买菜不漏项。',
    tips: [
      '勾选「家里已有」会自动移到已备区，点数量可直接微调采购分量。',
      '支持一键导出文本清单，买齐后点「完成本次采购」清空。',
    ],
  },
}

export const SPOTLIGHT_STEPS = {
  recipes: [
    { selector: '[data-tour="command-hero"]', title: '今日掌勺台', body: '在这里查看今天的下厨灵感和快捷入口。' },
    { selector: '[data-tour="import-btn"]', title: '把好做法收进食谱库', body: '粘贴豆果或小红书链接，也可以让 AI 生成食谱草稿。' },
    { selector: '[data-tour="tonight-btn"]', title: '今晚吃什么？', body: '拿不定主意时，从收藏里随机翻出一道菜。' },
  ],
  pantry: [
    { selector: '[data-tour="fridge-tabs"]', title: '库存与找菜', body: '在按食材搜菜和冰箱库存之间切换，看看家里的存货能做什么。' },
    { selector: '[data-tour="fridge-add"]', title: '录入家里的食材', body: '把现有食材和调料加进库存，方便核对缺料。' },
  ],
  today: [
    { selector: '[data-tour="quest-stage"]', title: '三章九关，练出拿手菜', body: '按关卡练习，也可以跳过挑战直接开火。' },
    { selector: '[data-tour="quest-start"]', title: '开始做饭', body: '开火后可以逐步勾选做法，按需要使用计时器。' },
  ],
  records: [
    { selector: '[data-tour="keepsake-hero"]', title: '翻开味觉手账', body: '回顾下厨照片和心得，也可以一键生成食光海报。' },
    { selector: '[data-tour="record-add"]', title: '补记一餐', body: '选中日期，点「补记这一天」记录漏掉的那一餐。' },
  ],
  menu: [
    { selector: '[data-tour="menu-recipes"]', title: '核对本次菜单', body: '确认这一餐要做的菜，再准备材料。' },
    { selector: '[data-tour="menu-generate"]', title: '生成采购清单', body: '确认菜单后合并重复食材，并按在库数量核对差额。' },
  ],
  shopping: [
    { selector: '[data-tour="shopping-items"]', title: '边买边勾', body: '采买时勾选已备齐的食材，也可以直接调整数量。' },
    { selector: '[data-tour="shopping-export"]', title: '带走这份清单', body: '导出文本清单，买菜时随手核对。' },
  ],
}

const DEFAULTS = Object.freeze({ welcomeDone: false, seenPages: [], guidesMuted: false })

function keyFor(accountId) {
  return `shishi-onboarding:${accountId}`
}

function defaultStorage() {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage
  } catch {
    return null
  }
}

function cloneDefaults() {
  return { welcomeDone: false, seenPages: [], guidesMuted: false }
}

function sanitize(raw) {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return cloneDefaults()
  const seen = Array.isArray(raw.seenPages)
    ? [...new Set(raw.seenPages.filter(p => typeof p === 'string' && Object.prototype.hasOwnProperty.call(PAGE_GUIDES, p)))]
    : []
  return {
    welcomeDone: raw.welcomeDone === true,
    seenPages: seen,
    guidesMuted: raw.guidesMuted === true,
  }
}

export function loadOnboarding(accountId, storage = defaultStorage()) {
  if (accountId == null || !storage) return cloneDefaults()
  try {
    const raw = storage.getItem(keyFor(accountId))
    if (!raw) return cloneDefaults()
    return sanitize(JSON.parse(raw))
  } catch {
    return cloneDefaults()
  }
}

export function saveOnboarding(accountId, state, storage = defaultStorage()) {
  const clean = sanitize(state)
  if (accountId == null || !storage) return clean
  try {
    storage.setItem(keyFor(accountId), JSON.stringify(clean))
  } catch {
    // Ignore quota/privacy-mode errors gracefully.
  }
  return clean
}

export function markWelcomeDone(state) {
  const clean = sanitize(state)
  return { ...clean, welcomeDone: true }
}

export function shouldShowPageGuide(state, page) {
  if (!state || state.guidesMuted) return false
  if (!Object.prototype.hasOwnProperty.call(PAGE_GUIDES, page)) return false
  return !Array.isArray(state.seenPages) || !state.seenPages.includes(page)
}

export function markPageSeen(state, page) {
  const clean = sanitize(state)
  if (!Object.prototype.hasOwnProperty.call(PAGE_GUIDES, page)) return clean
  if (clean.seenPages.includes(page)) return clean
  return { ...clean, seenPages: [...clean.seenPages, page] }
}

export function muteAllGuides(state) {
  const clean = sanitize(state)
  return { ...clean, guidesMuted: true }
}

export function resetOnboarding(accountId, storage = defaultStorage()) {
  const clean = cloneDefaults()
  saveOnboarding(accountId, clean, storage)
  return clean
}

export function filterStartersByInterest(items, interest) {
  if (!Array.isArray(items)) return []
  if (!interest || interest === '全部推荐') return items
  return items.filter(item =>
    Array.isArray(item?.tags) && item.tags.some(tag => (typeof tag === 'string' ? tag : tag?.name) === interest),
  )
}
