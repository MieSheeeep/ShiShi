import test from 'node:test'
import assert from 'node:assert/strict'
import { posterSource } from '../frontend/src/monthlyPoster.js'

const dish = (name, outcome = 'success', photos = []) => ({ outcome, snapshot: name ? { name } : null, photos })

test('monthly poster collects unique photos and dish names in appearance order', () => {
  const records = [
    { dishes: [dish('番茄炒蛋', 'success', ['/api/media/a.jpg']), dish('香煎土豆', 'practice', ['/api/media/a.jpg', '/api/media/b.jpg']), dish('没做', 'skipped', ['/api/media/c.jpg'])] },
    { dishes: [dish('番茄炒蛋', 'success', ['/api/media/b.jpg']), dish('红烧肉', 'success')] }
  ]
  const source = posterSource(records)
  assert.deepEqual(source.photos, ['/api/media/a.jpg', '/api/media/b.jpg'])
  assert.deepEqual(source.names, ['番茄炒蛋', '香煎土豆', '红烧肉'])
})

test('monthly poster tolerates empty and malformed records', () => {
  assert.deepEqual(posterSource([]), { photos: [], names: [] })
  assert.deepEqual(posterSource([{ dishes: [dish('', 'success', [])] }]), { photos: [], names: [] })
})
