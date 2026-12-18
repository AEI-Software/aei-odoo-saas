/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

// Show and require the custom rubro input on /contactus only when "Otro" is selected.
publicWidget.registry.AeiContactRubro = publicWidget.Widget.extend({
    selector: "#contactus_form",
    events: {
        'change select[name="rubro"]': "_onRubroChange",
    },

    start() {
        this._syncRubroOther(false);
        return this._super(...arguments);
    },

    _onRubroChange() {
        this._syncRubroOther(true);
    },

    _syncRubroOther(focusOnOpen) {
        const select = this.el.querySelector('select[name="rubro"]');
        const wrap = this.el.querySelector("[data-aei-rubro-other-wrap]");
        const input = this.el.querySelector('input[name="rubro_other"]');
        if (!select || !wrap || !input) {
            return;
        }
        const isOther = select.value === "other";
        wrap.hidden = !isOther;
        input.required = isOther;
        if (isOther && focusOnOpen) {
            input.focus();
        } else if (!isOther) {
            input.value = "";
        }
    },
});
