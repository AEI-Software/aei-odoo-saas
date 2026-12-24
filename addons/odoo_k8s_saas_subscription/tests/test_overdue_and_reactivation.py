# -*- coding: utf-8 -*-
"""HU-15: overdue renewal invoices drive the reminders and the suspension, and paying one switches the system back on."""

from odoo.tests import TransactionCase, tagged

from .lifecycle_fixtures import STAGE_CLOSED, LifecycleFixtures

LEVEL1 = 'odoo_k8s_saas_subscription.email_template_dunning_level1'
LEVEL2 = 'odoo_k8s_saas_subscription.email_template_dunning_level2'
LEVEL3 = 'odoo_k8s_saas_subscription.email_template_dunning_level3'
REACTIVATED = 'odoo_k8s_saas_subscription.email_template_saas_reactivated'


@tagged('post_install', '-at_install', 'saas_lifecycle')
class TestOverdueRenewals(LifecycleFixtures, TransactionCase):
    """The cron looks at unpaid, overdue invoices, never at the next renewal date."""

    def setUp(self):
        """Create a running subscription with one ready environment."""
        super().setUp()
        self.setup_lifecycle()
        self.sub = self.make_subscription()
        self.inst = self.make_instance(self.sub, 'acme-mora')

    def _run(self):
        """Run the overdue control."""
        self.env['sale.subscription']._cron_suspend_overdue()

    def test_an_invoice_one_day_overdue_sends_the_first_reminder_only(self):
        self.make_invoice(self.sub, days_overdue=1)
        self._run()
        self.assertEqual(self.inst.dunning_level, 1)
        self.assertEqual(self.inst.state, 'ready')
        self.assertEqual(self.mailed_templates(), [LEVEL1])

    def test_three_days_overdue_sends_the_final_warning(self):
        self.make_invoice(self.sub, days_overdue=3)
        self._run()
        self.assertEqual((self.inst.dunning_level, self.inst.state), (2, 'ready'))
        self.assertEqual(self.mailed_templates(), [LEVEL2])

    def test_five_days_overdue_suspends_and_tells_the_customer(self):
        self.make_invoice(self.sub, days_overdue=5)
        self._run()
        self.assertEqual((self.inst.dunning_level, self.inst.state), (3, 'suspended'))
        self.assertEqual(self.mailed_templates(), [LEVEL3])

    def test_a_past_renewal_date_without_an_overdue_invoice_changes_nothing(self):
        self.sub.recurring_next_date = self.today.replace(year=self.today.year - 1)
        self._run()
        self.assertEqual((self.inst.dunning_level, self.inst.state), (0, 'ready'))
        self.assertFalse(self.send_mail.called)

    def test_issuing_the_next_invoice_does_not_reset_the_reminders(self):
        self.make_invoice(self.sub, days_overdue=2)
        self._run()
        self.assertEqual(self.inst.dunning_level, 1)
        self.sub.recurring_next_date = self.today.replace(year=self.today.year + 1)
        self.assertEqual(self.inst.dunning_level, 1, 'moving the renewal date must not clear the reminders')

    def test_a_paid_invoice_is_not_overdue(self):
        invoice = self.make_invoice(self.sub, days_overdue=9)
        invoice.payment_state = 'paid'
        self._run()
        self.assertEqual((self.inst.dunning_level, self.inst.state), (0, 'ready'))

    def test_a_closed_subscription_is_left_to_the_closing_control(self):
        self.make_invoice(self.sub, days_overdue=9)
        self.sub.write({'stage_id': self.env.ref(STAGE_CLOSED).id})
        self.inst.write({'state': 'ready', 'closed_date': False})
        self.send_mail.reset_mock()
        self._run()
        self.assertEqual(self.inst.dunning_level, 0)

    def test_one_failing_environment_does_not_stop_the_others(self):
        other = self.make_instance(self.sub, 'acme-mora-2')
        self.make_invoice(self.sub, days_overdue=5)
        real = self.stop.side_effect

        def flaky(rec):
            if rec.tenant_id == 'acme-mora':
                raise RuntimeError('portal down')
            return real(rec)

        self.stop.side_effect = flaky
        self._run()
        self.assertEqual(other.state, 'suspended')


@tagged('post_install', '-at_install', 'saas_lifecycle')
class TestReactivationOnPayment(LifecycleFixtures, TransactionCase):
    """Paying the overdue renewal invoice (linked by subscription, not by sale order) switches the system on."""

    def setUp(self):
        """Create a subscription whose only environment was suspended for non-payment."""
        super().setUp()
        self.setup_lifecycle()
        self.sub = self.make_subscription()
        self.inst = self.make_instance(self.sub, 'acme-mora', state='suspended', dunning_level=3)
        self.invoice = self.make_invoice(self.sub, days_overdue=6)

    def _pay(self, invoice):
        """Mark an invoice as paid the way the accounting does when a payment is reconciled."""
        invoice.write({'payment_state': 'paid'})

    def test_paying_switches_the_environment_back_on_and_confirms(self):
        self._pay(self.invoice)
        self.assertEqual(self.inst.state, 'ready')
        self.assertEqual(self.inst.dunning_level, 0)
        self.assertFalse(self.inst.dunning_last_sent)
        self.assertIn(REACTIVATED, self.mailed_templates())

    def test_the_environment_stays_off_while_another_invoice_is_overdue(self):
        self.make_invoice(self.sub, days_overdue=2)
        self._pay(self.invoice)
        self.assertEqual(self.inst.state, 'suspended')
        self.assertEqual(self.resume.call_count, 0)

    def test_a_closed_subscription_is_never_reactivated_by_a_late_payment(self):
        self.sub.write({'stage_id': self.env.ref(STAGE_CLOSED).id})
        self.inst.write({'state': 'suspended', 'dunning_level': 3})
        self._pay(self.invoice)
        self.assertEqual(self.inst.state, 'suspended')

    def test_an_environment_suspended_by_hand_is_not_switched_on(self):
        manual = self.make_instance(self.sub, 'acme-manual', state='suspended', dunning_level=0)
        self._pay(self.invoice)
        self.assertEqual(manual.state, 'suspended')
        self.assertEqual(self.inst.state, 'ready')

    def test_paying_before_the_suspension_only_clears_the_reminders(self):
        early = self.make_instance(self.sub, 'acme-early', state='ready', dunning_level=2)
        self._pay(self.invoice)
        self.assertEqual(early.dunning_level, 0)
        self.assertEqual(self.mailed_templates().count(REACTIVATED), 1, 'only the suspended one is announced')
