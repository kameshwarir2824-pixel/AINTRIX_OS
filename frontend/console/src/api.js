// Thin adapter for the Frappe backend. The console runs on sample data until each call below is wired to its screen.
// Whitelisted methods that exist in aintrix_os/command_centre.py:
//   get_command_centre, get_financial_snapshot, get_venture_performance, get_risk_radar,
//   get_attention_inbox, get_composite_health_score, export_command_centre (POST)
const BASE = '/api/method/'
async function call(method, params = {}) {
  const q = new URLSearchParams(params).toString()
  const r = await fetch(BASE + method + (q ? '?' + q : ''), { credentials: 'same-origin', headers: { Accept: 'application/json' } })
  if (!r.ok) throw new Error(method + ' ' + r.status)
  return (await r.json()).message
}
export async function probe() {
  try { const user = await call('frappe.auth.get_logged_user'); return { live: !!user && user !== 'Guest', user } } catch { return { live: false, user: null } }
}
export const commandCentre = (company) => call('aintrix_os.command_centre.get_command_centre', company ? { company } : {})
export const healthScore = (company) => call('aintrix_os.command_centre.get_composite_health_score', company ? { company } : {})
export const attentionInbox = (company) => call('aintrix_os.command_centre.get_attention_inbox', company ? { company } : {})
