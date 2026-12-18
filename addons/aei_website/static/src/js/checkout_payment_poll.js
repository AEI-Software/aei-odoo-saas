/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";

// The server's interval is multiplied as the wait goes on: x1 at first, x2 after 1 minute, x4 after 5.
const SLOW_AFTER_MS = 60 * 1000;
const SLOWER_AFTER_MS = 5 * 60 * 1000;

/**
 * Step 3 of /checkout: asks the server for the QR payment state and, once the bank
 * confirms the payment, opens the success step.
 *
 * It spaces its requests out as time passes, pauses while the tab is hidden and stops
 * when the QR's waiting time ends, offering a new QR instead of polling forever.
 * The status route, the success URL, the signed token and the deadline come from data
 * attributes rendered by the server, so nothing here depends on the environment.
 */
publicWidget.registry.AeiCheckoutQrPoll = publicWidget.Widget.extend({
    selector: "[data-aei-qr-poll]",

    start() {
        const data = this.el.dataset;
        this._reference = data.aeiReference;
        this._accessToken = data.aeiAccessToken;
        this._statusUrl = data.aeiStatusUrl;
        this._doneUrl = data.aeiDoneUrl;
        this._baseInterval = parseInt(data.aeiPollInterval, 10);
        const secondsLeft = parseInt(data.aeiExpiresIn, 10);
        this._startedAt = Date.now();
        this._deadline = this._startedAt + Math.max(secondsLeft || 0, 0) * 1000;
        this._finished = false;
        this._onVisibility = () => this._handleVisibility();
        document.addEventListener("visibilitychange", this._onVisibility);
        const ready = this._reference && this._accessToken
            && this._isLocalPath(this._statusUrl) && this._isLocalPath(this._doneUrl);
        if (ready && this._baseInterval > 0) {
            this._schedule();
        }
        return this._super(...arguments);
    },

    destroy() {
        clearTimeout(this._timer);
        document.removeEventListener("visibilitychange", this._onVisibility);
        this._super(...arguments);
    },

    /** Delay before the next check: the server's interval, stretched the longer we have waited. */
    _nextInterval() {
        const waited = Date.now() - this._startedAt;
        if (waited > SLOWER_AFTER_MS) {
            return this._baseInterval * 4;
        }
        return this._baseInterval * (waited > SLOW_AFTER_MS ? 2 : 1);
    },

    /** Plan the next check; nothing is planned while the tab is hidden or once the time is up. */
    _schedule() {
        clearTimeout(this._timer);
        if (this._finished || document.visibilityState === "hidden") {
            return;
        }
        if (Date.now() >= this._deadline) {
            this._showExpired();
            return;
        }
        this._timer = setTimeout(() => this._poll(), this._nextInterval());
    },

    /** Pause immediately when hidden; on return, show expired if past deadline or check at once. */
    _handleVisibility() {
        if (document.visibilityState === "hidden") {
            clearTimeout(this._timer);
            return;
        }
        if (document.visibilityState === "visible" && !this._finished && this._reference) {
            clearTimeout(this._timer);
            if (Date.now() >= this._deadline) {
                this._showExpired();
                return;
            }
            this._poll();
        }
    },

    async _poll() {
        let result = {};
        try {
            result = await rpc(this._statusUrl, {
                reference: this._reference,
                access_token: this._accessToken,
            });
        } catch {
            // A network hiccup must not stop the page: the next tick tries again.
        }
        if (result.state === "done") {
            this._finished = true;
            window.location.assign(this._doneUrl);
        } else if (result.message) {
            // The server refused to answer (no access): reloading would loop, so offer a new QR.
            this._showExpired();
        } else if (result.state === "cancel" || result.state === "error") {
            this._finished = true;
            // Reloading renders a fresh QR (new transaction) or the retry message.
            window.location.reload();
        } else {
            this._schedule();
        }
    },

    /** The waiting time ended: stop asking and offer a new QR. */
    _showExpired() {
        this._finished = true;
        const expired = document.querySelector(".aei-qr-expired");
        if (expired) {
            expired.hidden = false;
        }
        this.el.hidden = true;
    },

    /** Only same-site paths are followed, never absolute, protocol-relative (//) or backslash (/\) URLs. */
    _isLocalPath(url) {
        return typeof url === "string" && url.startsWith("/") && !url.startsWith("//") && !url.startsWith("/\\");
    },
});
