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
      '还想加一道菜，可以点「继续选菜」回到食谱库。',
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
    { selector: '[data-tour="command-hero"]', title: '今日掌勺台', body: '查看当前段位和累计餐次，也能从这里导入食谱、继续掌勺或进入厨房闯关。' },
    { selector: '[data-tour="import-btn"]', title: '收录好菜谱', body: '粘贴豆果或小红书链接、按菜名搜索，或让 AI 生成食谱草稿。想记下自己的做法，也可以手写录入。' },
    { selector: '[data-tour="tonight-btn"]', title: '今晚吃什么？', body: '拿不定主意时，从收藏里随机翻出一道菜。' },
    { selector: '[data-tour="daily-strip"]', title: '每日节气精选', body: '点开精选阅读餐桌小记，喜欢的做法可以一键收藏到食谱库。' },
    { selector: '[data-tour="recipe-search"]', title: '快速检索与分类', body: '按菜名或食材搜索，用下方的四季和其他标签筛选。标签可在筛选栏右侧管理。' },
    { selector: '[data-tour="recipe-grid"]', title: '选菜或直接开火', body: '点食谱卡片上的「＋」加入今日菜单，或点「开火」直接开始下厨。' },
  ],
  pantry: [
    { selector: '[data-tour="fridge-tabs"]', title: '切换找菜与库存', body: '用这里的按钮在「按食材搜菜」与「常备食材库」之间切换。' },
    { selector: '[data-tour="fridge-add"]', title: '录入家中食材与调料', body: '进入「常备食材」后点「添加」，记录食材与调料的数量和存放位置。' },
    { selector: '[data-tour="fridge-quick"]', title: '常见食材快选', body: '点选手边现有的食材，马上匹配能做的菜。' },
    { selector: '[data-tour="fridge-ai"]', title: 'AI 灵感推荐', body: '点「AI 灵感推荐」，用手边食材生成最多 4 道创意菜。' },
  ],
  today: [
    { selector: '[data-tour="quest-rank"]', title: '厨房段位与排位', body: '每完成一餐可累积积分与星级，闯关还能解锁秘籍与彩蛋。' },
    { selector: '[data-tour="quest-blindbox"]', title: '今日厨房盲盒', body: '随机抽一道趣味挑战，换个口味下厨。' },
    { selector: '[data-tour="quest-stage"]', title: '三章九关路线', body: '从基础家常菜开始，跟着关卡由浅入深地练习。' },
    { selector: '[data-tour="quest-start"]', title: '一键开火做菜', body: '开火前核对备料，做菜时按步骤计时、随手记心得，最后出锅盖章。' },
  ],
  records: [
    { selector: '[data-tour="keepsake-hero"]', title: '味觉手账封面', body: '一眼看到累计餐次、尝试过的菜品和本月开火天数。' },
    { selector: '[data-tour="record-tabs"]', title: '切换记录视图', body: '在「食光月历」与「拿手菜进化史」之间切换。' },
    { selector: '[data-tour="record-calendar"]', title: '食光月历', body: '选中日期，在当日记录区回看照片与心得，也可以从手账封面生成本月海报。' },
    { selector: '[data-tour="record-add"]', title: '补记一餐', body: '选中日期后点「补记」，随时补录漏记的那一餐。' },
  ],
  menu: [
    { selector: '[data-tour="menu-recipes"]', title: '核对本次菜单', body: '确认这一餐要做的菜，再准备材料。' },
    { selector: '[data-tour="menu-generate"]', title: '生成采购清单', body: '确认菜单后合并重复食材，并按在库数量核对差额。' },
    { selector: '[data-tour="menu-match"]', title: '继续选菜', body: '还想添一道菜，可以回食谱库继续选。材料齐备时，也可点食谱卡片上的「开火」直接下厨。' },
  ],
  shopping: [
    { selector: '[data-tour="shopping-items"]', title: '边买边勾', body: '采买时勾选已备齐的食材，也可以直接调整数量。' },
    { selector: '[data-tour="shopping-export"]', title: '带走这份清单', body: '导出文本清单，买菜时随手核对。' },
    { selector: '[data-tour="shopping-finish"]', title: '完成本次采购', body: '买齐后点「完成并清空清单」，确认后结束本次采购。' },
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
