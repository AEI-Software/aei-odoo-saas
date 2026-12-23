# -*- coding: utf-8 -*-
"""HU-15: cancelling keeps the service until the end of the paid period, and closing never breaks."""

from datetime import timedelta

from odoo import fields
from odoo.tests import TransactionCase, tagged

from .lifecycle_fixtures import STAGE_CLOSED, LifecycleFixtures

GRACE_PARAM = 'saas.grace_period_days'
LAST_VALID_PARAM = 'saas.grace_period_days.last_valid'


@tagged('post_install', '-at_install', 'saas_lifecycle')
class TestCancellationAtPeriodEnd(LifecycleFixtures, TransactionCase):
    """The customer paid until the next renewal date: the service runs until then."""

    def setUp(self):
        """Create a running subscription paid for another 20 days."""
        super().setUp()
        self.setup_lifecycle()
        self.sub = self.make_subscription(recurring_next_date=self.today + timedelta(days=20))
        self.inst = self.make_instance(self.sub, 'acme-paid')
        self.closed = self.env.ref(STAGE_CLOSED)

    def test_cancelling_a_paid_period_keeps_the_service_running(self):
        self.sub.action_portal_cancel()
        self.assertTrue(self.sub.cancel_at_period_end)
        self.assertNotEqual(self.sub.stage_id, self.closed)
        self.assertEqual(self.inst.state, 'ready')
        self.assertFalse(self.stop.called)

    def test_no_new_invoice_is_issued_when_the_paid_period_ends(self):
        self.sub.write({'recurring_next_date': self.today, 'cancel_at_period_end': True})
        self.sub._saas_process_renewal()
        self.assertEqual(self.sub.stage_id, self.closed)
        self.assertFalse(self.sub.invoice_ids)

    def test_closing_at_the_end_of_the_period_suspends_and_stamps_every_environment(self):
        self.sub.write({'recurring_next_date': self.today, 'cancel_at_period_end': True})
        self.sub._saas_process_renewal()
        self.assertEqual(self.inst.state, 'suspended')
        self.assertTrue(self.inst.closed_date)

    def test_an_unpaid_period_is_closed_at_once(self):
        self.make_invoice(self.sub, days_overdue=1)
        self.sub.action_portal_cancel()
        self.assertEqual(self.sub.stage_id, self.closed)
        self.assertFalse(self.sub.cancel_at_period_end)

    def test_a_period_that_already_ended_is_closed_at_once(self):
        self.sub.recurring_next_date = self.today
        self.sub.action_portal_cancel()
        self.assertEqual(self.sub.stage_id, self.closed)


@tagged('post_install', '-at_install', 'saas_lifecycle')
class TestClosingSeveralEnvironments(LifecycleFixtures, TransactionCase):
    """Closing works with more than one environment and with ones that are still being prepared."""

    def setUp(self):
        """Create a subscription with two ready environments and one in preparation."""
        super().setUp()
        self.setup_lifecycle()
        self.sub = self.make_subscription()
        self.ready_a = self.make_instance(self.sub, 'acme-a')
        self.ready_b = self.make_instance(self.sub, 'acme-b')
        self.preparing = self.make_instance(self.sub, 'acme-c', state='provisioning')

    def test_closing_stops_each_ready_environment_and_stamps_all_three(self):
        self.sub.write({'stage_id': self.env.ref(STAGE_CLOSED).id})
        self.assertEqual((self.ready_a.state, self.ready_b.state), ('suspended', 'suspended'))
        self.assertEqual(self.preparing.state, 'provisioning')
        for inst in (self.ready_a, self.ready_b, self.preparing):
            self.assertTrue(inst.closed_date, inst.tenant_id)

    def test_the_closing_control_does_not_fail_on_an_environment_in_preparation(self):
        self.sub.write({'stage_id': self.env.ref(STAGE_CLOSED).id})
        self.preparing.closed_date = False
        self.env['sale.subscription']._cron_sync_closed_subscriptions()
        self.assertTrue(self.preparing.closed_date)

    def test_environments_are_deleted_only_after_the_grace_period(self):
        self.sub.write({'stage_id': self.env.ref(STAGE_CLOSED).id})
        old = fields.Datetime.now() - timedelta(days=8)
        self.ready_a.closed_date = old
        self.env['sale.subscription']._cron_sync_closed_subscriptions()
        self.assertEqual(self.ready_a.state, 'pending_delete')
        self.assertEqual(self.ready_b.state, 'suspended')


@tagged('post_install', '-at_install', 'saas_lifecycle')
class TestGracePeriodSetting(LifecycleFixtures, TransactionCase):
    """The grace period is a system parameter that a wrong value cannot break."""

    def setUp(self):
        """Start from a clean parameter."""
        super().setUp()
        self.setup_lifecycle()
        self.params = self.env['ir.config_parameter'].sudo()
        self.params.search([('key', 'in', (GRACE_PARAM, LAST_VALID_PARAM))]).unlink()
        self.Subscription = self.env['sale.subscription']

    def test_the_default_is_seven_days(self):
        self.assertEqual(self.Subscription._saas_grace_days(), 7)

    def test_the_value_can_be_changed_from_odoo(self):
        self.params.set_param(GRACE_PARAM, '10')
        self.assertEqual(self.Subscription._saas_grace_days(), 10)

    def test_a_wrong_value_keeps_the_last_valid_one(self):
        self.params.set_param(GRACE_PARAM, '10')
        self.Subscription._saas_grace_days()
        for wrong in ('abc', '-2', '0', ''):
            self.params.set_param(GRACE_PARAM, wrong)
            self.assertEqual(self.Subscription._saas_grace_days(), 10, wrong)

    def test_a_wrong_value_with_no_history_falls_back_to_seven(self):
        self.params.set_param(GRACE_PARAM, 'abc')
        self.assertEqual(self.Subscription._saas_grace_days(), 7)

    def test_the_closing_control_uses_the_configured_days(self):
        sub = self.make_subscription(stage_id=self.env.ref(STAGE_CLOSED).id, in_progress=False)
        inst = self.make_instance(sub, 'acme-grace', state='suspended',
                                  closed_date=fields.Datetime.now() - timedelta(days=3))
        self.params.set_param(GRACE_PARAM, '10')
        self.Subscription._cron_sync_closed_subscriptions()
        self.assertEqual(inst.state, 'suspended')
        self.params.set_param(GRACE_PARAM, '2')
        self.Subscription._cron_sync_closed_subscriptions()
        self.assertEqual(inst.state, 'pending_delete')
