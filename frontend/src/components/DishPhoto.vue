<script setup>
import { computed, ref, watch } from 'vue'
import { uploadUrl } from '../api'
import IngredientPic from './IngredientPic.vue'

const props = defineProps({ dish: { type: Object, required: true } })
const photos = new Map([
  ['番茄炒蛋', 'tomato-egg'], ['西红柿炒鸡蛋', 'tomato-egg'], ['番茄炒鸡蛋', 'tomato-egg'],
  ['红烧肉', 'braised-pork'], ['青椒土豆丝', 'potato'], ['糖醋排骨', 'ribs'],
  ['麻婆豆腐', 'tofu'], ['白米饭', 'rice'], ['米饭', 'rice'],
])
const failed = ref(false)
const src = computed(() => {
  if (props.dish.image) return uploadUrl(props.dish.image)
  const photo = photos.get(props.dish.name)
  return photo ? '/kitchen/' + photo + '.webp' : null
})
watch(src, () => { failed.value = false })
</script>

<template>
  <div class="dish-photo">
    <img v-if="src && !failed" :src="src" alt="" loading="lazy" @error="failed = true" />
    <IngredientPic v-else :name="dish.name" :size="86" />
  </div>
</template>
