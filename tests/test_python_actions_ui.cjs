'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {EventEmitter} = require('node:events');
const {PassThrough} = require('node:stream');
const Module = require('node:module');

let inputs = [], picks = [], confirmations = [], calls = [], errors = [];
const registered = {};
const output = {appendLine() {}, show() {}, dispose() {}};
const vscode = {
  workspace: {isTrusted: true, workspaceFolders: []},
  window: {
    createOutputChannel: () => output,
    registerTreeDataProvider: () => ({dispose(){}}),
    showInputBox: async () => inputs.shift(),
    showQuickPick: async () => picks.shift(),
    showWarningMessage: async () => confirmations.shift(),
    showInformationMessage: async () => undefined,
    showErrorMessage: async msg => { errors.push(msg); },
    withProgress: async (_opts, fn) => fn(),
  },
  ProgressLocation: {Notification: 1},
  commands: {registerCommand: (id, fn) => {registered[id] = fn; return {dispose(){}};}, executeCommand(){}},
  TreeItem: class {}, TreeItemCollapsibleState: {Expanded: 1}, ThemeIcon: class {},
};
function fakeSpawn(file, args, options) {
  const child = new EventEmitter(); child.stdout = new PassThrough(); child.stderr = new PassThrough();
  const snapshot = {file, args, options};
  if (args[0] === '--config') {
    snapshot.config = fs.readFileSync(args[1], 'utf8');
    snapshot.configPath = args[1];
  }
  calls.push(snapshot);
  process.nextTick(() => {child.stdout.end(); child.stderr.end(); child.emit('close', 0);});
  return child;
}
const original = Module._load;
Module._load = function(request, parent, isMain) {
  if (request === 'vscode') return vscode;
  if (request === 'child_process') return {spawn: fakeSpawn};
  return original.call(this, request, parent, isMain);
};
const extension = require('../python-dev-extension/extension');
Module._load = original;
extension.activate({subscriptions: []});

test('Pulp creation cancels without sending anything', async () => {
  inputs = ['http://pulp.devforge.test', 'projet-demo', 'projet-demo', 'utilisateur', 'secret-test'];
  picks = [{create: true}]; confirmations = [undefined]; calls = [];
  await registered['devforge.pulpCreate']();
  assert.equal(calls.length, 0);
});
test('Pulp creation uses private temporary configuration and cleans it', async () => {
  inputs = ['http://pulp.devforge.test', 'projet-demo', 'projet-demo', 'utilisateur', 'secret-test'];
  picks = [{create: true}]; confirmations = ['Créer']; calls = [];
  await registered['devforge.pulpCreate']();
  assert.equal(calls.length, 2);
  assert.match(calls[0].config, /secret-test/);
  assert.equal(calls[0].args.some(a => a.includes('secret-test')), false);
  assert.equal(fs.existsSync(calls[0].configPath), false);
  assert.deepEqual(calls[1].args.slice(-1), ['--allow-uploads']);
});
test('publication is not sent until explicitly confirmed', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'df-action-test-'));
  try {
    fs.writeFileSync(path.join(dir, 'pyproject.toml'), '[project]\n');
    fs.writeFileSync(path.join(dir, 'uv.lock'), 'test');
    fs.mkdirSync(path.join(dir, 'dist')); fs.writeFileSync(path.join(dir, 'dist', 'demo.whl'), 'test');
    vscode.workspace.workspaceFolders = [{name: 'demo', uri: {scheme: 'file', fsPath: dir}}];
    inputs = ['http://pulp.devforge.test', 'demo', 'utilisateur', 'secret-test'];
    picks = [[{label: 'demo.whl'}]]; confirmations = [undefined]; calls = [];
    await registered['devforge.pulpPublish'](); assert.equal(calls.length, 0);
    inputs = ['http://pulp.devforge.test', 'demo', 'utilisateur', 'secret-test'];
    picks = [[{label: 'demo.whl'}]]; confirmations = ['Publier'];
    await registered['devforge.pulpPublish']();
    assert.equal(calls.length, 1);
    assert.equal(calls[0].options.env.TWINE_PASSWORD, 'secret-test');
    assert.equal(calls[0].args.some(a => a.includes('secret-test')), false);
    assert.equal(calls[0].options.shell, false);
    assert.ok(calls[0].args.includes('http://pulp.devforge.test/pypi/demo/simple/'));
    assert.deepEqual(errors, []);
  } finally { fs.rmSync(dir, {recursive: true, force: true}); }
});

test('ajouter une dépendance demande confirmation et ne passe jamais par un shell', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'df-dep-test-'));
  try {
    fs.writeFileSync(path.join(dir, 'pyproject.toml'), '[project]\n');
    fs.writeFileSync(path.join(dir, 'uv.lock'), 'test');
    vscode.workspace.workspaceFolders = [{name: 'demo', uri: {scheme: 'file', fsPath: dir}}];
    inputs = ['requests']; picks = [{label: 'Application', dev: false}]; confirmations = [undefined]; calls = [];
    await registered['devforge.addDependency'](); assert.equal(calls.length, 0);
    inputs = ['requests']; picks = [{label: 'Développement', dev: true}]; confirmations = ['Ajouter'];
    await registered['devforge.addDependency']();
    assert.deepEqual(calls[0].args, ['add', '--dev', 'requests']);
    assert.equal(calls[0].options.shell, false);
  } finally { fs.rmSync(dir, {recursive: true, force: true}); }
});
