<script setup>
import { computed } from 'vue'
const props = defineProps({ v: [String, Number] })
const parsed = computed(() => {
  const t = String(props.v ?? '')
  const c = t[0]
  if (c === '!') return { tone: 'bg-badbg text-bad', pill: true, text: t.slice(1) }
  if (c === '~') return { tone: 'bg-warnbg text-warn', pill: true, text: t.slice(1) }
  if (c === '+') return { tone: 'bg-okbg text-ok', pill: true, text: t.slice(1) }
  if (c === '*') return { bold: true, text: t.slice(1) }
  if (c === '%') return { bar: Number(t.slice(1)) }
  return { text: t }
})
</script>
<template>
  <div v-if="parsed.bar !== undefined" class="flex items-center gap-2 min-w-[90px]">
    <div class="h-1.5 flex-1 rounded bg-line" role="progressbar" aria-label="Progress" :aria-valuenow="parsed.bar" aria-valuemin="0" aria-valuemax="100"><div class="h-1.5 rounded bg-c1" :style="{ width: parsed.bar + '%' }"></div></div>
    <span class="tnum text-xs font-semibold w-8 text-right">{{ parsed.bar }}%</span>
  </div>
  <span v-else-if="parsed.pill" class="pill" :class="parsed.tone">{{ parsed.text }}</span>
  <span v-else :class="parsed.bold ? 'font-semibold' : ''" class="tnum">{{ parsed.text }}</span>
</template>
