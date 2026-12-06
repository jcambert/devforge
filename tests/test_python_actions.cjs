'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const Module = require('node:module');
const original = Module._load;
Module._load = function(request, parent, isMain) { return request === 'vscode' ? {} : original.call(this, request, parent, isMain); };
const {validBase, redact, withConfig} = require('../python-dev-extension/extension');
Module._load = original;

test('Pulp server URL rejects credentials and paths', () => {
  assert.equal(validBase('http://pulp.devforge.test'), true);
  assert.equal(validBase('https://pulp.example.test/'), true);
  for (const url of ['file:///tmp/x', 'http://user:secret@example.test', 'http://host/path', 'http://host/?token=x']) assert.equal(validBase(url), false);
});
test('redacts clear and escaped secrets', () => {
  assert.equal(redact('mdp=a/b et a%2Fb', ['a/b']), 'mdp=[masqué] et [masqué]');
});
test('temporary Pulp configuration is private and removed on failure', async () => {
  let file;
  await assert.rejects(withConfig('http://pulp.devforge.test', {username: 'tester', password: 'mot-de-passe-de-test'}, async p => {
    file = p;
    assert.match(fs.readFileSync(p, 'utf8'), /mot-de-passe-de-test/);
    if (process.platform !== 'win32') assert.equal(fs.statSync(p).mode & 0o777, 0o600);
    throw new Error('test');
  }), /test/);
  assert.equal(fs.existsSync(file), false);
});
