# Copyright (c) 2026, Redtra Customisation and contributors
# For license information, please see license.txt

"""Arrears in Additional Salary need a reason, whoever or whatever creates them."""

import frappe
from frappe import _

FIELD = "custom_arrears_reason"
# HRMS documents that create Additional Salary on submit: they are the reason themselves
SOURCES = ("Arrear", "Payroll Correction")
IS_ARREARS = "(doc.salary_component || '').toLowerCase().includes('arrear')"

CUSTOM_FIELDS = {
	"Additional Salary": [
		{
			"fieldname": FIELD,
			"fieldtype": "Small Text",
			"label": "Reason for Arrears",
			"description": "Why is this paid now: which month, and what was missed or corrected?",
			"insert_after": "amount",
			"depends_on": f"eval:{IS_ARREARS} || doc.{FIELD}",
			"mandatory_depends_on": f"eval:{IS_ARREARS}",
			"in_list_view": 1,
			# So HR can add the reason to entries submitted before this field existed
			"allow_on_submit": 1,
			# A duplicated entry needs its own reason (amending keeps it)
			"no_copy": 1,
		}
	]
}


def is_arrears(component: str | None) -> bool:
	return "arrear" in (component or "").lower()


def _is_reason(text: str) -> bool:
	"""A dot or a dash is not a reason."""
	return sum(c.isalnum() for c in text) >= 3


def check_reason(doc, method=None):
	reason = (doc.get(FIELD) or "").strip()
	if not reason and doc.get("ref_doctype") in SOURCES:
		reason = _("{0} {1}").format(_(doc.ref_doctype), doc.ref_docname)
	doc.set(FIELD, reason)
	if is_arrears(doc.salary_component) and not _is_reason(reason):
		frappe.throw(
			_("Please enter the Reason for Arrears: which month, and what was missed or corrected."),
			frappe.MandatoryError,
			title=_("Reason needed"),
		)
