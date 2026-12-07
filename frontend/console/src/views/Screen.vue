<script setup>
import { computed } from 'vue'
import { IC, CHARTS } from '../data.js'
import StatCard from '../components/StatCard.vue'
import BarChart from '../components/BarChart.vue'
import DataBlock from '../components/DataBlock.vue'
import { FLOW } from '../data.js'
const props = defineProps({ id: String, def: Object })
const chart = computed(() => (props.def.chart ? CHARTS[props.def.chart] : null))
</script>
<template>
  <div class="flex flex-col gap-4">
    <section class="grid gap-3.5" style="grid-template-columns:repeat(auto-fit,minmax(200px,1fr))" aria-label="Key figures">
      <StatCard v-for="(t, i) in def.tiles" :key="t[0]" :tile="t" :icon="IC[id]" :i="i" />
    </section>
    <BarChart v-if="chart" v-bind="chart" />
    <section v-if="def.flow" class="card p-5" aria-label="Funding workflow">
      <h3 class="m-0 font-semibold text-sm">How a funding request moves</h3>
      <p class="text-xs text-muted mt-0.5 mb-3">The thirteen steps from the SRS. Money moves only at step 9, through the bank.</p>
      <ol class="m-0 p-0 list-none grid gap-2" style="grid-template-columns:repeat(auto-fill,minmax(170px,1fr))">
        <li v-for="(s, i) in FLOW" :key="s" class="flex gap-2 items-start rounded-lg border border-line px-3 py-2"><span class="tnum font-semibold text-muted w-5">{{ i + 1 }}</span><span>{{ s }}</span></li>
      </ol>
    </section>
    <DataBlock v-for="b in def.blocks" :key="b.h" :b="b" />
    <p v-if="def.note" class="m-0 max-w-3xl text-xs text-muted leading-relaxed">{{ def.note }}</p>
  </div>
</template>
