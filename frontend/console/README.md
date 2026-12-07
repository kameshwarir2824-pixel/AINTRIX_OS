# Aintrix Console

The executive front end for Aintrix OS. Vue 3, Vite and Tailwind, the stack named in the roadmap for the custom layer
("AINTRIX Frappe application + Vue/Frappe UI"). Palette comes from `frontend/styles/tokens.css`.

- 23 screens following the SRS sections: Command Centre (A to E plus critical issues shown separately), strategy and goals,
  KPIs, financial, inter-company funding (13-step workflow), approvals with joint signing, budget, resource allocation,
  agreements, signing, tasks, blockers and risks, customers, vendors, products, people, compliance, meetings and decisions,
  delegation of authority, business continuity, documents, AI, access, system health.
- Eight roles. Menus and data scope change with the role (Venture CEO sees only their company; Developer sees no business data).
- Light and dark themes, keyboard friendly, WCAG 2.1 AA checked with axe at 1280, 768, 390 and 320 px.

## Status: preview on sample data
All figures are sample data in `src/data.js`. `src/api.js` already calls the whitelisted methods in
`aintrix_os/command_centre.py`; wiring each screen to them, and mapping Frappe roles to the console roles, is the next job.
Role switching in the header is a preview aid. Production must take the role from the signed-in Frappe user.

## Run
    npm install
    npm run dev      # development
    npm run build    # writes dist/, served by nginx at /console/ (see deploy/nginx/aintrix.conf)
