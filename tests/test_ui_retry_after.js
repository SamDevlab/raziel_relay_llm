// Offline tests of the actual inline UI script, with a minimal DOM.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function setup(status, retryAfter) {
    const html = fs.readFileSync(path.join(__dirname, '../static/index.html'), 'utf8');
    const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
    function element() {
        return {
            value: '', textContent: '', disabled: false, children: [], style: {},
            classList: { add() {}, remove() {} },
            addEventListener() {}, focus() {},
            appendChild(child) { this.children.push(child); },
        };
    }
    const elements = new Map();
    const document = {
        getElementById(id) {
            if (!elements.has(id)) elements.set(id, element());
            return elements.get(id);
        },
        createElement: element,
    };
    const context = vm.createContext({
        document, window: {}, console,
        fetch: async () => ({
            ok: status === 200, status,
            headers: { get: name => name === 'Retry-After' ? retryAfter : null },
            json: async () => ({ detail: 'Rate limit exceeded' }),
        }),
    });
    vm.runInContext(script, context);
    return { context, document };
}

for (const [header, expected] of [
    ['17', 'Rate limit exceeded. Try again in 17 seconds.'],
    ['1', 'Rate limit exceeded. Try again in 1 second.'],
    ['0', 'Rate limit exceeded. Try again in 0 seconds.'],
    [null, 'Rate limit exceeded. Try again later.'],
    ['invalid', 'Rate limit exceeded. Try again later.'],
]) {
    test('status and chat display 429 retry guidance: ' + header, async () => {
        const { context, document } = setup(429, header);
        await vm.runInContext('loadStatus()', context);
        assert.equal(document.getElementById('statusGrid').textContent, expected);
        document.getElementById('userInput').value = 'test';
        await vm.runInContext('sendMessage()', context);
        const messages = document.getElementById('chatMessages').children;
        assert.equal(messages.at(-1).children[1].textContent, expected);
        assert.equal(document.getElementById('sendButton').disabled, false);
    });
}

test('status still reports unauthorized and ordinary errors', async () => {
    for (const [status, expected] of [
        [401, 'API key required or invalid.'],
        [503, 'Status unavailable (503).'],
    ]) {
        const { context, document } = setup(status, null);
        await vm.runInContext('loadStatus()', context);
        assert.equal(document.getElementById('statusGrid').textContent, expected);
    }
});
