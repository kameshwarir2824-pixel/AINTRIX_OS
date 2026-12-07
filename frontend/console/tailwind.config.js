const v = (n) => `var(--${n})`
export default {
  content: ['./index.html', './src/**/*.{vue,js}'],
  theme: { extend: {
    fontFamily: { sans: ['Inter', 'system-ui', 'sans-serif'] },
    colors: { page: v('bg'), surface: v('surface'), ink: v('text'), muted: v('muted'), line: v('line'), accent: v('accent'), onaccent: v('onaccent'), hover: v('hover'),
      ok: v('ok'), okbg: v('okbg'), warn: v('warn'), warnbg: v('warnbg'), bad: v('bad'), badbg: v('badbg'), info: v('info'), infobg: v('infobg'), c1: v('c1'), c2: v('c2') }
  } },
  plugins: []
}
