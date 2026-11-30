import test from 'node:test'
import assert from 'node:assert/strict'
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
  assert.deepEqual(Object.keys(SPOTLIGHT_STEPS), Object.keys(PAGE_GUIDES))
  const selectors = new Set()
  for (const steps of Object.values(SPOTLIGHT_STEPS)) {
    assert.ok(steps.length >= 2 && steps.length <= 3)
    for (const { selector, title, body } of steps) {
      assert.match(selector, /^\[data-tour="[a-z-]+"\]$/)
      assert.ok(title.trim() && body.trim())
      assert.equal(selectors.has(selector), false)
      selectors.add(selector)
    }
  }
  assert.deepEqual(SPOTLIGHT_STEPS.recipes.map(step => step.selector), [
    '[data-tour="command-hero"]', '[data-tour="import-btn"]', '[data-tour="tonight-btn"]',
  ])
  for (const anchor of ['fridge-tabs', 'fridge-add', 'quest-stage', 'keepsake-hero']) {
    assert.ok(selectors.has(`[data-tour="${anchor}"]`))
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
