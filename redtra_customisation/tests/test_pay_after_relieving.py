# Copyright (c) 2026, redtra_customisation contributors

from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from redtra_customisation.rpayroll.doctype.salary_slip import salary_slip_overtime as module
from redtra_customisation.rpayroll.doctype.salary_slip.salary_slip_overtime import SalarySlipOvertime

LEFT_ON = "2026-11-20"


class TestAdditionalSalaryAfterRelieving(UnitTestCase):
	def _validate(self, **values):
		doc = frappe.new_doc("Additional Salary")
		doc.update({"employee": "EMP-TEST-001", **values})
		dates = {"date_of_joining": "2025-03-03", "relieving_date": LEFT_ON}

		def get_value(doctype, name, fieldname, *args, **kwargs):
			if isinstance(fieldname, list):
				return tuple(dates[f] for f in fieldname)
			return dates[fieldname]

		with patch("frappe.db.get_value", side_effect=get_value):
			doc.validate_dates()
		return doc

	def test_one_time_payment_after_relieving_date_is_allowed(self):
		self.assertEqual(str(self._validate(payroll_date="2026-12-20").payroll_date), "2026-12-20")

	def test_recurring_after_relieving_date_is_blocked(self):
		with self.assertRaises(frappe.ValidationError):
			self._validate(is_recurring=1, from_date="2026-11-01", to_date="2026-12-25")

	def test_before_joining_is_still_blocked(self):
		with self.assertRaises(frappe.ValidationError):
			self._validate(payroll_date="2025-01-01")


class TestSalarySlipAfterRelieving(UnitTestCase):
	def _payments(self, start, end, relieving=LEFT_ON):
		slip = SimpleNamespace(employee="EMP-TEST-001", start_date=start, end_date=end, relieving_date=relieving)
		rows = [frappe._dict(name="GRATUITY", is_recurring=0), frappe._dict(name="MONTHLY", is_recurring=1)]
		with patch.object(module, "get_additional_salaries", return_value=rows) as get:
			found = SalarySlipOvertime._payments_after_leaving(slip, "earnings")
		return [d.name for d in found], get.call_args and [str(a) for a in get.call_args.args[1:3]]

	def test_period_after_leaving_pays_one_time_payments_only(self):
		self.assertEqual(
			self._payments("2026-11-26", "2026-12-25"), (["GRATUITY"], ["2026-11-26", "2026-12-25"])
		)

	def test_period_of_leaving_starts_the_day_after_leaving(self):
		# HRMS itself takes the payments up to the relieving date, so nothing is paid twice
		self.assertEqual(
			self._payments("2026-10-26", "2026-11-25"), (["GRATUITY"], ["2026-11-21", "2026-11-25"])
		)

	def test_no_change_for_others(self):
		self.assertEqual(self._payments("2026-10-26", "2026-11-25", None), ([], None))
		self.assertEqual(self._payments("2026-10-26", "2026-11-25", "2026-11-25"), ([], None))
