from . import controllers
from . import models
from .tools.system_mail_branding import apply_system_mail_branding


def post_init_hook(env):
    """Give the stock system e-mails the AEI identity on a fresh install (HU-19)."""
    apply_system_mail_branding(env)
