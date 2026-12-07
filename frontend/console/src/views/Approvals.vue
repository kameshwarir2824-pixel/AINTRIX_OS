<script setup>
import { computed, reactive, ref } from 'vue'
import { APPROVALS, FLOW } from '../data.js'
const props = defineProps({ role: String })
const signed = reactive({})  // signed[id] = { ga1: bool, ga2: bool }
const selId = ref('A-1042')
const list = computed(() => (props.role === 'vceo' ? APPROVALS.filter((a) => a.id === 'A-1043') : APPROVALS))
const cur = computed(() => list.value.find((a) => a.id === selId.value) || list.value[0])
const slot = computed(() => (props.role === 'ga1' || props.role === 'ga2') ? props.role : null)
const sig = (a) => signed[a.id] || (signed[a.id] = { ga1: false, ga2: false })
const status = (a) => {
  const s = sig(a)
  if (a.joint) return s.ga1 && s.ga2 ? ['Approved by both', 'ok'] : s.ga1 ? ['Needs Group Authority 2', 'warn'] : s.ga2 ? ['Needs Group Authority 1', 'warn'] : ['Needs both', 'warn']
  return s.ga1 || s.ga2 ? ['Approved', 'ok'] : ['Waiting', 'warn']
}
const tone = { ok: 'bg-okbg text-ok', warn: 'bg-warnbg text-warn', bad: 'bg-badbg text-bad', info: 'bg-infobg text-info' }
const why = computed(() => slot.value ? (cur.value.joint ? 'Switch role to add the second signature. ' : '') : props.role === 'fin' ? 'You requested this, so you cannot approve it. ' : 'Your role cannot approve group money. ')
const toggle = () => { const s = sig(cur.value); s[slot.value] = !s[slot.value] }
</script>
<template>
  <div class="flex flex-wrap gap-3.5 items-start">
    <div class="card flex-[1_1_300px] min-w-0 p-1.5">
      <button v-for="a in list" :key="a.id" type="button" class="block w-full text-left rounded-lg px-3 py-3 border-0 bg-transparent text-ink" :class="cur.id === a.id ? 'bg-hover' : ''" :aria-pressed="cur.id === a.id" @click="selId = a.id">
        <div class="text-[11px] text-muted">{{ a.id }} · {{ a.cls }}</div>
        <div class="font-semibold my-0.5">{{ a.title }}</div>
        <div class="flex items-center justify-between gap-2"><span class="tnum">{{ a.amount }}</span><span class="pill" :class="tone[status(a)[1]]">{{ status(a)[0] }}</span></div>
      </button>
    </div>
    <div class="card flex-[2_1_460px] min-w-0 p-6">
      <div class="text-xs text-muted">{{ cur.id }} · requested by {{ cur.by }}</div>
      <h2 class="mt-1 mb-0 text-xl font-bold">{{ cur.title }}</h2>
      <div class="text-2xl font-bold mt-1.5 mb-5 tnum">{{ cur.amount }}</div>
      <div class="font-semibold mb-1.5">Policy checks</div>
      <div v-for="c in cur.checks" :key="c[1]" class="flex gap-2.5 items-start py-2 border-t border-line leading-snug"><span class="pill w-[58px] text-center" :class="tone[c[2]]">{{ c[0] }}</span><span>{{ c[1] }}</span></div>
      <div class="font-semibold mt-5 mb-2">Signatures</div>
      <div class="flex flex-wrap gap-2.5 mb-3.5">
        <span class="border border-line rounded-lg px-3 py-2">Group Authority 1 <b :class="sig(cur).ga1 ? 'text-ok' : 'text-muted'">{{ sig(cur).ga1 ? 'signed' : 'not yet' }}</b></span>
        <span v-if="cur.joint" class="border border-line rounded-lg px-3 py-2">Group Authority 2 <b :class="sig(cur).ga2 ? 'text-ok' : 'text-muted'">{{ sig(cur).ga2 ? 'signed' : 'not yet' }}</b></span>
      </div>
      <button v-if="slot" type="button" class="btn" :class="sig(cur)[slot] ? 'bg-transparent text-ink' : 'bg-accent text-onaccent border-accent'" @click="toggle">{{ sig(cur)[slot] ? 'Withdraw my signature' : (slot === 'ga1' ? 'Sign as Group Authority 1' : 'Sign as Group Authority 2') }}</button>
      <div class="mt-3 font-semibold" :class="status(cur)[1] === 'ok' ? 'text-ok' : 'text-warn'">{{ status(cur)[0] }}</div>
      <div class="mt-1 text-xs text-muted leading-relaxed">{{ why }}Approving records a decision only. Money moves only through the bank.</div>
      <div class="font-semibold mt-5 mb-2">Where this request is in the funding workflow</div>
      <ol class="m-0 p-0 list-none flex flex-wrap gap-1.5">
        <li v-for="(s, i) in FLOW" :key="s" class="rounded-full border px-2.5 py-1 text-xs" :class="i + 1 <= cur.step ? 'bg-okbg text-ok border-transparent font-medium' : 'border-line text-muted'"><span class="tnum">{{ i + 1 }}</span> {{ s }}</li>
      </ol>
    </div>
  </div>
</template>
