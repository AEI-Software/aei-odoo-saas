/**
 * HU-11B executable tests for addons/payment_qr_ganadero/static/src/js/qr_ganadero_form.js.
 * Runs the real frontend script in Node's built-in test runner (no external packages).
 */
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import vm from "node:vm";

const JS_PATH = path.resolve(
    import.meta.dirname,
    "../src/js/qr_ganadero_form.js",
);

function loadDisplayScript({
    landing = "/payment/status",
    visibility = "visible",
    fetchReplies = [],
} = {}) {
    const source = fs
        .readFileSync(JS_PATH, "utf8")
        .replace(/^\s*import\s+.*?;?\s*$/gm, "");

    const elements = {
        qr_ganadero_reference: { value: "S00123" },
        qr_ganadero_status_url: { value: "/payment/qr_ganadero/status" },
        qr_ganadero_landing: { value: landing },
        qr_ganadero_access_token: { value: "signed-tok" },
        qr_ganadero_status_msg: {
            children: [],
            replaceChildren() {
                this.children = [];
            },
            appendChild(child) {
                this.children.push(child);
            },
        },
    };
    const fetchCalls = [];
    const intervals = new Map();
    const timeouts = [];
    let nextIntervalId = 1;
    const window = { location: { href: "" } };
    const document = {
        readyState: "complete",
        visibilityState: visibility,
        getElementById(id) {
            return elements[id] || null;
        },
        createElement(tag) {
            return { tag, className: "", textContent: "" };
        },
        addEventListener() {},
    };
    const browser = {
        setTimeout(fn, delay) {
            timeouts.push({ fn, delay });
        },
    };
    async function fetchStub(url, opts) {
        fetchCalls.push({ url, body: JSON.parse(opts.body) });
        const result = fetchReplies.length ? fetchReplies.shift() : { state: "pending" };
        return {
            async json() {
                return { result };
            },
        };
    }

    const ctx = vm.createContext({
        browser,
        document,
        window,
        fetch: fetchStub,
        setInterval(fn, ms) {
            const id = nextIntervalId++;
            intervals.set(id, { fn, ms });
            return id;
        },
        clearInterval(id) {
            intervals.delete(id);
        },
    });
    vm.runInContext(`${source}\nthis.__safeLocalPath = safeLocalPath;`, ctx, {
        filename: "qr_ganadero_form.js",
    });

    return {
        safeLocalPath: ctx.__safeLocalPath,
        document,
        window,
        fetchCalls,
        intervals,
        timeouts,
        async tick() {
            for (const entry of [...intervals.values()]) {
                await entry.fn();
            }
        },
    };
}

test("B6: safeLocalPath accepts local paths and falls back on external, // or /\\ URLs", () => {
    const env = loadDisplayScript();
    assert.equal(env.safeLocalPath("/payment/status", "/fallback"), "/payment/status");
    assert.equal(env.safeLocalPath("/checkout?step=done", "/fallback"), "/checkout?step=done");
    for (const bad of ["https://evil.test", "http://evil.test", "//evil.test", "/\\evil.test", "javascript:alert(1)", "", null]) {
        assert.equal(env.safeLocalPath(bad, "/payment/status"), "/payment/status", String(bad));
    }
});

test("B7: native display polling skips ticks while the tab is hidden", async () => {
    const env = loadDisplayScript({ visibility: "hidden", fetchReplies: [{ state: "pending" }] });
    await env.tick();
    await env.tick();
    await env.tick();
    assert.equal(env.fetchCalls.length, 0, "Hidden tab must not fire status requests");

    env.document.visibilityState = "visible";
    await env.tick();
    assert.equal(env.fetchCalls.length, 1);
    assert.equal(env.fetchCalls[0].body.params.access_token, "signed-tok");
});

test("B6: done redirect ignores an external landing route and uses the local fallback", async () => {
    const env = loadDisplayScript({
        landing: "//evil.test/phish",
        fetchReplies: [{ state: "done" }],
    });
    await env.tick();
    assert.equal(env.intervals.size, 0);
    assert.equal(env.timeouts.length, 1);
    env.timeouts[0].fn();
    assert.equal(env.window.location.href, "/payment/status");
});
