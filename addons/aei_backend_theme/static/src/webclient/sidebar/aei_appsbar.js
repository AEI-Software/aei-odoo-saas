/** @odoo-module **/
/* Extend MuK AppsBar with AEI top brand header and current company footer metadata. */

import { patch } from "@web/core/utils/patch";
import { AppsBar } from "@muk_web_appsbar/webclient/appsbar/appsbar";

const AEI_LOGO_URL = "/aei_backend_theme/static/src/img/aei-logo.png";
const AEI_MARK_URL = "/aei_backend_theme/static/src/img/aei-favicon.png";

patch(AppsBar.prototype, {
    setup() {
        super.setup();
        this.aeiBrandLogoUrl = this.sidebarImageUrl || AEI_LOGO_URL;
        this.aeiBrandMarkUrl = AEI_MARK_URL;
    },

    get aeiCompanyName() {
        return this.companyService.currentCompany?.name || "AEI Software";
    },
});
