<script setup>
defineProps({ name: String, size: { type: Number, default: 20 } })

const paths = {
  menu: 'M2 18h20M4 15a8 8 0 0 1 16 0H4ZM12 7V4m-1 0h2',
  ingredient: 'M7 2h10q3 0 3 3v15q0 1-1 1H5q-1 0-1-1V5q0-3 3-3ZM4 10h16M8 6v1m0 6v3m-2 5v1m12-1v1',
  budget: 'M6 21a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h13v14H6a2 2 0 0 0 0 4h14m-2-4v4M9 7l2.5 3L14 7m-5 4h5m-2.5 0v3',
  calendar: 'M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2Zm2-3v6m10-6v6M3 11h18M8 15h1m3 0h1m3 0h1M8 18h1m3 0h1',
  dice: 'M5 4.5 15.5 2q3-.7 3.8 2.4L22 15.5q.7 3-2.4 3.8L8.5 22q-3 .7-3.8-2.4L2 8.5Q1.4 5.2 5 4.5ZM8 9h.3M12 12h.3M16 15h.3M15 7h.3M9 17h.3',
  all: 'M3 5a2 2 0 0 1 2-2h5v7H3V5Zm11-2h5a2 2 0 0 1 2 2v5h-7V3ZM3 14h7v7H5a2 2 0 0 1-2-2v-5Zm11 0h7v5a2 2 0 0 1-2 2h-5v-7Z',
  search: 'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0Zm-2 5.5 5 5',
  plus: 'M5 12h14M12 5v14',
  minus: 'M5 12h14',
  close: 'M6 6l12 12M6 18 18 6',
  right: 'M9 5l7 7-7 7',
  left: 'M15 5l-7 7 7 7',
  edit: 'M4 16 16 4q1.5-1.5 3 0l1 1q1.5 1.5 0 3L8 20l-5 1Zm10-10 4 4',
  cart: 'M2.5 3.5h2l2.2 10.3q.3 1.2 1.5 1.2h8.9q1.2 0 1.5-1.2L20 7H5.8M9.5 19.5h.01M17 19.5h.01',
}
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor"
       stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path :d="paths[name]" />
  </svg>
</template>
