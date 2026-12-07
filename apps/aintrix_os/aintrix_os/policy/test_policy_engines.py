"""Unit tests for the framework-free policy engines. Run: python -m unittest -v (from this folder's parent)."""

import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal as D

from aintrix_os.policy import (
    access_grants as ag,
    authority_policy as ap,
    budget_forecast as bf,
    document_governance as dg,
    funding_repayment as fr,
    import_controls as ic,
    signing_workflow as sw,
)

T0 = datetime(2027, 4, 1, 9, 0)


class TestAuthorityPolicy(unittest.TestCase):
    def setUp(self):
        self.rules = [
            ap.ThresholdRule(joint_threshold=D("500000")),
            ap.ThresholdRule(joint_threshold=D("100000"), entity="Ryze Works"),
            ap.ThresholdRule(joint_threshold=D("50000"), entity="Ryze Works", category="Loan"),
        ]

    def req(self, amount, entity="Aintrix Global", category="Opex", requester="venture.ceo"):
        return ap.ApprovalRequest("R1", entity, category, D(amount), requester, T0)

    def act(self, who, role, decision="APPROVE", on_behalf_of=None, at=T0):
        return ap.ApprovalAction(who, role, decision, at, on_behalf_of)

    def test_most_specific_rule_wins(self):
        self.assertEqual(ap.pick_rule(self.rules, "Ryze Works", "Loan").joint_threshold, D("50000"))
        self.assertEqual(ap.pick_rule(self.rules, "Ryze Works", "Opex").joint_threshold, D("100000"))
        self.assertEqual(ap.pick_rule(self.rules, "Other", "Opex").joint_threshold, D("500000"))

    def test_joint_needs_both_group_accounts(self):
        r = self.req("600000")
        one = ap.evaluate(r, self.rules, [self.act("ceo", "Group CEO")], now=T0)
        self.assertEqual(one.status, "PENDING")
        self.assertEqual(one.missing_roles, ["Managing Director"])
        both = ap.evaluate(r, self.rules, [self.act("ceo", "Group CEO"), self.act("md", "Managing Director")], now=T0)
        self.assertEqual(both.status, "APPROVED")

    def test_requester_cannot_approve_own(self):
        r = self.req("600000", requester="ceo")
        d = ap.evaluate(r, self.rules, [self.act("ceo", "Group CEO"), self.act("md", "Managing Director")], now=T0)
        self.assertEqual(d.status, "PENDING")
        self.assertTrue(any("own request" in x for x in d.reasons))

    def test_one_person_cannot_fill_both_slots(self):
        r = self.req("600000")
        d = ap.evaluate(r, self.rules, [self.act("same", "Group CEO"), self.act("same", "Managing Director")], now=T0)
        self.assertEqual(d.status, "PENDING")

    def test_delegation_not_allowed_on_joint_by_default(self):
        r = self.req("600000")
        deleg = ap.Delegation("md", "deputy", "financial", T0 - timedelta(days=1), T0 + timedelta(days=5))
        acts = [self.act("ceo", "Group CEO"), self.act("deputy", "Managing Director", on_behalf_of="md")]
        self.assertEqual(ap.evaluate(r, self.rules, acts, [deleg], now=T0).status, "PENDING")

    def test_delegation_allowed_when_rule_permits(self):
        rules = [ap.ThresholdRule(joint_threshold=D("500000"), allow_delegation_on_joint=True)]
        r = self.req("600000")
        deleg = ap.Delegation("md", "deputy", "financial", T0 - timedelta(days=1), T0 + timedelta(days=5))
        acts = [self.act("ceo", "Group CEO"), self.act("deputy", "Managing Director", on_behalf_of="md")]
        self.assertEqual(ap.evaluate(r, rules, acts, [deleg], now=T0).status, "APPROVED")
        revoked = ap.Delegation("md", "deputy", "financial", T0 - timedelta(days=1), T0 + timedelta(days=5), revoked=True)
        self.assertEqual(ap.evaluate(r, rules, acts, [revoked], now=T0).status, "PENDING")

    def test_below_threshold_single_approver(self):
        r = self.req("1000")
        self.assertEqual(ap.evaluate(r, self.rules, [self.act("fin", None)], now=T0).status, "APPROVED")

    def test_rejection_is_final(self):
        r = self.req("1000")
        d = ap.evaluate(r, self.rules, [self.act("fin", None, "REJECT"), self.act("fin2", None)], now=T0)
        self.assertEqual(d.status, "REJECTED")

    def test_delayed_approval_escalates(self):
        r = self.req("600000")
        d = ap.evaluate(r, self.rules, [], now=T0 + timedelta(hours=49))
        self.assertEqual(d.status, "ESCALATE")
        self.assertTrue(d.escalate)

    def test_separation_of_duties(self):
        v = ap.separation_of_duties_violations({"financial": ["a", "b"], "legal_signing": ["b", "c"]})
        self.assertEqual(len(v), 1)
        self.assertIn("b", v[0])

    def test_invalid_input(self):
        with self.assertRaises(ap.PolicyError):
            ap.evaluate(self.req("0"), self.rules, [], now=T0)


class TestFundingRepayment(unittest.TestCase):
    def loan(self, rate="12"):
        return fr.FundingAccount("F1", "Loan", "Aintrix Global", "Ryze Works", D("12000"), transferred=True,
                                 annual_rate_pct=D(rate), start=date(2027, 4, 30))

    def pay(self, ref, amount):
        return fr.BankPayment(ref, date(2027, 5, 30), D(amount), "abc123")

    def test_schedule_equal_principal_and_interest(self):
        a = self.loan()
        rows = fr.build_schedule(a, installments=3, frequency_months=1)
        self.assertEqual([r.principal for r in rows], [D("4000.00")] * 3)
        self.assertEqual(rows[0].interest, D("120.00"))  # 12000 * 12% / 12
        self.assertEqual(rows[0].due_date, date(2027, 5, 30))
        self.assertEqual(rows[1].due_date, date(2027, 6, 30))
        self.assertEqual(sum(r.principal for r in rows), D("12000.00"))

    def test_no_schedule_before_transfer(self):
        a = self.loan()
        a.transferred = False
        with self.assertRaises(fr.FundingError):
            fr.build_schedule(a, 3)
        self.assertEqual(fr.outstanding(a), D("0.00"))
        self.assertEqual(fr.status(a, date(2027, 6, 1)), "NOT_TRANSFERRED")

    def test_payment_interest_first_then_principal(self):
        a = self.loan()
        fr.build_schedule(a, 3)
        applied = fr.apply_payment(a, self.pay("UTR1", "1000"))
        self.assertEqual(applied, {"interest": D("120.00"), "principal": D("880.00")})
        self.assertEqual(a.schedule[0].paid_interest, D("120.00"))
        self.assertEqual(a.schedule[0].paid_principal, D("880.00"))
        self.assertEqual(a.schedule[0].outstanding, D("3120.00"))
        # total still owed = remaining principal 12000-880 plus remaining interest of all installments
        self.assertEqual(fr.outstanding(a), D("12000.00") - D("880.00") + sum(i.interest for i in a.schedule) - D("120.00"))

    def test_full_settlement_and_overpayment_blocked(self):
        a = self.loan(rate="0")
        fr.build_schedule(a, 2)
        with self.assertRaises(fr.FundingError):
            fr.apply_payment(a, self.pay("UTR1", "12001"))
        fr.apply_payment(a, self.pay("UTR2", "12000"))
        self.assertEqual(fr.outstanding(a), D("0.00"))
        self.assertEqual(fr.status(a, date(2030, 1, 1)), "SETTLED")

    def test_duplicate_reference_and_missing_evidence_rejected(self):
        a = self.loan(rate="0")
        fr.build_schedule(a, 1)
        fr.apply_payment(a, self.pay("UTR1", "100"))
        with self.assertRaises(fr.FundingError):
            fr.apply_payment(a, self.pay("UTR1", "100"))
        with self.assertRaises(fr.FundingError):
            fr.apply_payment(a, fr.BankPayment("UTR9", date(2027, 6, 1), D("10"), ""))

    def test_equity_is_never_repayable(self):
        a = fr.FundingAccount("F2", "Equity contribution", "A", "B", D("5000"), transferred=True)
        self.assertEqual(fr.outstanding(a), D("0.00"))
        self.assertEqual(fr.status(a, date(2027, 6, 1)), "NOT_REPAYABLE")
        with self.assertRaises(fr.FundingError):
            fr.apply_payment(a, self.pay("U", "1"))

    def test_overdue_detection(self):
        a = self.loan(rate="0")
        fr.build_schedule(a, 3)
        self.assertEqual(fr.status(a, date(2027, 4, 1)), "ACTIVE")
        self.assertEqual(fr.status(a, date(2027, 6, 15)), "OVERDUE")

    def test_reconciliation_flags_mismatch(self):
        a = self.loan(rate="0")
        a.schedule = []
        pair = ("Aintrix Global", "Ryze Works")
        self.assertEqual(fr.reconcile([a], {pair: D("12000")}, {pair: D("12000")}), [])
        bad = fr.reconcile([a], {pair: D("12000")}, {pair: D("11000")})
        self.assertEqual(len(bad), 1)
        self.assertEqual(bad[0]["difference_borrower"], D("-1000.00"))

    def test_unscheduled_advance_outstanding(self):
        a = fr.FundingAccount("F3", "Advance", "A", "B", D("1000"), transferred=True)
        fr.apply_payment(a, self.pay("U1", "400"))
        self.assertEqual(fr.outstanding(a), D("600.00"))


class TestBudgetForecast(unittest.TestCase):
    def budget(self):
        return bf.Budget("Ryze Works", "2027-04", {"Payroll": D("100000"), "Software": D("10000")})

    def test_variance_flags(self):
        rows = {r["category"]: r for r in bf.variance(self.budget(), {"Payroll": D("90000"), "Software": D("12000"),
                                                                       "Travel": D("500")})}
        self.assertFalse(rows["Payroll"]["overspent"])
        self.assertEqual(rows["Payroll"]["remaining"], D("10000.00"))
        self.assertTrue(rows["Software"]["overspent"])
        self.assertTrue(rows["Software"]["needs_additional_approval"])
        self.assertTrue(rows["Travel"]["unplanned"])

    def test_check_expense(self):
        b = self.budget()
        self.assertTrue(bf.check_expense(b, {"Software": D("5000")}, "Software", "4000")["within_budget"])
        over = bf.check_expense(b, {"Software": D("9000")}, "Software", "2000")
        self.assertTrue(over["requires_additional_approval"])
        self.assertTrue(bf.check_expense(b, {}, "Travel", "10")["requires_additional_approval"])

    def test_revision_needs_authoriser_and_is_recorded(self):
        b = self.budget()
        with self.assertRaises(bf.BudgetError):
            b.revise("Software", "20000", "", "x", T0)
        b.revise("Software", "20000", "group.ceo", "launch", T0)
        self.assertEqual(b.limits["Software"], D("20000.00"))
        self.assertEqual(b.revisions[0].old_limit, D("10000.00"))

    def test_forecast_scenarios_and_labels(self):
        inp = bf.ForecastInputs(D("100000"), [D("50000")] * 3, [D("30000")] * 3, [D("10000")] * 3,
                                [D("5000")] * 3, [D("0")] * 3)
        best, exp, worst = bf.all_scenarios(inp)
        self.assertEqual(exp["months"][0]["closing_cash"], D("105000.00"))  # 100000+50000-(30000+10000+5000)
        self.assertGreater(best["closing_cash"], exp["closing_cash"])
        self.assertLess(worst["closing_cash"], exp["closing_cash"])
        self.assertEqual(exp["months"][0]["label"], "ESTIMATE")
        self.assertEqual(exp["opening_cash_label"], "ACTUAL")

    def test_worst_case_delay_and_negative_month(self):
        inp = bf.ForecastInputs(D("10000"), [D("50000")] * 3, [D("30000")] * 3, [D("10000")] * 3,
                                [D("0")] * 3, [D("0")] * 3)
        worst = bf.forecast(inp, bf.DEFAULT_SCENARIOS[2])
        self.assertEqual(worst["first_negative_month"], 1)  # collections delayed by one month

    def test_mismatched_series_rejected(self):
        with self.assertRaises(bf.BudgetError):
            bf.forecast(bf.ForecastInputs(D("1"), [D("1")], [D("1"), D("1")], [D("1")], [D("1")], [D("1")]),
                        bf.DEFAULT_SCENARIOS[1])

    def test_runway(self):
        self.assertEqual(bf.runway_months("120000", "20000"), D("6.0"))
        self.assertIsNone(bf.runway_months("120000", "-5"))


class TestImportControls(unittest.TestCase):
    rows = [
        {"date": "2027-04-05", "amount": "100.00", "currency": "INR", "category": "Software",
         "counterparty": "Vendor A", "description": "Licence", "reference": "UTR1"},
        {"date": "2027-04-06", "amount": "50", "currency": "INR", "category": "Software",
         "counterparty": "Vendor B", "description": "Tool", "reference": "UTR2"},
    ]
    P = (date(2027, 4, 1), date(2027, 4, 30))

    def test_columns(self):
        self.assertEqual(ic.check_columns(list(ic.REQUIRED_COLUMNS)), [])
        self.assertTrue(ic.check_columns(["date", "amount", "date"]))

    def test_fingerprint_is_order_independent(self):
        a = ic.workbook_fingerprint("E", *self.P, self.rows)
        b = ic.workbook_fingerprint("E", *self.P, list(reversed(self.rows)))
        c = ic.workbook_fingerprint("F", *self.P, self.rows)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_duplicates(self):
        rows = self.rows + [dict(self.rows[0])]
        res = ic.find_duplicates(rows, existing_keys=[("ref", "utr2")])
        self.assertEqual(res["duplicate_in_file"], [3])
        self.assertEqual(res["already_imported"], [2])

    def test_row_validation(self):
        self.assertEqual(ic.validate_row(self.rows[0], *self.P, "INR", ["Software"]), [])
        bad = dict(self.rows[0], date="2027-05-01", amount="abc", currency="USD", counterparty="=cmd()")
        errs = ic.validate_row(bad, *self.P, "INR", ["Software"])
        self.assertEqual(len(errs), 4)

    def test_formula_sanitised(self):
        self.assertEqual(ic.sanitize_cell("=SUM(A1)"), "'=SUM(A1)")
        self.assertEqual(ic.sanitize_cell("normal"), "normal")

    def test_submission_workflow(self):
        s = ic.Submission("E", "alice", T0, *self.P, fingerprint="x")
        s.transition("VALIDATED", "alice", T0)
        with self.assertRaises(ic.ImportControlError):
            s.transition("APPROVED", "alice", T0)  # self-approval
        s.transition("APPROVED", "bob", T0)
        self.assertEqual(s.reviewed_by, "bob")
        with self.assertRaises(ic.ImportControlError):
            s.transition("REJECTED", "bob", T0)

    def test_period_overlap_and_reconciliation(self):
        a = ic.Submission("E", "u", T0, date(2027, 4, 1), date(2027, 4, 30), "x")
        b = ic.Submission("E", "u", T0, date(2027, 4, 15), date(2027, 5, 15), "y")
        c = ic.Submission("F", "u", T0, date(2027, 4, 15), date(2027, 5, 15), "z")
        self.assertTrue(ic.periods_overlap(a, b))
        self.assertFalse(ic.periods_overlap(a, c))
        self.assertTrue(ic.reconciliation_report(self.rows, D("150"))["reconciled"])
        self.assertFalse(ic.reconciliation_report(self.rows, D("149"))["reconciled"])


class TestSigningWorkflow(unittest.TestCase):
    def req(self):
        r = sw.SigningRequest("AG1", "h1", [sw.Signer("a", 1), sw.Signer("b", 2, "DSC")])
        r.start()
        return r

    def test_order_is_enforced(self):
        r = self.req()
        with self.assertRaises(sw.SigningError):
            r.sign("b", "h1", T0)
        r.sign("a", "h1", T0)
        r.sign("b", "h1", T0 + timedelta(hours=1))
        self.assertEqual(r.status, "COMPLETED")

    def test_hash_mismatch_and_impersonation_blocked(self):
        r = self.req()
        with self.assertRaises(sw.SigningError):
            r.sign("a", "tampered", T0)
        with self.assertRaises(sw.SigningError):
            r.sign("a", "h1", T0, acting_user="someone.else")

    def test_retry_backoff_then_manual_review(self):
        r = self.req()
        pol = sw.RetryPolicy(max_attempts=3, base_delay_seconds=60)
        first = r.record_provider_failure("timeout", T0, pol)
        self.assertEqual(first["action"], "RETRY")
        self.assertEqual(r.next_retry_at, T0 + timedelta(seconds=60))
        r.record_provider_failure("timeout", T0, pol)
        self.assertEqual(r.next_retry_at, T0 + timedelta(seconds=120))
        last = r.record_provider_failure("timeout", T0, pol)
        self.assertEqual(last["action"], "MANUAL_REVIEW")
        self.assertEqual(r.status, "MANUAL_REVIEW")

    def test_decline_cancels(self):
        r = self.req()
        r.decline("a", "disagree", T0)
        self.assertEqual(r.status, "CANCELLED")
        with self.assertRaises(sw.SigningError):
            r.sign("b", "h1", T0)

    def test_validation_on_start(self):
        with self.assertRaises(sw.SigningError):
            sw.SigningRequest("X", "h", [sw.Signer("a", 1), sw.Signer("b", 1)]).start()
        with self.assertRaises(sw.SigningError):
            sw.SigningRequest("X", "", [sw.Signer("a", 1)]).start()
        with self.assertRaises(sw.SigningError):
            sw.SigningRequest("X", "h", [sw.Signer("a", 1, "FAX")]).start()

    def test_dashboard(self):
        a, b = self.req(), self.req()
        b.agreement_id = "AG2"
        b.record_provider_failure("e", T0, sw.RetryPolicy(max_attempts=1))
        dash = sw.failure_dashboard([a, b], T0)
        self.assertEqual(dash["manual_review"], ["AG2"])


class TestDocumentGovernance(unittest.TestCase):
    def test_retention_and_hold(self):
        d = dg.Document("D1", "E", "FINANCE", date(2020, 1, 1))
        self.assertEqual(dg.disposal_date(d), date(2028, 1, 1))
        self.assertFalse(dg.can_dispose(d, date(2027, 1, 1))["allowed"])
        self.assertTrue(dg.can_dispose(d, date(2028, 1, 2))["allowed"])
        dg.place_hold(d, "litigation", "legal.lead")
        self.assertFalse(dg.can_dispose(d, date(2030, 1, 1))["allowed"])
        with self.assertRaises(dg.DocumentError):
            dg.release_hold(d, "legal.lead", "legal.lead")
        dg.release_hold(d, "legal.lead", "cfo")
        self.assertTrue(dg.can_dispose(d, date(2030, 1, 1))["allowed"])

    def test_executed_agreements_never_disposed(self):
        d = dg.Document("D2", "E", "LEGAL", date(1990, 1, 1), kind="EXECUTED_AGREEMENT")
        self.assertIsNone(dg.disposal_date(d))
        self.assertFalse(dg.can_dispose(d, date(2100, 1, 1))["allowed"])

    def test_download_audit_expiry_and_archive(self):
        d = dg.Document("D3", "E", "CORPORATE", date(2020, 1, 1), expires_on=date(2027, 5, 1))
        dg.record_download(d, "alice", T0, "v2")
        self.assertEqual(d.downloads[0][0], "alice")
        self.assertEqual(dg.expiring([d], date(2027, 4, 1)), [d])
        plan = dg.archival_plan("E", [d, dg.Document("D4", "Other", "HR", date(2020, 1, 1))])
        self.assertEqual(plan["export_all"], ["D3"])
        self.assertEqual(plan["permanent"], ["D3"])

    def test_hold_needs_reason(self):
        with self.assertRaises(dg.DocumentError):
            dg.place_hold(dg.Document("D", "E", "HR", date(2020, 1, 1)), "", "x")


class TestAccessGrants(unittest.TestCase):
    def g(self, user, role, entity=None, by="admin", **kw):
        return ag.Grant(user, entity, role, by, T0 - timedelta(days=1), **kw)

    def test_entity_isolation(self):
        grants = [self.g("v1", "Venture CEO", "Ryze Works")]
        self.assertTrue(ag.can_access(grants, "v1", "Ryze Works", T0))
        self.assertFalse(ag.can_access(grants, "v1", "Aintrix Global", T0))

    def test_group_authority_sees_all_and_developer_sees_none(self):
        grants = [self.g("ceo", "Group CEO"), self.g("dev", "Developer")]
        self.assertTrue(ag.can_access(grants, "ceo", "Anything", T0))
        self.assertFalse(ag.can_access(grants, "dev", "Anything", T0))

    def test_revocation_and_expiry(self):
        g = self.g("v1", "Venture CEO", "E", expires_at=T0 + timedelta(days=10))
        self.assertTrue(ag.can_access([g], "v1", "E", T0))
        self.assertFalse(ag.can_access([g], "v1", "E", T0 + timedelta(days=11)))
        ag.revoke(g, "admin", T0)
        self.assertFalse(ag.can_access([g], "v1", "E", T0))
        with self.assertRaises(ag.AccessError):
            ag.revoke(g, "admin", T0)
        with self.assertRaises(ag.AccessError):
            ag.revoke(self.g("v2", "Venture CEO", "E"), "v2", T0)

    def test_dry_run_blocks_third_group_account(self):
        existing = [self.g("ceo", "Group CEO"), self.g("md", "Managing Director")]
        res = ag.dry_run(existing, self.g("third", "Managing Director"), T0)
        self.assertFalse(res["allowed"])
        res2 = ag.dry_run(existing[:1], self.g("md", "Managing Director"), T0)
        self.assertTrue(res2["allowed"])

    def test_dry_run_rules(self):
        self.assertFalse(ag.dry_run([], self.g("x", "Venture CEO", None), T0)["allowed"])
        self.assertFalse(ag.dry_run([], self.g("x", "Venture CEO", "E", by="x"), T0)["allowed"])
        self.assertFalse(ag.dry_run([self.g("x", "Employee", "E")], self.g("x", "Developer"), T0)["allowed"])
        self.assertFalse(ag.dry_run([], self.g("x", "Wizard"), T0)["allowed"])
        past = self.g("x", "Employee", "E", expires_at=T0 - timedelta(days=1))
        self.assertFalse(ag.dry_run([], past, T0)["allowed"])

    def test_expiring_soon(self):
        g = self.g("v1", "Employee", "E", expires_at=T0 + timedelta(days=3))
        self.assertEqual(ag.expiring_soon([g], T0), [g])


if __name__ == "__main__":
    unittest.main()
