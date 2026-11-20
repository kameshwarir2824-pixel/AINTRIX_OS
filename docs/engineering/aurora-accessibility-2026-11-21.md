# Scoped AURORA accessibility evidence

`check_aurora_accessibility.cjs` passed 32 automated scans: populated AINTRIX Home, Organization, CRM and KPI Portfolio regions at 1280, 768, 390 and 320 px, in light and dark themes. The browser context requested reduced motion. Axe WCAG 2 A/AA, 2.1 AA and 2.2 AA checks reported zero violations; the included regions stayed within the viewport. The result JSON is retained privately as `aurora-accessibility-results.json`. Native toolbars and other ERPNext regions were outside the scan selector.

The runner uses the private lab's Playwright 1.65.1 and `@axe-core/playwright` 4.14.0 with installed Chrome. Reproduce with the existing private `AINTRIX_PHASE2_SECRET_DIR` and `NODE_PATH` configuration:

```powershell
node infra/scripts/check_aurora_accessibility.cjs
```

No confirmed application CSS defect arose from these scans. Existing functional browser checks provide the separately recorded navigation, focus and native form evidence. Full keyboard traversal, manual screen-reader evaluation, all dialogs/charts, every AINTRIX route and native ERPNext accessibility remain incomplete. Mobile native toolbar action-menu interaction was not established by this automated scan: each populated scene was prepared at desktop width before resizing. Zero automated violations do not establish WCAG certification or whole Phase 4 acceptance. No theme tokens were changed.
