/** @odoo-module **/
/* White-label patches for WebClient title and user menu items (no external Odoo links). */

import { registry } from "@web/core/registry";
import { patch } from "@web/core/utils/patch";
import { WebClient } from "@web/webclient/webclient";

const REMOVED_USER_MENU_ITEMS = ["documentation", "support", "odoo_account"];

const userMenuRegistry = registry.category("user_menuitems");
for (const itemKey of REMOVED_USER_MENU_ITEMS) {
    if (userMenuRegistry.contains(itemKey)) {
        userMenuRegistry.remove(itemKey);
    }
}

patch(WebClient.prototype, {
    setup() {
        super.setup();
        this.title.setParts({ zopenerp: "AEI Software" });
    },
});
