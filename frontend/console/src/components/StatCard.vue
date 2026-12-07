<script setup>
import { computed } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({ tile: Array, icon: String, i: { type: Number, default: 0 } })
const tone = computed(() => ({ '!': ['text-bad', 'bg-badbg'], '~': ['text-warn', 'bg-warnbg'], '+': ['text-ok', 'bg-okbg'], '.': ['text-muted', 'bg-hover'] }[props.tile[2][0]] || ['text-muted', 'bg-hover']))
const note = computed(() => props.tile[2].slice(1))
const spark = computed(() => { let v = 12; const up = props.tile[2][0] !== '!'; const a = []; for (let k = 0; k < 7; k++) { v += (((props.i + 3) * (k + 3)) % 5) - 2 + (up ? 0.8 : -0.4); a.push(Math.max(3, Math.min(21, v))) } return a.map((y, k) => (k ? 'L' : 'M') + (k * 10 + 2) + ' ' + (24 - y).toFixed(1)).join(' ') })
</script>
<template>
  <div class="card p-4">
    <div class="flex items-center justify-between gap-2"><span class="text-muted">{{ tile[0] }}</span><span class="w-7 h-7 rounded-lg flex items-center justify-center" :class="[tone[0], tone[1]]"><Icon :path="icon" :size="15" :stroke="2" /></span></div>
    <div class="flex items-end justify-between mt-2.5"><div class="text-[28px] font-bold tracking-tight leading-tight tnum">{{ tile[1] }}</div>
      <svg width="64" height="24" viewBox="0 0 64 24" aria-hidden="true" :class="tone[0]"><path :d="spark" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" /></svg></div>
    <div class="mt-2 text-xs font-medium" :class="tone[0]">{{ note || ' ' }}</div>
  </div>
</template>
