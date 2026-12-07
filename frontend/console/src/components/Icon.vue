<script setup>
defineProps({ path: String, size: { type: Number, default: 16 }, stroke: { type: Number, default: 1.8 } })
</script>
<template>
  <svg :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" :stroke-width="stroke" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path :d="path" /></svg>
</template>
