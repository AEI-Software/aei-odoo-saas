"""HU-15: the public terms state the same overdue-payment deadlines the system applies."""
from odoo.tests import HttpCase, tagged

from odoo.addons.odoo_k8s_saas_subscription.models.subscription.dunning import (
    FINAL_WARNING_DAY, FIRST_REMINDER_DAY, RETENTION_DAYS, SUSPENSION_DAY,
)


@tagged("post_install", "-at_install")
class TestTermsDeadlines(HttpCase):
    """Clause 4 of /terms is built from the same numbers as the reminders and the suspension."""

    def test_the_terms_clause_names_every_deadline(self):
        """The reminders, the suspension and the data retention appear with their exact days."""
        response = self.url_open("/terms")
        self.assertEqual(response.status_code, 200)
        text = " ".join(response.text.split())
        for expected in (
            "día +%d" % FIRST_REMINDER_DAY,
            "día +%d" % FINAL_WARNING_DAY,
            "día +%d" % SUSPENSION_DAY,
            "durante %d días" % RETENTION_DAYS,
            "se reactiva automáticamente",
        ):
            self.assertIn(expected, text)
