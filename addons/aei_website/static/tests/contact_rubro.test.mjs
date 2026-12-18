/**
 * Executable Node.js tests for the /contactus "Otro" rubro toggle (HU-08).
 * Run with: node --test addons/aei_website/static/tests/contact_rubro.test.mjs
 */
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const SCRIPT_PATH = path.resolve("addons/aei_website/static/src/js/contact_rubro.js");

function loadWidget(initialRubro = "") {
    const source = fs.readFileSync(SCRIPT_PATH, "utf8");
    const body = source
        .replace(/\/\*\* @odoo-module \*\*\//g, "")
        .replace(/^import\s+publicWidget\s+from\s+["'][^"']+["'];?\s*$/m, "");

    const registry = {};
    const publicWidget = {
        registry,
        Widget: {
            extend(proto) {
                return proto;
            },
        },
    };
    const sandbox = { publicWidget };
    vm.runInNewContext(body, sandbox, { filename: SCRIPT_PATH });

    let focused = false;
    const select = { value: initialRubro };
    const input = {
        value: "",
        required: false,
        focus() {
            focused = true;
        },
    };
    const wrap = { hidden: true };
    const form = {
        querySelector(selector) {
            if (selector === 'select[name="rubro"]') return select;
            if (selector === "[data-aei-rubro-other-wrap]") return wrap;
            if (selector === 'input[name="rubro_other"]') return input;
            return null;
        },
    };

    const instance = Object.create(registry.AeiContactRubro);
    instance.el = form;
    instance._super = () => {};
    instance.start();
    return { instance, select, wrap, input, wasFocused: () => focused };
}

test("contact_rubro: selecting 'other' shows, requires, and focuses rubro_other", () => {
    const { instance, select, wrap, input, wasFocused } = loadWidget("");
    assert.equal(wrap.hidden, true);
    assert.equal(input.required, false);

    select.value = "other";
    instance._onRubroChange();
    assert.equal(wrap.hidden, false);
    assert.equal(input.required, true);
    assert.equal(wasFocused(), true);
});

test("contact_rubro: switching back to a standard rubro hides, unrequires, and clears value", () => {
    const { instance, select, wrap, input } = loadWidget("other");
    assert.equal(wrap.hidden, false);
    assert.equal(input.required, true);

    input.value = "Gastronomía";
    select.value = "commerce";
    instance._onRubroChange();
    assert.equal(wrap.hidden, true);
    assert.equal(input.required, false);
    assert.equal(input.value, "");
});
