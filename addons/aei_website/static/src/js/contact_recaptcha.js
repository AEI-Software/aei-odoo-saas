/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { ReCaptcha } from "@google_recaptcha/js/recaptcha";

// Attach Google reCAPTCHA v3 token to the AEI /contactus form when a site key is configured.
publicWidget.registry.AeiContactCaptcha = publicWidget.Widget.extend({
    selector: "#contactus_form",
    events: {
        submit: "_onSubmit",
    },

    init() {
        this._super(...arguments);
        this._recaptcha = new ReCaptcha();
        this._submitting = false;
    },

    async willStart() {
        return this._recaptcha.loadLibs();
    },

    _onSubmit(ev) {
        if (!this._recaptcha._publicKey || this._submitting) {
            return;
        }
        const existing = this.el.querySelector('input[name="recaptcha_token_response"]');
        if (existing && existing.value) {
            return;
        }
        ev.preventDefault();
        this._submitting = true;
        this._recaptcha.getToken("contactus").then((tokenCaptcha) => {
            const token = tokenCaptcha && tokenCaptcha.token ? tokenCaptcha.token : "";
            let hidden = this.el.querySelector('input[name="recaptcha_token_response"]');
            if (!hidden) {
                hidden = document.createElement("input");
                hidden.type = "hidden";
                hidden.name = "recaptcha_token_response";
                this.el.appendChild(hidden);
            }
            hidden.value = token;
            this.el.submit();
        });
    },
});
