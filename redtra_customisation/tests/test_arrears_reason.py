# Copyright (c) 2026, redtra_customisation contributors

import frappe
from frappe.tests import UnitTestCase

from redtra_customisation.rpayroll.arrears import FIELD, check_reason


def _entry(component="Arrear", **values):
	doc = frappe.new_doc("Additional Salary")
	doc.update({"salary_component": component, **values})
	return doc


class TestArrearsReason(UnitTestCase):
	def test_arrears_need_a_real_reason(self):
		for component in ("Arrear", "Arrears Due to Previous Month’s Salary Correction"):
			for reason in (None, "", "   ", ".", "--"):
				with self.assertRaises(frappe.MandatoryError):
					check_reason(_entry(component, **{FIELD: reason}))
			doc = _entry(component, **{FIELD: "  October overtime missed "})
			check_reason(doc)
			self.assertEqual(doc.get(FIELD), "October overtime missed")

	def test_other_components_do_not(self):
		check_reason(_entry("Overtime"))

	def test_entries_made_by_an_arrear_document_name_it(self):
		doc = _entry(ref_doctype="Payroll Correction", ref_docname="PC-0001")
		check_reason(doc)
		self.assertEqual(doc.get(FIELD), "Payroll Correction PC-0001")

	def test_saving_goes_through_the_check(self):
		with self.assertRaises(frappe.MandatoryError):
			_entry().run_method("before_validate")
