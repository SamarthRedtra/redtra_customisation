# Copyright (c) 2026, Redtra Customisation and contributors
# For license information, please see license.txt

"""The final settlement (gratuity, arrears, ...) is usually paid after the employee has left."""

import frappe
from frappe.utils import getdate

from hrms.payroll.doctype.additional_salary.additional_salary import AdditionalSalary


class CustomAdditionalSalary(AdditionalSalary):
	def validate_dates(self):
		"""Allow a one-time payment dated after the relieving date. Recurring ones must still end by then."""
		relieving_date = frappe.db.get_value("Employee", self.employee, "relieving_date")
		if (
			self.is_recurring
			or not (relieving_date and self.payroll_date)
			or getdate(self.payroll_date) <= getdate(relieving_date)
		):
			return super().validate_dates()

		payroll_date, self.payroll_date = self.payroll_date, None
		try:
			super().validate_dates()
		finally:
			self.payroll_date = payroll_date
