import test from 'node:test'
import assert from 'node:assert/strict'
import { buildRecipeHistoryBadges } from '../frontend/src/homeRecipeBadges.js'

test('shows repeat attempts and signature status only for uniquely matched names', () => {
  const recipes = [{ id: 1, name: '番茄炒蛋' }, { id: 2, name: '清炒西兰花' }]
  const repertoire = [
    { dish_key: 'opaque-a', name: '番茄炒蛋', attempts: 2, successes: 1, status: 'practice' },
    { dish_key: 'opaque-b', name: '清炒西兰花', attempts: 3, successes: 3, status: 'signature' }
  ]
  const badges = buildRecipeHistoryBadges(recipes, repertoire)
  assert.deepEqual(badges.get(1), { kind: 'attempts', label: '已做过 2 次', attempts: 2 })
  assert.deepEqual(badges.get(2), { kind: 'signature', label: '拿手菜', attempts: 3 })
})

test('hides history labels when either recipe or repertoire names are ambiguous', () => {
  const recipes = [{ id: 1, name: '红烧豆腐' }, { id: 2, name: '红烧豆腐' }, { id: 3, name: '鱼香茄子' }]
  const repertoire = [
    { dish_key: 'opaque-a', name: '红烧豆腐', attempts: 3, status: 'signature' },
    { dish_key: 'opaque-b', name: '鱼香茄子', attempts: 1, status: 'tried' },
    { dish_key: 'opaque-c', name: '鱼香茄子', attempts: 2, status: 'practice' }
  ]
  const badges = buildRecipeHistoryBadges(recipes, repertoire)
  assert.equal(badges.get(1), null)
  assert.equal(badges.get(2), null)
  assert.equal(badges.get(3), null)
})

test('does not show a badge for an unattempted repertoire entry', () => {
  const badges = buildRecipeHistoryBadges(
    [{ id: 4, name: '冬瓜汤' }],
    [{ dish_key: 'opaque', name: '冬瓜汤', attempts: 0, status: 'tried' }]
  )
  assert.equal(badges.get(4), null)
})
