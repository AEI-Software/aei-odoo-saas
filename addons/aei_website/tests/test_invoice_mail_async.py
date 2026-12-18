"""HU-12: the invoice e-mail never runs inside the accounting transaction of the payment."""
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestInvoiceMailIsAsync(TransactionCase):
    """Odoo's own queue (`sale.async_emails`) sends the invoice PDF, outside the confirmation of the payment."""

    def test_the_invoice_is_sent_by_the_queue(self):
        params = self.env["ir.config_parameter"].sudo()
        self.assertEqual(params.get_param("sale.async_emails"), "True")

    def test_the_queue_job_exists_and_is_active(self):
        cron = self.env.ref("sale.send_invoice_cron", raise_if_not_found=False)
        self.assertTrue(cron)
        self.assertTrue(cron.active)
