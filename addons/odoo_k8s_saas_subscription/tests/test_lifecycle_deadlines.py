# -*- coding: utf-8 -*-
"""HU-15: the e-mails, the terms and the code tell the customer the same deadlines."""

from lxml import html

from odoo.tests import TransactionCase, tagged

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
