<script setup>
import { computed } from 'vue'
import { IC, REV, VENTURES, ATTENTION, PARTS, SECTIONS, EXPO } from '../data.js'
import StatCard from '../components/StatCard.vue'
import BarChart from '../components/BarChart.vue'
import Cell from '../components/Cell.vue'
const props = defineProps({ role: String })
const SEC_IC = { A: IC.fin, B: IC.tasks, C: IC.kpi, D: IC.blockers, E: IC.approvals }
const rows = computed(() => VENTURES.filter((v) => props.role !== 'vceo' || v[0] === 'Ryze Works').map((v) => {
  const shown = v[2] ? Math.min(v[1], 49) : v[1]
  const tone = shown >= 75 ? 'ok' : shown >= 50 ? 'warn' : 'bad'
  const spark = v[4].map((x, i) => (i ? 'L' : 'M') + (i * 16 + 5) + ' ' + (24 - (x - 30) / 60 * 22).toFixed(1)).join(' ')
  return { name: v[0], note: v[3], shown, tone, spark, width: shown + '%' }
}))
const toneText = { ok: 'text-ok', warn: 'text-warn', bad: 'text-bad' }
const toneBg = { ok: 'bg-okbg', warn: 'bg-warnbg', bad: 'bg-badbg' }
const barBg = { ok: 'bg-ok', warn: 'bg-warn', bad: 'bg-bad' }
const dash = 377, off = 377 * (1 - 0.71)
const criticals = computed(() => ATTENTION.filter((a) => a[2] === 'bad'))
</script>
<template>
  <div class="flex flex-col gap-4">
    <section class="rounded-xl p-5 text-white flex flex-wrap gap-4 justify-between items-center" style="background:linear-gradient(110deg,#111 0%,#3a2a1b 100%)">
      <div><div class="text-xs" style="color:#d1c9bf">Monday 7 December 2026</div><div class="text-xl font-semibold mt-1">Good morning. Three things need you today.</div></div>
      <div class="flex flex-wrap gap-2 text-xs"><span class="rounded-full px-3 py-1.5" style="background:rgba(255,255,255,.16)">2 critical issues</span><span class="rounded-full px-3 py-1.5" style="background:rgba(255,255,255,.16)">1 loan awaiting two signatures</span><span class="rounded-full px-3 py-1.5" style="background:rgba(255,255,255,.16)">1 filing overdue</span></div>
    </section>

    <section class="card p-5 border-bad" aria-label="Critical issues" style="border-width:1.5px">
      <div class="flex items-center gap-2 font-semibold text-sm text-bad">Critical issues, shown on their own</div>
      <p class="m-0 mt-0.5 text-xs text-muted">A good average score never hides a serious unresolved issue.</p>
      <ul class="m-0 mt-2 p-0 list-none">
        <li v-for="a in criticals" :key="a[0]" class="flex items-center gap-3 py-2 border-t border-line first:border-t-0"><span class="pill bg-badbg text-bad">{{ a[1] }}</span><span>{{ a[0] }}</span></li>
      </ul>
    </section>

    <section v-for="s in SECTIONS" :key="s[0]" :aria-label="s[1]">
      <h2 class="m-0 mb-2 text-sm font-semibold"><span class="text-muted mr-2">{{ s[0] }}</span>{{ s[1] }}</h2>
      <div class="grid gap-3.5" style="grid-template-columns:repeat(auto-fit,minmax(200px,1fr))"><StatCard v-for="(t, i) in s[2]" :key="t[0]" :tile="t" :icon="SEC_IC[s[0]]" :i="i + s[0].charCodeAt(0)" /></div>
    </section>

    <section class="flex flex-wrap gap-3.5 items-stretch">
      <div class="flex-[2_1_460px] min-w-0"><BarChart title="Group revenue and cost" sub="Rs crore, July to December. December is ESTIMATE." :labels="REV.labels" :A="REV.A" :B="REV.B" na="Revenue" nb="Cost" /></div>
      <div class="card flex-[1_1_260px] min-w-0 p-5">
        <div class="font-semibold text-sm">Group health</div>
        <div class="flex justify-center my-3"><svg width="150" height="150" viewBox="0 0 150 150" role="img" aria-label="Group health 71 out of 100"><circle cx="75" cy="75" r="60" fill="none" stroke="var(--line)" stroke-width="14" /><circle cx="75" cy="75" r="60" fill="none" stroke="var(--c1)" stroke-width="14" stroke-linecap="round" :stroke-dasharray="dash" :stroke-dashoffset="off" transform="rotate(-90 75 75)" /><text x="75" y="83" text-anchor="middle" font-size="32" font-weight="700" fill="var(--text)">71</text></svg></div>
        <div v-for="p in PARTS" :key="p[0]" class="grid items-center gap-2 py-1 text-xs" style="grid-template-columns:1fr 70px 26px"><span class="text-muted">{{ p[0] }} <span class="tnum">({{ p[3] }}%)</span></span><div class="h-1.5 rounded bg-line"><div class="h-1.5 rounded" :class="barBg[p[2]]" :style="{ width: p[1] + '%' }"></div></div><span class="text-right font-semibold tnum">{{ p[1] }}</span></div>
      </div>
    </section>

    <section class="flex flex-wrap gap-3.5 items-start">
      <div class="card flex-[2_1_460px] min-w-0 py-1.5">
        <h3 class="m-0 px-5 pt-3.5 pb-2 font-semibold text-sm">Company health <span class="font-normal text-xs text-muted ml-2">An open critical issue holds a company below green.</span></h3>
        <div class="overflow-x-auto" tabindex="0" role="region" aria-label="Company health table, scrollable"><div class="min-w-[520px]">
          <div v-for="v in rows" :key="v.name" class="grid items-center gap-4 px-5 py-3 border-t border-line" style="grid-template-columns:160px 1fr 90px 64px">
            <div><div class="font-semibold">{{ v.name }}</div><div class="text-xs text-muted">{{ v.note }}</div></div>
            <div class="h-1.5 rounded bg-line"><div class="h-1.5 rounded" :class="barBg[v.tone]" :style="{ width: v.width }"></div></div>
            <svg width="90" height="26" viewBox="0 0 90 26" role="img" aria-label="Six month trend" :class="toneText[v.tone]"><path :d="v.spark" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" /></svg>
            <div class="text-right"><span class="pill tnum" :class="[toneText[v.tone], toneBg[v.tone]]">{{ v.shown }}</span></div>
          </div>
        </div></div>
      </div>
      <div class="card flex-[1_1_280px] min-w-0 py-1.5">
        <h3 class="m-0 px-5 pt-3.5 pb-2 font-semibold text-sm">Needs you</h3>
        <div v-for="a in ATTENTION" :key="a[0]" class="flex gap-3 items-start px-5 py-3 border-t border-line"><span class="pill" :class="a[2] === 'bad' ? 'bg-badbg text-bad' : 'bg-warnbg text-warn'">{{ a[1] }}</span><span class="leading-snug">{{ a[0] }}</span></div>
      </div>
    </section>

    <section class="card p-5">
      <h3 class="m-0 font-semibold text-sm">Inter-company balances</h3><p class="text-xs text-muted mt-0.5 mb-3">Rs lakh, bank-evidenced balances only.</p>
      <div v-for="e in EXPO" :key="e[0]" class="grid items-center gap-3.5 py-1.5" style="grid-template-columns:minmax(120px,230px) 1fr 56px"><span>{{ e[0] }}</span><div class="h-2.5 rounded-full bg-line"><div class="h-2.5 rounded-full bg-c1" :style="{ width: e[1] / 18.4 * 100 + '%' }"></div></div><span class="text-right font-semibold tnum">{{ e[1].toFixed(2) }}</span></div>
    </section>
  </div>
</template>
