# -*- coding: utf-8 -*-
"""HU-15: the e-mails, the terms and the code tell the customer the same deadlines."""

import secrets
from datetime import timedelta

from lxml import html

from odoo import fields
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

from odoo.addons.odoo_k8s_saas_subscription.models.subscription.dunning import (
    FINAL_WARNING_DAY, FIRST_REMINDER_DAY, RETENTION_DAYS, SUSPENSION_DAY,
)

LEVEL1 = 'odoo_k8s_saas_subscription.email_template_dunning_level1'
LEVEL2 = 'odoo_k8s_saas_subscription.email_template_dunning_level2'
LEVEL3 = 'odoo_k8s_saas_subscription.email_template_dunning_level3'
RENEWAL = 'odoo_k8s_saas_subscription.email_template_renewal_invoice'
REACTIVATED = 'odoo_k8s_saas_subscription.email_template_saas_reactivated'
PLANS = (
    'odoo_k8s_saas_subscription.subscription_template_saas_starter',
    'odoo_k8s_saas_subscription.subscription_template_saas_pro',
    'odoo_k8s_saas_subscription.subscription_template_saas_enterprise',
)


def text_of(xmlid, env):
    """Return the subject and the visible body of a mail template as one string."""
    template = env.ref(xmlid)
    body = html.fragment_fromstring(str(template.body_html or '<p/>'), create_parent='div').text_content()
    return ' '.join((template.subject + ' ' + body).split())


@tagged('post_install', '-at_install', 'saas_lifecycle')
class TestDeadlinesAreConsistent(TransactionCase):
    """The numbers come from the code constants, so a change there fails these tests."""

    def test_the_deadlines_are_the_agreed_ones(self):
        self.assertEqual((FIRST_REMINDER_DAY, FINAL_WARNING_DAY, SUSPENSION_DAY, RETENTION_DAYS), (1, 3, 5, 7))

    def test_the_first_reminder_says_how_many_days_are_left(self):
        left = SUSPENSION_DAY - FIRST_REMINDER_DAY
        self.assertIn('próximos %d días' % left, text_of(LEVEL1, self.env))

    def test_the_final_warning_says_when_the_suspension_happens(self):
        left = SUSPENSION_DAY - FINAL_WARNING_DAY
        self.assertIn('suspendida en %d días' % left, text_of(LEVEL2, self.env))

    def test_the_suspension_notice_states_the_day_and_the_retention(self):
        text = text_of(LEVEL3, self.env)
        self.assertIn('más de %d días' % SUSPENSION_DAY, text)
        self.assertIn('%d días adicionales' % RETENTION_DAYS, text)

    def test_the_renewal_invoice_gives_the_same_calendar_days(self):
        self.assertIn('%d días calendario' % SUSPENSION_DAY, text_of(RENEWAL, self.env))

    def test_the_reactivation_notice_exists_and_never_names_odoo(self):
        text = text_of(REACTIVATED, self.env)
        self.assertIn('reactivado', text)
        self.assertNotIn('odoo', text.lower())

    def test_the_plan_terms_state_the_same_days(self):
        for xmlid in PLANS:
            terms = self.env.ref(xmlid).description
            self.assertIn('recordatorios al día +%d y +%d' % (FIRST_REMINDER_DAY, FINAL_WARNING_DAY), terms)
            self.assertIn('suspensión del servicio al día +%d' % SUSPENSION_DAY, terms)
            self.assertIn('se conservan %d días' % RETENTION_DAYS, terms)

    def test_extra_user_billing_cron_is_disabled_in_v1(self):
        """Extra-user billing is out of v1.0 scope; its cron stays inactive while core crons stay on."""
        extra_cron = self.env.ref('odoo_k8s_saas_subscription.ir_cron_update_extra_user_line')
        self.assertFalse(extra_cron.active)
        for xmlid in (
            'odoo_k8s_saas_subscription.ir_cron_suspend_overdue_instances',
            'odoo_k8s_saas_subscription.ir_cron_sync_closed_subscriptions',
            'odoo_k8s_saas_subscription.ir_cron_sync_user_count',
        ):
            self.assertTrue(self.env.ref(xmlid).active, xmlid)


@tagged('post_install', '-at_install', 'saas_lifecycle')
class TestCancelModalWording(HttpCase):
    """The portal cancel confirmation modal explains cancel-at-period-end, never immediate cutoff."""

    def setUp(self):
        """Create a portal customer with an active subscription paid into the future."""
        super().setUp()
        secret = secrets.token_urlsafe(12)
        self.user = new_test_user(
            self.env, login='cancel_modal_buyer', password=secret,
            name='Carlos Cancelacion', groups='base.group_portal',
        )
        template = self.env.ref('odoo_k8s_saas_subscription.subscription_template_saas_starter')
        stage_ip = self.env.ref('subscription_oca.subscription_stage_in_progress')
        self.sub = self.env['sale.subscription'].sudo().create({
            'name': 'SUB-MODAL-TEST',
            'partner_id': self.user.partner_id.id,
            'template_id': template.id,
            'pricelist_id': self.env['product.pricelist'].search([], limit=1).id,
            'date_start': fields.Date.today() - timedelta(days=5),
            'recurring_next_date': fields.Date.today() + timedelta(days=25),
        })
        self.sub.write({'stage_id': stage_ip.id, 'in_progress': True})
        self.authenticate('cancel_modal_buyer', secret)

    def test_cancel_modal_explains_period_end_and_keeps_csrf(self):
        """#cancelModal promises access until period end, states retention days and keeps CSRF."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        response = self.url_open(f'/my/subscriptions/{self.sub.id}')
        self.assertEqual(response.status_code, 200)
        tree = html.fromstring(response.content)
        modals = tree.xpath('//div[@id="cancelModal"]//div[contains(@class, "modal-body")]')
        self.assertTrue(modals, '#cancelModal body missing on subscription detail page')
        text = ' '.join(modals[0].text_content().split()).lower()
        self.assertNotIn('suspendida de inmediato', text)
        self.assertIn('fin del período pagado', text)
        self.assertIn(f'{RETENTION_DAYS} días', text)
        csrf_inputs = tree.xpath(
            '//div[@id="cancelModal"]//form[@method="POST"]//input[@name="csrf_token"]'
        )
        self.assertTrue(csrf_inputs, '#cancelModal POST form must keep csrf_token')
