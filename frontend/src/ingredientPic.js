/* 食材配图：按名称关键词匹配 emoji，
   优先显示本地 Fluent Emoji 3D 立体贴纸（微软开源，MIT 协议，
   由 download_emoji.py 下载到 frontend/public/emoji/，离线可用），
   缺文件时降级 Twemoji（CC-BY 4.0），再降级系统 emoji 字符。 */

const KEYWORDS = [
  ['西红柿', '🍅'], ['番茄', '🍅'],
  ['土豆', '🥔'], ['红薯', '🍠'],
  ['豆腐', '🧈'],
  ['五花肉', '🥩'], ['瘦肉', '🥩'], ['牛肉', '🥩'], ['羊肉', '🥩'], ['猪肉', '🥩'], ['肉', '🥩'],
  ['排骨', '🍖'], ['骨', '🍖'],
  ['鸡蛋', '🥚'], ['蛋', '🥚'],
  ['大米', '🍚'], ['米', '🍚'], ['面条', '🍜'], ['面粉', '🍜'], ['面', '🍜'],
  ['小葱', '🌿'], ['葱', '🌿'], ['香菜', '🌿'],
  ['姜', '🫚'], ['蒜', '🧄'],
  ['青椒', '🫑'], ['辣椒', '🌶️'], ['椒', '🫑'],
  ['白菜', '🥬'], ['青菜', '🥬'], ['生菜', '🥬'], ['菠菜', '🥬'], ['油菜', '🥬'], ['芹菜', '🥬'], ['菜', '🥬'],
  ['香菇', '🍄'], ['蘑菇', '🍄'], ['菇', '🍄'],
  ['鱼', '🐟'], ['虾', '🦐'], ['蟹', '🦀'],
  ['苹果', '🍎'], ['香蕉', '🍌'], ['橙', '🍊'], ['橘', '🍊'], ['葡萄', '🍇'], ['西瓜', '🍉'], ['草莓', '🍓'],
  ['牛奶', '🥛'], ['酸奶', '🥛'], ['奶', '🥛'],
  ['芝士', '🧀'], ['奶酪', '🧀'], ['干酪', '🧀'],
  ['面包', '🍞'], ['馒头', '🍞'],
  ['玉米', '🌽'], ['黄瓜', '🥒'], ['茄子', '🍆'], ['胡萝卜', '🥕'], ['萝卜', '🥕'],
  ['盐', '🧂'], ['南瓜', '🎃'],
]

const DEFAULT = '🧺' // 没匹配到就用小篮子

/* 本地贴纸文件（frontend/public/emoji/，由 download_emoji.py 下载） */
const FLUENT = {
  '🍅': 'tomato_3d.png',
  '🥔': 'potato_3d.png',
  '🥚': 'egg_3d.png',
  '🥩': 'cut_of_meat_3d.png',
  '🍖': 'poultry_leg_3d.png',
  '🥬': 'leafy_green_3d.png',
  '🫚': 'ginger_root_3d.png',
  '🫑': 'bell_pepper_3d.png',
  '🧄': 'garlic_3d.png',
  '🍚': 'cooked_rice_3d.png',
  '🧈': 'butter_3d.png',
  '🥕': 'carrot_3d.png',
  '🐟': 'fish_3d.png',
  '🦐': 'shrimp_3d.png',
  '🦀': 'crab_3d.png',
  '🍄': 'mushroom_3d.png',
  '🌿': 'herb_3d.png',
  '🧺': 'basket_3d.png',
  '🥒': 'cucumber_3d.png',
  '🍆': 'eggplant_3d.png',
  '🍞': 'bread_3d.png',
  '🧂': 'salt_3d.png',
  '🍌': 'banana_3d.png',
  '🍇': 'grapes_3d.png',
  '🍓': 'strawberry_3d.png',
  '🍉': 'watermelon_3d.png',
  '🍊': 'tangerine_3d.png',
  '🍎': 'red_apple_3d.png',
  '🥛': 'glass_of_milk_3d.png',
  '🌽': 'ear_of_corn_3d.png',
  '🌶️': 'chili_pepper_3d.png',
  '🎃': 'jack_o_lantern_3d.png',
  '🍜': 'steaming_bowl_3d.png',
  '🍠': 'roasted_sweet_potato_3d.png',
  '🧀': 'cheese_wedge_3d.png',
}

function twemojiUrl(emoji) {
  let codes = [...emoji].map((c) => c.codePointAt(0).toString(16))
  if (codes.length > 1) codes = codes.filter((c) => c !== 'fe0f') // Twemoji 文件名不含变体选择符
  return `https://cdn.jsdelivr.net/gh/jdecked/twemoji@15.1.0/assets/svg/${codes.join('-')}.svg`
}

export function emojiFor(name) {
  const n = String(name || '')
  for (const [kw, emoji] of KEYWORDS) {
    if (n.includes(kw)) return emoji
  }
  return DEFAULT
}

export function picFor(name) {
  const emoji = emojiFor(name)
  const local = FLUENT[emoji]
  return {
    emoji,
    fluent: local ? `/emoji/${local}` : null,
    twemoji: twemojiUrl(emoji),
  }
}
