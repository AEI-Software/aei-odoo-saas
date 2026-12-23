# -*- coding: utf-8 -*-
# Manifest for the standalone AEI Software white-label backend theme (Light SaaS).
{
    'name': 'AEI Software — Backend Theme',
    'version': '18.0.1.0.0',
    'category': 'Themes/Backend',
    'summary': 'Tema visual AEI Light SaaS y marca blanca completa para el panel ERP',
    'description': (
        'Rediseña el panel interno con sidebar blanco, barra superior limpia, '
        'tipografías locales y marca blanca AEI Software.'
    ),
    'author': 'AEI Software',
    'website': 'https://www.aeisoftware.com',
    'license': 'LGPL-3',
    'depends': [
        'web',
        'mail',
        'muk_web_appsbar',
        'muk_web_chatter',
        'muk_web_dialog',
    ],
    'excludes': [
        'web_enterprise',
    ],
    'data': [
        'views/web_layout_branding.xml',
    ],
    'assets': {
        'web._assets_primary_variables': [
            (
                'append',
                'aei_backend_theme/static/src/scss/aei_primary_variables.scss',
            ),
        ],
        'web.assets_backend': [
            'aei_backend_theme/static/src/scss/aei_fonts.scss',
            'aei_backend_theme/static/src/scss/aei_tokens.scss',
            'aei_backend_theme/static/src/scss/shell/aei_navbar.scss',
            'aei_backend_theme/static/src/scss/shell/aei_sidebar.scss',
            'aei_backend_theme/static/src/scss/components/aei_cards_kanban.scss',
            'aei_backend_theme/static/src/scss/components/aei_forms_inputs.scss',
            'aei_backend_theme/static/src/scss/components/aei_lists_badges.scss',
            'aei_backend_theme/static/src/scss/components/aei_modals_dropdowns.scss',
            'aei_backend_theme/static/src/scss/components/aei_responsive.scss',
            'aei_backend_theme/static/src/webclient/branding/aei_webclient_branding.js',
            'aei_backend_theme/static/src/webclient/sidebar/aei_appsbar.js',
            'aei_backend_theme/static/src/webclient/sidebar/aei_appsbar.xml',
        ],
    },
    'post_init_hook': '_post_init_hook',
    'installable': True,
    'application': False,
    'auto_install': False,
}
