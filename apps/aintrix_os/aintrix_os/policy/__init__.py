"""Framework-free business policy engines for AINTRIX OS (Part 1 backend).

These modules contain pure Python logic (no Frappe imports) so they can be unit
tested anywhere. Frappe controllers call them and persist the results. Nothing
here moves money, signs documents or changes records: every engine returns a
decision that the calling controller must enforce and audit.

All amounts use Decimal. Provisional thresholds are placeholders until the
owner approves ADR-0002, ADR-0003 and ADR-0004.
"""
