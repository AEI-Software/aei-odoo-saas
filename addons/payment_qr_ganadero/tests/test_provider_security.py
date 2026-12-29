# -*- coding: utf-8 -*-
"""HU-16: Banco Ganadero secret fields and test-mode lock when simulation is disabled."""

import os
from unittest.mock import patch

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

from .provider_fixtures import GanaderoProviderMixin

SECRET_FIELDS = (
    'qr_ganadero_api_key',
    'qr_ganadero_username',
    'qr_ganadero_password',
    'qr_ganadero_token_cache',
    'qr_ganadero_token_expires',
    'qr_ganadero_bank_user',
    'qr_ganadero_bank_password',
    'qr_ganadero_inbound_jwt_secret',
)


@tagged('post_install', '-at_install', 'bank_sim')
class TestProviderSecurity(GanaderoProviderMixin, TransactionCase):
    """Verify field restrictions and environment lock on payment.provider."""

    def setUp(self):
        """Create a non-admin internal user and configure the provider."""
        super().setUp()
        self.internal_user = new_test_user(
            self.env, login='ganadero_internal_hu16', groups='base.group_user',
        )
        self.provider = self._configure_provider(state='disabled')

    def test_internal_user_cannot_read_bank_secret_fields(self):
        """A base.group_user cannot read any of the 8 Banco Ganadero secret/cache fields."""
        provider = self.provider.with_user(self.internal_user)
        for field_name in SECRET_FIELDS:
            with self.assertRaises(AccessError, msg=f'{field_name} must require group_system'):
                provider.read([field_name])

    def test_cannot_switch_provider_to_test_when_simulation_disabled(self):
        """Switching qr_ganadero to state='test' raises ValidationError when AEI_BANK_SIMULATION=0."""
        with patch.dict(os.environ, {'AEI_BANK_SIMULATION': '0'}):
            with self.assertRaises(ValidationError):
                self.provider.write({'state': 'test'})

    def test_cannot_create_provider_in_test_when_simulation_disabled(self):
        """Creating a qr_ganadero provider in state='test' fails when AEI_BANK_SIMULATION=0."""
        with patch.dict(os.environ, {'AEI_BANK_SIMULATION': '0'}):
            with self.assertRaises(ValidationError):
                self.env['payment.provider'].create({
                    'name': 'QR Ganadero Locked',
                    'code': 'qr_ganadero',
                    'state': 'test',
                })


@tagged('post_install', '-at_install', 'bank_sim')
class TestStatusPollingSimulationLock(GanaderoProviderMixin, HttpCase):
    """The status endpoint never advertises demo mode when simulation is disabled."""

    def test_status_polling_sets_is_demo_false_when_simulation_disabled(self):
        """With AEI_BANK_SIMULATION=0, /payment/qr_ganadero/status returns is_demo=False."""
        provider = self._configure_provider(state='test')
        tx = self._create_pending_tx(provider, 'HU16-SIM-LOCK-1', qr_id='QRSIM0000000099')
        with patch.dict(os.environ, {'AEI_BANK_SIMULATION': '0'}):
            result = self.make_jsonrpc_request('/payment/qr_ganadero/status', self._route_params(tx))
        self.assertFalse(result.get('is_demo'))
