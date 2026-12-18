/**
 * HU-11B executable tests for addons/aei_website/static/src/js/checkout_payment_poll.js.
 * Runs the real Odoo widget source in Node's built-in test runner (no external packages).
 */
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import vm from "node:vm";

const JS_PATH = path.resolve(
    import.meta.dirname,
    "../src/js/checkout_payment_poll.js",
);

function loadPollWidget({ rpcReplies = [], initialNow = 1_000_000, visibility = "visible" } = {}) {
    const source = fs
        .readFileSync(JS_PATH, "utf8")
        .replace(/^\s*import\s+.*?;?\s*$/gm, "");

    let now = initialNow;
    let nextTimerId = 1;
    const timers = new Map();
    const listeners = new Map();
    const rpcCalls = [];
    const nav = { assigned: [], reloads: 0 };
    const expiredEl = { hidden: true };

    const document = {
        visibilityState: visibility,
        addEventListener(name, fn) {
            listeners.set(name, fn);
        },
        removeEventListener(name) {
            listeners.delete(name);
        },
        querySelector(sel) {
            return sel === ".aei-qr-expired" ? expiredEl : null;
        },
    };
    const window = {
        location: {
            assign(url) {
                nav.assigned.push(url);
            },
            reload() {
                nav.reloads += 1;
            },
        },
    };
    const registry = {};
    const publicWidget = {
        registry,
        Widget: {
            extend(proto) {
                return proto;
            },
        },
    };
    async function rpc(url, params) {
        rpcCalls.push({ url, params });
        return rpcReplies.length ? rpcReplies.shift() : { state: "pending" };
    }
    function setTimeoutStub(fn, delay) {
        const id = nextTimerId++;
        timers.set(id, { fn, delay, runAt: now + delay });
        return id;
    }
    function clearTimeoutStub(id) {
        timers.delete(id);
    }
    const DateProxy = class extends Date {
        static now() {
            return now;
        }
    };

    const ctx = vm.createContext({
        publicWidget,
        rpc,
        document,
        window,
        Date: DateProxy,
        setTimeout: setTimeoutStub,
        clearTimeout: clearTimeoutStub,
    });
    vm.runInContext(source, ctx, { filename: "checkout_payment_poll.js" });

    function startWidget(datasetOverrides = {}) {
        const widget = Object.create(registry.AeiCheckoutQrPoll);
        widget._super = () => {};
        widget.el = {
            hidden: false,
            dataset: {
                aeiReference: "S00123-1",
                aeiAccessToken: "signed-tok",
                aeiStatusUrl: "/payment/qr_ganadero/status",
                aeiDoneUrl: "/checkout?plan=starter&step=done",
                aeiPollInterval: "3000",
                aeiExpiresIn: "1800",
                ...datasetOverrides,
            },
        };
        widget.start();
        return widget;
    }

    return {
        startWidget,
        document,
        expiredEl,
        rpcCalls,
        nav,
        timers,
        advance(ms) {
            now += ms;
        },
        setVisibility(state) {
            document.visibilityState = state;
            const fn = listeners.get("visibilitychange");
            if (fn) {
                fn();
            }
        },
        async fireDueTimers() {
            const due = [...timers.entries()].filter(([, t]) => t.runAt <= now);
            for (const [id, t] of due) {
                timers.delete(id);
                await t.fn();
            }
        },
    };
}

test("B3: polling interval stretches x1, x2 after 1 min, and x4 after 5 min", () => {
    const env = loadPollWidget();
    const widget = env.startWidget();
    assert.equal(widget._nextInterval(), 3000);
    env.advance(61_000);
    assert.equal(widget._nextInterval(), 6000);
    env.advance(245_000);
    assert.equal(widget._nextInterval(), 12000);
});

test("B1 & B2: hiding the tab cancels any pending timer immediately; returning polls at once", async () => {
    const env = loadPollWidget({ rpcReplies: [{ state: "pending" }] });
    env.startWidget();
    assert.equal(env.timers.size, 1);

    env.setVisibility("hidden");
    assert.equal(env.timers.size, 0, "Pending timer must be cleared as soon as the tab hides");
    env.advance(30_000);
    await env.fireDueTimers();
    assert.equal(env.rpcCalls.length, 0);

    env.setVisibility("visible");
    await new Promise((resolve) => setImmediate(resolve));
    assert.equal(env.rpcCalls.length, 1);
    assert.equal(env.timers.size, 1);
});

test("B4: returning to a hidden tab after the QR deadline shows expired without polling", async () => {
    const env = loadPollWidget();
    const widget = env.startWidget({ aeiExpiresIn: "60" });
    env.setVisibility("hidden");
    env.advance(65_000);

    env.setVisibility("visible");
    await Promise.resolve();
    assert.equal(env.rpcCalls.length, 0, "Expired tab must not send an extra RPC on return");
    assert.equal(env.expiredEl.hidden, false);
    assert.equal(widget.el.hidden, true);
});

test("B4: loading Step 3 with an already-expired QR (expiresIn=0) shows expired immediately", () => {
    const env = loadPollWidget();
    const widget = env.startWidget({ aeiExpiresIn: "0" });
    assert.equal(env.timers.size, 0);
    assert.equal(env.rpcCalls.length, 0);
    assert.equal(env.expiredEl.hidden, false);
    assert.equal(widget.el.hidden, true);
});

test("B5: done redirects locally, cancel reloads, and access refusal shows expired cleanly", async () => {
    const doneEnv = loadPollWidget({ rpcReplies: [{ state: "done" }] });
    doneEnv.startWidget();
    doneEnv.advance(3000);
    await doneEnv.fireDueTimers();
    assert.deepEqual(doneEnv.nav.assigned, ["/checkout?plan=starter&step=done"]);

    const cancelEnv = loadPollWidget({ rpcReplies: [{ state: "cancel" }] });
    cancelEnv.startWidget();
    cancelEnv.advance(3000);
    await cancelEnv.fireDueTimers();
    assert.equal(cancelEnv.nav.reloads, 1);

    const refusedEnv = loadPollWidget({ rpcReplies: [{ state: "error", message: "not available" }] });
    refusedEnv.startWidget();
    refusedEnv.advance(3000);
    await refusedEnv.fireDueTimers();
    assert.equal(refusedEnv.expiredEl.hidden, false);
    assert.equal(refusedEnv.nav.reloads, 0);
});

test("B6: _isLocalPath accepts only same-site paths and blocks // and /\\ open redirects", () => {
    const env = loadPollWidget();
    const widget = env.startWidget();
    assert.equal(widget._isLocalPath("/checkout?step=done"), true);
    assert.equal(widget._isLocalPath("/payment/qr_ganadero/status"), true);
    for (const bad of ["https://evil.test", "http://evil.test", "//evil.test", "/\\evil.test", "javascript:alert(1)", ""]) {
        assert.equal(widget._isLocalPath(bad), false, `Expected local path guard to reject: ${bad}`);
    }
});
