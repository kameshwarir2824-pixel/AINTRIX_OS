<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ROLES, NAV, LBL, IC, GRP, screens } from './data.js'
import { probe } from './api.js'
import Icon from './components/Icon.vue'
import Dashboard from './views/Dashboard.vue'
import Approvals from './views/Approvals.vue'
import Screen from './views/Screen.vue'
const role = ref('ga1'); const view = ref('dash'); const dark = ref(false); const menu = ref(false); const session = ref({ live: false, user: null })
const allowed = computed(() => NAV[role.value])
const current = computed(() => (allowed.value.includes(view.value) ? view.value : allowed.value[0]))
const defs = computed(() => screens(role.value))
const groups = computed(() => GRP.map((g) => [g[0], g[1].filter((x) => allowed.value.includes(x))]).filter((g) => g[1].length))
const title = computed(() => current.value === 'dash' ? 'Group Command Centre' : current.value === 'approvals' ? 'Approvals' : defs.value[current.value]?.t)
const subtitle = computed(() => current.value === 'dash' ? 'Financial position, execution, leadership, risk and governance in one view' + (role.value === 'vceo' ? ' (Ryze Works only).' : '.') : current.value === 'approvals' ? 'Joint approval, no self-approval, every check shown before anyone signs.' : defs.value[current.value]?.s)
watch(role, () => { view.value = NAV[role.value][0]; menu.value = false })
watch(dark, (d) => document.documentElement.setAttribute('data-theme', d ? 'dark' : 'light'), { immediate: true })
onMounted(async () => { session.value = await probe(); if (window.matchMedia?.('(prefers-color-scheme: dark)').matches) dark.value = true })
const go = (x) => { view.value = x; menu.value = false }
</script>
<template>
  <a href="#main" class="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-accent focus:text-onaccent focus:px-3 focus:py-2">Skip to content</a>
  <div class="flex flex-wrap min-h-screen">
    <nav :class="menu ? 'flex' : 'hidden md:flex'" class="flex-col w-full md:w-[240px] md:flex-none box-border px-2.5 py-3 border-r border-line bg-page" aria-label="Main">
      <div class="flex items-center gap-2.5 px-2 pt-1.5 pb-3.5"><div class="w-[30px] h-[30px] rounded-lg bg-accent text-onaccent flex items-center justify-center font-bold">A</div><div><div class="font-semibold text-sm">Aintrix OS</div><div class="text-[11px] text-muted">Aintrix Global Private Limited</div></div></div>
      <div class="flex-1 overflow-auto">
        <template v-for="g in groups" :key="g[0]">
          <div class="px-2 pt-3.5 pb-1 text-[11px] font-medium text-muted">{{ g[0] }}</div>
          <button v-for="x in g[1]" :key="x" type="button" class="flex w-full items-center gap-2.5 text-left rounded-md px-2 min-h-[36px] border-0 text-ink hover:bg-hover" :class="current === x ? 'bg-surface font-semibold shadow-[0_0_0_1px_var(--line)]' : 'bg-transparent'" :aria-current="current === x ? 'page' : undefined" @click="go(x)"><span :class="current === x ? 'text-c1' : 'text-muted'"><Icon :path="IC[x]" /></span>{{ LBL[x] }}</button>
        </template>
      </div>
      <div class="card p-3 mt-2.5"><div class="text-[11px] text-muted">Viewing as</div><div class="font-semibold mt-0.5">{{ ROLES[role][0] }}</div><div class="text-[11px] text-muted leading-snug mt-1">{{ ROLES[role][1] }}</div></div>
    </nav>
    <div class="flex-[999_1_560px] min-w-0 flex flex-col">
      <header class="flex flex-wrap gap-3 items-center justify-between px-4 md:px-7 py-2.5 min-h-[52px] border-b border-line bg-surface">
        <div class="flex items-center gap-2 text-muted"><button type="button" class="md:hidden btn !min-h-[40px] !px-3" :aria-expanded="menu" @click="menu = !menu">Menu</button><span class="hidden sm:inline">Aintrix</span><span class="hidden sm:inline">/</span><span class="text-ink font-semibold">{{ title }}</span></div>
        <div class="flex flex-wrap items-center gap-2.5">
          <label for="role" class="text-xs text-muted">Role</label>
          <select id="role" v-model="role" class="min-h-[40px] rounded-md border border-line bg-surface text-ink px-2"><option v-for="(r, k) in ROLES" :key="k" :value="k">{{ r[0] }}</option></select>
          <button type="button" class="btn !min-h-[40px] !px-3 !font-medium" :aria-pressed="dark" @click="dark = !dark">{{ dark ? 'Light' : 'Dark' }}</button>
          <span class="pill bg-warnbg text-warn">{{ session.live ? 'Signed in: ' + session.user + ', sample data' : 'Sample data' }}</span>
        </div>
      </header>
      <main id="main" class="px-4 md:px-7 pt-6 pb-12 flex flex-col gap-4.5" tabindex="-1">
        <div><h1 class="m-0 text-[22px] font-bold tracking-tight">{{ title }}</h1><p class="mt-1 mb-0 text-muted max-w-3xl leading-relaxed">{{ subtitle }}</p></div>
        <Dashboard v-if="current === 'dash'" :role="role" />
        <Approvals v-else-if="current === 'approvals'" :role="role" />
        <Screen v-else :id="current" :def="defs[current]" :key="current + role" />
      </main>
    </div>
  </div>
</template>
