# Design system contract

The same Vue application, navigation model, business components and authorization serve both registers. Semantic tokens cover surface, text, focus, spacing, density, motion and status roles. Route-level themes select values without changing workflow or data access.

**Operational.** Finance, employee, project and buying surfaces prioritize dense tables, readable column headers, keyboard navigation, visible filters, labeled validation errors and responsive forms. Provide a scoped scroll region for wide tables and retain context at narrow widths.

**Private.** Use the shared palette for approved executive and signing routes. Render the same accessible status component used in operational screens. Display signature or approval only from verified server evidence. KPI and balance cards display source, entity scope, reporting period, last refresh and stale or provisional state.

Acceptance scenarios cover WCAG 2.2 AA contrast, keyboard focus and order, 320 CSS pixel reflow, reduced motion and screen-reader announcement of errors and status. Include distinct labels for approval, agreement execution, payment, posting and reconciliation. V2 pp. 27–34 defines register scope and usage guardrails. Never render missing values as zero. Accessibility and user preference require implementation tests.

## Shared color palette

The approved AURORA palette supersedes the brand colors in V2. Both registers use [the same CSS tokens](../../frontend/styles/tokens.css). Light is the default in the token file. The `data-theme` selectors define color scopes for use when the frontend is implemented.

| Global token | Approved value |
| --- | --- |
| `--bg-primary` | `#f4eee5` |
| `--bg-dark` | `#0d0d0d` |
| `--text-primary` | `#1a1a1a` |
| `--text-secondary` | `#666666` |
| `--text-light` | `#ffffff` |
| `--accent-button` | `#d8965d` |
| `--border-dark` | `#333333` |
| `--border-light` | `#d1c9bf` |

| Components | Color roles |
| --- | --- |
| Dashboard canvas | Background, primary text and muted text |
| Sidebar, top bar, executive KPI cards, modals, dropdowns, notifications, approval panels and legal document viewers | Surface, primary and muted text, divider |
| Accent buttons | Button accent, dark button label and control border wherever the button boundary identifies the control |
| Inputs and data tables | Surface and text, control border for inputs, divider for decorative table lines |
| Status containers | Shared surface and readable text. Retain semantic error, warning and success colors alongside explicit status labels or icons. Verify contrast when choosing semantic colors. |
| Hover, selection and focus | Hover and selected surfaces, with an additional selected indicator for persistent selection. Pair it with the existing selected semantics. Apply the focus color where it contrasts with the adjacent surface. |

Light mode uses the warm background and surface with dark text and gray secondary text. Use the light border for decorative dividers, and the dark border where a control boundary or focus indicator needs to be visible. Use primary text on hover and selected fills. Secondary text on those fills falls below the normal-text AA threshold.

Dark mode uses the dark background, dark-border color for muted surfaces and dividers, white primary text and the light-border color for secondary text and control outlines. Both modes use dark text on the accent button. In dark mode, place the white focus indicator against the surrounding dark surface, with separation from the accent fill where needed. Verify rendered focus and state indicators against adjacent colors. Decorative dividers and surface changes alone provide insufficient contrast for required control boundaries or state indicators.
