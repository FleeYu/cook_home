<script setup>
import { computed, ref, watch } from 'vue'
import { picFor } from '../ingredientPic'

const props = defineProps({
  name: { type: String, default: '' },
  size: { type: Number, default: 38 },
})

const step = ref(0) // 0=Fluent 3D, 1=Twemoji, 2=系统 emoji
watch(() => props.name, () => (step.value = 0))

const info = computed(() => picFor(props.name))
const src = computed(() => (step.value === 0 ? info.value.fluent : step.value === 1 ? info.value.twemoji : null))
function onErr() {
  step.value++
}
</script>

<template>
  <img
    v-if="src"
    :src="src"
    :width="size"
    :height="size"
    class="ing-pic"
    alt=""
    loading="lazy"
    @error="onErr"
  />
  <span
    v-else
    class="ing-pic ing-pic-emoji"
    :style="{ width: size + 'px', height: size + 'px', fontSize: Math.round(size * 0.68) + 'px' }"
  >{{ info.emoji }}</span>
</template>
