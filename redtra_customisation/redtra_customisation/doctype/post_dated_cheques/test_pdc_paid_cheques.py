# Copyright (c) 2026, redtra_customisation contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests import UnitTestCase

from redtra_customisation.redtra_customisation.doctype.post_dated_cheques import post_dated_cheques as pdc_module

INVOICE = "SKD-PI-TEST"
CHEQUE = 116655.8


def _fake_get_all(pdcs, submitted_entries):
	"""pdcs: {name: (status, payment_entry)}, each allocating CHEQUE to INVOICE."""

	def get_all(doctype, filters=None, fields=None, pluck=None, **kwargs):
		filters = filters or {}
		if doctype == "PDC Invoice Reference":
			parents = [filters["parent"]] if "parent" in filters and isinstance(filters["parent"], str) else list(pdcs)
			if isinstance(filters.get("parent"), list):
				parents = [p for p in pdcs if p != filters["parent"][1]]
			return [frappe._dict(parent=p, allocated_amount=CHEQUE) for p in parents]
		if doctype == "Post Dated Cheques":
			names = filters["name"][1]
			if "status" in filters:
				rows = [
					frappe._dict(name=n, payment_entry=pdcs[n][1])
					for n in names
					if pdcs[n][0] != "Cancelled"
				]
			else:
				rows = [frappe._dict(name=n, amount=CHEQUE) for n in names]
			return [r.name for r in rows] if pluck else rows
		if doctype == "Payment Entry":
			return [n for n in filters["name"][1] if n in submitted_entries]
		raise AssertionError(doctype)

	return get_all


class TestPDCPaidCheques(UnitTestCase):
	def remaining(self, outstanding, pdcs, submitted_entries=(), exclude_pdc=None):
		with (
			patch.object(pdc_module, "get_primary_invoice_outstanding", return_value=outstanding),
			patch.object(pdc_module.frappe, "get_all", side_effect=_fake_get_all(pdcs, set(submitted_entries))),
		):
			return pdc_module.get_remaining_pdc_allocatable("Purchase Invoice", INVOICE, exclude_pdc=exclude_pdc)

	def test_cheque_already_paid_is_not_deducted_again(self):
		# First cheque converted and its payment submitted: outstanding is already 244,977.01 - 116,655.80.
		remaining = self.remaining(128321.21, {"PDC-1": ("Converted", "PE-1")}, submitted_entries={"PE-1"})
		self.assertAlmostEqual(remaining, 128321.21, places=2)

	def test_pending_cheque_still_reserves(self):
		remaining = self.remaining(244977.01, {"PDC-1": ("Pending", None)})
		self.assertAlmostEqual(remaining, 244977.01 - CHEQUE, places=2)

	def test_converted_cheque_with_draft_payment_still_reserves(self):
		# A draft Payment Entry is not in the ledger yet, so the cheque must still hold its amount.
		remaining = self.remaining(244977.01, {"PDC-1": ("Converted", "PE-1")})
		self.assertAlmostEqual(remaining, 244977.01 - CHEQUE, places=2)

	def test_existing_pdc_ignores_paid_cheques(self):
		with patch.object(
			pdc_module.frappe,
			"get_all",
			side_effect=_fake_get_all({"PDC-1": ("Converted", "PE-1")}, {"PE-1"}),
		):
			self.assertIsNone(pdc_module.get_existing_pdc_for_invoice("Purchase Invoice", INVOICE))
