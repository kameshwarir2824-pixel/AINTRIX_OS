<script setup>
import { computed } from 'vue'
const props = defineProps({ title: String, sub: String, labels: Array, A: Array, B: Array, na: String, nb: String, height: { type: Number, default: 170 } })
const mx = computed(() => Math.max(...props.A, ...(props.B || [0])) * 1.12)
const ticks = computed(() => [0.25, 0.5, 0.75, 1].map((f) => ({ f, t: (mx.value * f).toFixed(mx.value > 20 ? 0 : 1) })))
const table = computed(() => props.labels.map((l, i) => `${l}: ${props.A[i]}${props.B ? ', ' + props.B[i] : ''}`).join('; '))
</script>
<template>
  <figure class="card p-5 m-0" :aria-label="title + '. ' + table">
    <div class="flex flex-wrap justify-between gap-2">
      <div><div class="font-semibold text-sm">{{ title }}</div><div class="text-xs text-muted mt-0.5">{{ sub }}</div></div>
      <div class="flex gap-3.5 text-xs text-muted"><span><i class="inline-block w-2.5 h-2.5 rounded-sm bg-c1 mr-1.5"></i>{{ na }}</span><span v-if="B"><i class="inline-block w-2.5 h-2.5 rounded-sm bg-c2 mr-1.5"></i>{{ nb }}</span></div>
    </div>
    <div class="relative mt-4 pl-9" :style="{ height: height + 22 + 'px' }">
      <div v-for="g in ticks" :key="g.f" class="absolute left-0 right-0 border-t border-dashed border-line text-[10px] text-muted leading-none" :style="{ bottom: (22 + g.f * height) + 'px' }"><span class="relative -top-1.5 bg-surface pr-1">{{ g.t }}</span></div>
      <div class="relative flex items-end justify-around gap-3 pl-0" :style="{ height: height + 'px' }">
        <div v-for="(l, i) in labels" :key="l" class="flex-1 flex items-end justify-center gap-1.5 h-full">
          <div class="w-[34%] max-w-[40px] rounded-t bg-c1" :style="{ height: (A[i] / mx * 100) + '%' }"></div>
          <div v-if="B" class="w-[34%] max-w-[40px] rounded-t bg-c2" :style="{ height: (B[i] / mx * 100) + '%' }"></div>
        </div>
      </div>
      <div class="flex justify-around gap-3 pt-1.5 text-xs text-muted"><span v-for="l in labels" :key="l" class="flex-1 text-center">{{ l }}</span></div>
    </div>
  </figure>
</template>
