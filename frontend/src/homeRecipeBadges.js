export function buildRecipeHistoryBadges(recipes = [], repertoire = []) {
  const recipeCounts = new Map()
  const attemptsByName = new Map()
  for (const recipe of recipes) {
    if (recipe?.name) recipeCounts.set(recipe.name, (recipeCounts.get(recipe.name) || 0) + 1)
  }
  for (const dish of repertoire) {
    if (!dish?.name || !(dish.attempts > 0)) continue
    const matches = attemptsByName.get(dish.name) || []
    matches.push(dish)
    attemptsByName.set(dish.name, matches)
  }

  return new Map(recipes.map(recipe => {
    const matches = attemptsByName.get(recipe.name) || []
    if (recipeCounts.get(recipe.name) !== 1 || matches.length !== 1) return [recipe.id, null]
    const dish = matches[0]
    return [recipe.id, dish.status === 'signature'
      ? { kind: 'signature', label: '拿手菜', attempts: dish.attempts }
      : { kind: 'attempts', label: `已做过 ${dish.attempts} 次`, attempts: dish.attempts }]
  }))
}
