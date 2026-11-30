import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  INTEREST_GROUPS, filterStartersByInterest, PAGE_GUIDES, loadOnboarding, saveOnboarding,
  markWelcomeDone, shouldShowPageGuide, markPageSeen, muteAllGuides, resetOnboarding, SPOTLIGHT_STEPS,
} from '../frontend/src/onboarding.js'

function memoryStorage() {
  const data = new Map()
  return {
    getItem: key => data.get(key) ?? null,
    setItem: (key, value) => data.set(key, value),
  }
}

const defaults = { welcomeDone: false, seenPages: [], guidesMuted: false }

test('spotlight steps cover every guide page and target distinct tour anchors', () => {
  const expected = {
    recipes: ['command-hero', 'import-btn', 'tonight-btn', 'daily-strip', 'recipe-search', 'recipe-grid'],
    pantry: ['fridge-tabs', 'fridge-add', 'fridge-quick', 'fridge-ai'],
    today: ['quest-rank', 'quest-blindbox', 'quest-stage', 'quest-start'],
    records: ['keepsake-hero', 'record-tabs', 'record-calendar', 'record-add'],
    menu: ['menu-recipes', 'menu-generate', 'menu-match'],
    shopping: ['shopping-items', 'shopping-export', 'shopping-finish'],
  }
  assert.deepEqual(Object.keys(SPOTLIGHT_STEPS), Object.keys(PAGE_GUIDES))
  assert.deepEqual(Object.keys(SPOTLIGHT_STEPS), Object.keys(expected))
  const selectors = new Set()
  for (const [page, steps] of Object.entries(SPOTLIGHT_STEPS)) {
    assert.deepEqual(steps.map(step => step.selector), expected[page].map(anchor => `[data-tour="${anchor}"]`), page)
    for (const { selector, title, body } of steps) {
      assert.ok(title.trim() && body.trim())
      assert.equal(selectors.has(selector), false)
      selectors.add(selector)
    }
  }
  assert.equal(selectors.size, 24)
})

test('spotlight anchors are declared in their page templates', () => {
  const pageTemplates = {
    recipes: ['App.vue', 'components/KitchenCommandHero.vue'],
    pantry: ['components/FridgeManager.vue'],
    today: ['components/CookingWorkspace.vue'],
    records: ['components/KeepsakeHero.vue', 'components/KitchenFootprints.vue'],
    menu: ['components/MenuReview.vue'],
    shopping: ['App.vue'],
  }
  for (const [page, paths] of Object.entries(pageTemplates)) {
    const templates = paths.map(path => readFileSync(new URL(`../frontend/src/${path}`, import.meta.url), 'utf8'))
    const anchors = templates.flatMap(template =>
      [...template.matchAll(/\bdata-tour="(?:[^"']*\? ')?([a-z-]+)(?:'[^"\n]*)?"/g)].map(([, anchor]) => anchor),
    )
    for (const { selector } of SPOTLIGHT_STEPS[page]) {
      assert.ok(anchors.some(anchor => selector === `[data-tour="${anchor}"]`), `${page} is missing ${selector}`)
    }
  }
})

test('accounts have independent onboarding state', () => {
  const storage = memoryStorage()
  const state = markWelcomeDone(loadOnboarding(1, storage))
  saveOnboarding(1, state, storage)
  assert.deepEqual(JSON.parse(storage.getItem('shishi-onboarding:1')), state)
  assert.deepEqual(loadOnboarding(1, storage), { ...defaults, welcomeDone: true })
  assert.deepEqual(loadOnboarding(2, storage), defaults)
})

test('interest filtering matches the name of a starter tag', () => {
  const items = [{ tags: [{ name: '快手菜' }, { name: '夏天' }] }, { tags: [{ name: '早餐' }] }, {}]
  assert.deepEqual(INTEREST_GROUPS, ['全部推荐', '快手菜', '家常菜', '早餐', '轻食'])
  assert.deepEqual(filterStartersByInterest(items, '全部推荐'), items)
  assert.deepEqual(filterStartersByInterest(items, '早餐'), [items[1]])
  assert.deepEqual(filterStartersByInterest(items, '轻食'), [])
})

test('all six known pages have a guide on first entry', () => {
  const pages = ['recipes', 'pantry', 'today', 'records', 'menu', 'shopping']
  assert.deepEqual(Object.keys(PAGE_GUIDES), pages)
  for (const page of pages) {
    assert.equal(shouldShowPageGuide(defaults, page), true)
    assert.ok(PAGE_GUIDES[page].title && PAGE_GUIDES[page].subtitle)
    assert.ok([2, 3].includes(PAGE_GUIDES[page].tips.length))
  }
  assert.equal(shouldShowPageGuide(defaults, 'constructor'), false)
})

test('marking a page seen only dismisses that page and is idempotent', () => {
  const state = markPageSeen(markPageSeen(defaults, 'recipes'), 'recipes')
  assert.deepEqual(state.seenPages, ['recipes'])
  assert.equal(shouldShowPageGuide(state, 'recipes'), false)
  assert.equal(shouldShowPageGuide(state, 'pantry'), true)
  assert.deepEqual(defaults.seenPages, [])
})

test('muting dismisses all guides and resetting restores only the selected account', () => {
  const storage = memoryStorage()
  const state = muteAllGuides(markPageSeen(markWelcomeDone(defaults), 'recipes'))
  saveOnboarding(1, state, storage)
  saveOnboarding(2, state, storage)
  for (const page of Object.keys(PAGE_GUIDES)) assert.equal(shouldShowPageGuide(state, page), false)
  assert.deepEqual(resetOnboarding(1, storage), defaults)
  assert.deepEqual(loadOnboarding(1, storage), defaults)
  assert.deepEqual(loadOnboarding(2, storage), state)
})

test('malformed or unavailable storage falls back to safe defaults', () => {
  const storage = memoryStorage()
  for (const raw of ['{', 'null', '[]']) {
    storage.setItem('shishi-onboarding:1', raw)
    assert.deepEqual(loadOnboarding(1, storage), defaults)
  }
  storage.setItem('shishi-onboarding:1', '{"seenPages":["recipes","recipes",42],"welcomeDone":true,"guidesMuted":"true"}')
  assert.deepEqual(loadOnboarding(1, storage), { ...defaults, welcomeDone: true, seenPages: ['recipes'] })
  const blocked = {
    getItem() { throw new Error('blocked') },
    setItem() { throw new Error('blocked') },
  }
  assert.deepEqual(loadOnboarding(1, blocked), defaults)
  assert.doesNotThrow(() => saveOnboarding(1, defaults, blocked))
  assert.deepEqual(resetOnboarding(1, blocked), defaults)
})
