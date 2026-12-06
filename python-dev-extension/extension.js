'use strict';
const vscode = require('vscode');
const {spawn} = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const PULP = '/opt/devforge/pulp-tools/bin/pulp';
const TWINE = '/opt/devforge/pulp-tools/bin/twine';
const ACTIONS = [
  ['Projet Python', 'Initialiser un projet', 'Crée un projet uv dans le dossier ouvert', 'init', 'new-folder'],
  ['Projet Python', 'Exécuter le fichier ouvert', 'Exécute le fichier Python sélectionné', 'runFile', 'play'],
  ['Projet Python', 'Ajouter une dépendance', 'Ajoute un paquet au projet', 'addDependency', 'add'],
  ['Projet Python', 'Retirer une dépendance', 'Retire un paquet du projet', 'removeDependency', 'remove'],
  ['Projet Python', 'Préparer les dépendances', 'Synchronise les dépendances verrouillées', 'sync', 'cloud-download'],
  ['Projet Python', 'Vérifier le code', 'Contrôle Ruff', 'lint', 'checklist'],
  ['Projet Python', 'Exécuter les tests', 'Lance pytest', 'test', 'beaker'],
  ['Projet Python', 'Vérifier le projet', 'Dépendances, Ruff puis tests', 'verify', 'pass'],
  ['Projet Python', 'Formater le code', 'Modifie les fichiers Python', 'format', 'edit'],
  ['Projet Python', 'Construire le paquet', 'Crée des fichiers dans dist', 'build', 'package'],
  ['Git et documentation', 'Cloner un dépôt', 'Ouvre le clonage Git de l’éditeur', 'clone', 'repo-clone'],
  ['Git et documentation', 'Ouvrir Git', 'Branches, modifications et commits', 'git', 'source-control'],
  ['Git et documentation', 'Ouvrir le guide', 'Instructions et dépannage', 'help', 'book'],
  ['Pulp', 'Vérifier Pulp', 'Vérifie l’état du service', 'pulpStatus', 'pulse'],
  ['Pulp', 'Créer un dépôt et une distribution', 'Demande les noms et confirme la création', 'pulpCreate', 'new-folder'],
  ['Pulp', 'Publier un paquet', 'Sélection et confirmation avant envoi', 'pulpPublish', 'cloud-upload'],
];
let output;
let busy = false;

function redact(value, secrets) {
  let result = String(value);
  for (const secret of secrets.filter(Boolean)) {
    for (const form of [secret, encodeURIComponent(secret)]) result = result.split(form).join('[masqué]');
  }
  return result;
}
function run(file, args, options = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(file, args, {cwd: options.cwd, env: {...process.env, ...(options.env || {})}, stdio: ['ignore', 'pipe', 'pipe'], shell: false});
    let out = '', err = '';
    for (const [stream, sink] of [[child.stdout, 'out'], [child.stderr, 'err']]) {
      stream.on('data', data => {
        const text = data.toString();
        if (sink === 'out') out += text; else err += text;
      });
    }
    child.on('error', reject);
    child.on('close', code => {
      const safe = redact(out + err, options.secrets || []);
      if (options.display !== false && safe.trim()) output.appendLine(safe.trim());
      if (code === 0) resolve({out, err});
      else reject(new Error(`Échec (code ${code}). ${options.display === false ? 'Vérifie le service, le compte et ses droits.' : 'Consulte le panneau DevForge pour les détails.'}`));
    });
  });
}
async function execute(label, action) {
  if (busy) { vscode.window.showWarningMessage('Une action DevForge est déjà en cours.'); return; }
  busy = true;
  output.appendLine(`\n--- ${label} ---`);
  try {
    await vscode.window.withProgress({location: vscode.ProgressLocation.Notification, title: `DevForge : ${label}`}, action);
    output.appendLine('Terminé avec succès.');
    vscode.window.showInformationMessage(`DevForge : ${label} terminé.`, 'Voir les détails').then(v => {if (v) output.show();});
  } catch (e) {
    output.appendLine(`Échec : ${e.message}`);
    vscode.window.showErrorMessage(`DevForge : ${e.message}`, 'Voir les détails').then(v => {if (v) output.show();});
  } finally { busy = false; }
}
async function project(requireProject = true) {
  if (!vscode.workspace.isTrusted) throw new Error('Approuve ce dossier dans l’éditeur seulement si tu lui fais confiance.');
  const folders = vscode.workspace.workspaceFolders || [];
  if (!folders.length) throw new Error('Ouvre d’abord le dossier de ton projet (Fichier → Ouvrir un dossier).');
  let selected = folders[0];
  if (folders.length > 1) {
    const choice = await vscode.window.showQuickPick(folders.map(f => ({label: f.name, description: f.uri.fsPath, folder: f})), {placeHolder: 'Choisis le projet à utiliser'});
    if (!choice) return null;
    selected = choice.folder;
  }
  if (selected.uri.scheme !== 'file') throw new Error('Ouvre un dossier local dans le conteneur de développement.');
  const dir = selected.uri.fsPath;
  if (requireProject) for (const f of ['pyproject.toml', 'uv.lock']) {
    if (!fs.existsSync(path.join(dir, f))) throw new Error(`Le fichier ${f} est absent dans ${dir}. Ouvre la racine du projet et prépare son verrou uv.`);
  }
  return dir;
}
async function initializeProject() {
  const dir = await project(false); if (!dir) return;
  if (fs.existsSync(path.join(dir, 'pyproject.toml'))) throw new Error('Ce dossier contient déjà un pyproject.toml. Ouvre un dossier adapté ou utilise le projet existant.');
  if (await vscode.window.showWarningMessage(`Initialiser un projet Python dans ${dir} ?`, {modal: true, detail: 'uv va créer les fichiers du projet, puis ajouter pytest, pytest-cov et Ruff comme dépendances de développement. Un échec intermédiaire peut laisser ces fichiers en place.'}, 'Initialiser') !== 'Initialiser') return;
  await execute('initialiser le projet', async () => {
    output.appendLine(`Projet : ${dir}`);
    await run('uv', ['init', '--vcs', 'none'], {cwd: dir});
    await run('uv', ['add', '--dev', 'pytest', 'pytest-cov', 'ruff'], {cwd: dir});
  });
}
async function runFile() {
  const dir = await project(); if (!dir) return;
  const editor = vscode.window.activeTextEditor;
  if (!editor || editor.document.uri.scheme !== 'file' || !editor.document.fileName.endsWith('.py')) throw new Error('Ouvre d’abord le fichier Python à exécuter.');
  const filename = editor.document.fileName;
  const relative = path.relative(dir, filename);
  if (!relative || relative.startsWith('..' + path.sep) || relative === '..' || path.isAbsolute(relative)) throw new Error('Le fichier ouvert doit appartenir au projet sélectionné.');
  if (editor.document.isDirty && !(await editor.document.save())) throw new Error('Le fichier doit être enregistré avant exécution.');
  await execute('exécuter le fichier Python', async () => {output.appendLine(`Projet : ${dir} ; fichier : ${relative}`); await run('uv', ['run', '--locked', 'python', relative], {cwd: dir});});
}
async function dependency(change) {
  const dir = await project(); if (!dir) return;
  const kind = await vscode.window.showQuickPick([{label: 'Application', dev: false}, {label: 'Développement', dev: true}], {placeHolder: 'Choisis le groupe de dépendances'}); if (!kind) return;
  const name = await vscode.window.showInputBox({title: change === 'add' ? 'Paquet à ajouter' : 'Paquet à retirer', prompt: 'Nom du paquet seul, par exemple requests. Les versions et sources avancées se configurent dans le projet.', validateInput: v => /^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/.test(v) ? null : 'Saisis un nom de paquet sans espace ni option.'}); if (!name) return;
  const verb = change === 'add' ? 'Ajouter' : 'Retirer';
  if (await vscode.window.showWarningMessage(`${verb} ${name} (${kind.label}) dans ${dir} ?`, {modal: true, detail: 'Cette action modifie pyproject.toml et uv.lock.'}, verb) !== verb) return;
  const args = [change]; if (kind.dev) args.push('--dev'); args.push(name);
  await execute(`${verb.toLowerCase()} la dépendance`, async () => {output.appendLine(`Projet : ${dir} ; paquet : ${name}`); await run('uv', args, {cwd: dir});});
}
async function pythonAction(key) {
  const dir = await project(); if (!dir) return;
  const steps = {
    sync: [['sync', '--locked', '--group', 'dev']],
    lint: [['run', '--locked', 'ruff', 'check', '.']],
    test: [['run', '--locked', 'pytest']],
    format: [['run', '--locked', 'ruff', 'format', '.']],
    build: [['build']],
    verify: [['sync', '--locked', '--group', 'dev'], ['run', '--locked', 'ruff', 'check', '.'], ['run', '--locked', 'pytest']],
  };
  const labels = {sync: 'préparer les dépendances', lint: 'vérifier le code', test: 'exécuter les tests', format: 'formater le code', build: 'construire le paquet', verify: 'vérifier le projet'};
  if (key === 'format' && await vscode.window.showWarningMessage(`Ruff va modifier les fichiers Python dans ${dir}. Continuer ?`, {modal: true}, 'Formater') !== 'Formater') return;
  if (key === 'build' && fs.existsSync(path.join(dir, 'dist')) && await vscode.window.showWarningMessage(`La construction peut remplacer des fichiers existants dans ${path.join(dir, 'dist')}. Continuer ?`, {modal: true}, 'Construire') !== 'Construire') return;
  await execute(labels[key], async () => {
    output.appendLine(`Projet : ${dir}`);
    for (const args of steps[key]) { output.appendLine(`Étape : uv ${args.join(' ')}`); await run('uv', args, {cwd: dir}); }
  });
}
function validBase(text) {
  try { const u = new URL(text); return ['http:', 'https:'].includes(u.protocol) && !u.username && !u.password && u.pathname === '/' && !u.search && !u.hash; } catch { return false; }
}
async function askBase() {
  return vscode.window.showInputBox({title: 'Adresse du serveur Pulp', prompt: 'Adresse de base accessible depuis l’éditeur ; sans identifiants dans l’adresse.', value: 'http://pulp.devforge.test', validateInput: v => validBase(v) ? null : 'Saisis une adresse HTTP ou HTTPS sans chemin, identifiant ni mot de passe.'});
}
async function credentials() {
  const username = await vscode.window.showInputBox({title: 'Compte Pulp', prompt: 'Nom d’utilisateur Pulp autorisé.'}); if (!username) return null;
  const password = await vscode.window.showInputBox({title: 'Mot de passe Pulp', prompt: 'Utilisé uniquement pour cette action.', password: true}); if (!password) return null;
  return {username, password};
}
async function askName(title) {
  return vscode.window.showInputBox({title, prompt: 'Lettres, chiffres, point, tiret ou souligné.', validateInput: v => /^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$/.test(v) ? null : 'Utilise 1 à 80 caractères : lettres, chiffres, point, tiret ou souligné.'});
}
async function withConfig(base, creds, fn) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'devforge-pulp-'));
  const file = path.join(dir, 'cli.toml');
  try {
    let data = `[cli]\nbase_url = ${JSON.stringify(base)}\nverify_ssl = true\n`;
    if (creds) data += `username = ${JSON.stringify(creds.username)}\npassword = ${JSON.stringify(creds.password)}\n`;
    fs.writeFileSync(file, data, {mode: 0o600, flag: 'wx'});
    return await fn(file);
  } finally { fs.rmSync(dir, {recursive: true, force: true}); }
}
async function pulpStatus() {
  const base = await askBase(); if (!base) return;
  await execute('vérifier Pulp', () => withConfig(base, null, async file => {output.appendLine(`Serveur : ${base}`); const home = path.dirname(file); await run(PULP, ['--config', file, 'status'], {env: {HOME: home, XDG_CONFIG_HOME: home, XDG_CACHE_HOME: home}});}));
}
async function pulpCreate() {
  const base = await askBase(); if (!base) return;
  const mode = await vscode.window.showQuickPick([{label: 'Créer le dépôt et la distribution', create: true}, {label: 'Créer une distribution pour un dépôt existant', create: false}], {placeHolder: 'Que veux-tu créer sur Pulp ?'}); if (!mode) return;
  const repository = await askName('Nom du dépôt Pulp'); if (!repository) return;
  const distribution = await askName('Nom et chemin de la distribution Pulp'); if (!distribution) return;
  const creds = await credentials(); if (!creds) return;
  const action = mode.create ? `Créer le dépôt « ${repository} » puis la distribution « ${distribution} »` : `Créer la distribution « ${distribution} » pour le dépôt existant « ${repository} »`;
  if (await vscode.window.showWarningMessage(`${action} sur ${base} ?`, {modal: true, detail: 'Ces opérations créent des objets sur le serveur Pulp. Aucun objet existant ne sera remplacé.'}, 'Créer') !== 'Créer') return;
  await execute('créer les objets Pulp', () => withConfig(base, creds, async file => {
    const home = path.dirname(file);
    const opts = {display: false, secrets: [creds.password, creds.username], env: {HOME: home, XDG_CONFIG_HOME: home, XDG_CACHE_HOME: home}};
    if (mode.create) { await run(PULP, ['--config', file, 'python', 'repository', 'create', '--name', repository], opts); output.appendLine(`Dépôt créé : ${repository}`); }
    try { await run(PULP, ['--config', file, 'python', 'distribution', 'create', '--name', distribution, '--base-path', distribution, '--repository', repository, '--allow-uploads'], opts); }
    catch (e) { throw new Error((mode.create ? 'Le dépôt a été créé, mais la distribution a échoué. ' : 'La distribution a échoué. ') + 'Vérifie les droits, noms et objets existants dans Pulp.'); }
    output.appendLine(`Distribution créée : ${distribution}`);
  }));
}
async function pulpPublish() {
  const dir = await project(); if (!dir) return;
  const dist = path.join(dir, 'dist');
  if (!fs.existsSync(dist)) throw new Error('Aucun dossier dist : construis d’abord le paquet.');
  const files = fs.readdirSync(dist, {withFileTypes: true}).filter(f => f.isFile() && (/\.whl$|\.tar\.gz$/i).test(f.name)).map(f => ({label: f.name, picked: true}));
  if (!files.length) throw new Error('Aucun paquet .whl ou .tar.gz trouvé dans dist.');
  const chosen = await vscode.window.showQuickPick(files, {canPickMany: true, placeHolder: 'Sélectionne les fichiers à publier'}); if (!chosen || !chosen.length) return;
  const base = await askBase(); if (!base) return;
  const distribution = await askName('Chemin de la distribution Pulp'); if (!distribution) return;
  const creds = await credentials(); if (!creds) return;
  const url = new URL(`/pypi/${encodeURIComponent(distribution)}/simple/`, base).toString();
  if (await vscode.window.showWarningMessage(`Publier ${chosen.length} fichier(s) sur ${url} ?`, {modal: true, detail: chosen.map(f => f.label).join('\n')}, 'Publier') !== 'Publier') return;
  await execute('publier sur Pulp', async () => {
    output.appendLine(`Destination : ${url}\nFichiers : ${chosen.map(f => f.label).join(', ')}`);
    await run(TWINE, ['upload', '--non-interactive', '--repository-url', url, ...chosen.map(f => path.join(dist, f.label))], {cwd: dir, env: {TWINE_USERNAME: creds.username, TWINE_PASSWORD: creds.password}, secrets: [creds.password, creds.username], display: false});
  });
}
class Tree {
  getTreeItem(item) { return item; }
  getChildren(parent) {
    if (!parent) return [...new Set(ACTIONS.map(a => a[0]))].map(label => new vscode.TreeItem(label, vscode.TreeItemCollapsibleState.Expanded));
    return ACTIONS.filter(a => a[0] === parent.label).map(a => {const item = new vscode.TreeItem(a[1]); item.description = a[2]; item.command = {command: `devforge.${a[3]}`, title: a[1]}; item.iconPath = new vscode.ThemeIcon(a[4]); return item;});
  }
}
function activate(context) {
  output = vscode.window.createOutputChannel('DevForge');
  context.subscriptions.push(output, vscode.window.registerTreeDataProvider('devforge.actions', new Tree()));
  context.subscriptions.push(vscode.commands.registerCommand('devforge.addDependency', () => dependency('add').catch(e => vscode.window.showErrorMessage(`DevForge : ${e.message}`))));
  context.subscriptions.push(vscode.commands.registerCommand('devforge.removeDependency', () => dependency('remove').catch(e => vscode.window.showErrorMessage(`DevForge : ${e.message}`))));
  context.subscriptions.push(vscode.commands.registerCommand('devforge.init', () => initializeProject().catch(e => vscode.window.showErrorMessage(`DevForge : ${e.message}`))));
  context.subscriptions.push(vscode.commands.registerCommand('devforge.runFile', () => runFile().catch(e => vscode.window.showErrorMessage(`DevForge : ${e.message}`))));
  for (const key of ['sync', 'lint', 'test', 'verify', 'format', 'build']) context.subscriptions.push(vscode.commands.registerCommand(`devforge.${key}`, () => pythonAction(key).catch(e => vscode.window.showErrorMessage(`DevForge : ${e.message}`))));
  for (const [key, fn] of [['pulpStatus', pulpStatus], ['pulpCreate', pulpCreate], ['pulpPublish', pulpPublish]]) context.subscriptions.push(vscode.commands.registerCommand(`devforge.${key}`, () => fn().catch(e => vscode.window.showErrorMessage(`DevForge : ${e.message}`))));
  context.subscriptions.push(vscode.commands.registerCommand('devforge.git', () => vscode.commands.executeCommand('workbench.view.scm')));
  context.subscriptions.push(vscode.commands.registerCommand('devforge.clone', () => vscode.commands.executeCommand('git.clone')));
  context.subscriptions.push(vscode.commands.registerCommand('devforge.help', () => vscode.env.openExternal(vscode.Uri.parse('http://docs.devforge.test/developpement-python-navigateur'))));
}
function deactivate() {}
module.exports = {activate, deactivate, validBase, redact, withConfig};
