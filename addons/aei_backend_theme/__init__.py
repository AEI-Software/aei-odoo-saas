# -*- coding: utf-8 -*-
"""AEI Software standalone backend theme module initialization and install hook."""

from . import models


def _post_init_hook(env):
    """Apply initial AEI backend branding (rename system assistant and assign avatar)."""
    env['res.company'].aei_apply_backend_branding()
