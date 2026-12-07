<script setup>
import Cell from './Cell.vue'
defineProps({ b: Object })
</script>
<template>
  <section class="card py-1.5">
    <h3 class="m-0 px-5 pt-3.5 pb-1 font-semibold text-sm">{{ b.h }}</h3>
    <p v-if="b.sub" class="m-0 px-5 pb-2.5 text-xs text-muted max-w-3xl leading-relaxed">{{ b.sub }}</p>
    <div class="overflow-x-auto" tabindex="0" role="region" :aria-label="b.h + ' table, scrollable'"><div class="min-w-[640px]" role="table" :aria-label="b.h">
      <div role="row" class="grid gap-3.5 px-5 py-2.5 bg-page text-xs font-medium text-muted" :style="{ gridTemplateColumns: b.grid }"><span v-for="c in b.cols" :key="c" role="columnheader">{{ c }}</span></div>
      <div v-for="(r, i) in b.rows" :key="i" role="row" class="grid gap-3.5 px-5 py-3 border-t border-line items-center" :style="{ gridTemplateColumns: b.grid }"><div v-for="(c, j) in r" :key="j" role="cell" class="min-w-0"><Cell :v="c" /></div></div>
    </div></div>
  </section>
</template>
