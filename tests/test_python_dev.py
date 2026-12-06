"""Contrôles du module de développement Python optionnel."""
import json
import importlib.util
import tempfile
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import devforge


class PythonDevTests(unittest.TestCase):
    def test_module_opt_in_and_cli_selection(self):
        options = dict(agent=False, host_metrics=False, tls=False, monitoring_ui=False)
        base, _, selected, _ = devforge.plan(SimpleNamespace(modules='python-dev', **options))
        self.assertEqual(selected, ['edge', 'python-dev'])
        self.assertIn('compose.python-dev.yaml', base)
        _, _, all_modules, _ = devforge.plan(SimpleNamespace(modules='all', **options))
        self.assertNotIn('python-dev', all_modules)

    def test_editor_is_local_and_workspace_not_versioned(self):
        compose = yaml.safe_load((ROOT / 'compose.python-dev.yaml').read_text(encoding='utf-8'))
        service = compose['services']['python-dev']
        self.assertEqual(service['ports'], ['127.0.0.1:8090:8080'])
        self.assertIn('./workspaces:/workspace', service['volumes'])
        self.assertIn('PYTHON_DEV_PASSWORD', service['environment']['PASSWORD'])
        self.assertIn('workspaces/', (ROOT / '.gitignore').read_text(encoding='utf-8'))
        self.assertIn('workspaces/', (ROOT / '.dockerignore').read_text(encoding='utf-8'))
        self.assertNotIn('/var/run/docker.sock', str(service))

    def test_seed_extensions_is_idempotent_and_preserves_existing(self):
        spec = importlib.util.spec_from_file_location('seed_extensions', ROOT / 'scripts/python-dev-seed-extensions.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source, target = base / 'bundled', base / 'user'
            source.mkdir()
            target.mkdir()
            def entry(name, version):
                folder = f'{name}-{version}'
                return {'identifier': {'id': name}, 'version': version,
                        'relativeLocation': folder, 'location': {'fsPath': str(source / folder),
                        'path': str(source / folder), 'external': (source / folder).as_uri()}}
            bundled = [entry('example.first', '1'), entry('example.second', '1')]
            for item in bundled:
                folder = source / item['relativeLocation']
                folder.mkdir()
                (folder / 'package.json').write_text(json.dumps({'publisher': 'example', 'name': item['identifier']['id'].split('.')[1]}), encoding='utf-8')
            (source / 'extensions.json').write_text(json.dumps(bundled), encoding='utf-8')
            existing = entry('example.first', '9')
            (target / 'extensions.json').write_text(json.dumps([existing]), encoding='utf-8')
            self.assertEqual(module.seed(source, target), 1)
            self.assertEqual(module.seed(source, target), 0)
            result = json.loads((target / 'extensions.json').read_text(encoding='utf-8'))
            self.assertEqual(result[0]['version'], '9')
            self.assertEqual(result[1]['location']['fsPath'], str(target / 'example.second-1'))
            self.assertTrue((target / 'example.second-1/package.json').is_file())

    def test_seed_upgrades_only_devforge_extension(self):
        spec = importlib.util.spec_from_file_location('seed_upgrade', ROOT / 'scripts/python-dev-seed-extensions.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp); source = base / 'bundled'; target = base / 'user'
            source.mkdir(); target.mkdir()
            def entry(name, version):
                folder = f'{name}-{version}'
                return {'identifier': {'id': name}, 'version': version, 'relativeLocation': folder,
                        'location': {'fsPath': str(source / folder), 'path': str(source / folder),
                                     'external': (source / folder).as_uri()}}
            old = entry('devforge.assistant-devforge', '0.1.0')
            other = entry('someone.extension', '3.0.0')
            new = entry('devforge.assistant-devforge', '0.2.0')
            other_new = entry('someone.extension', '9.0.0')
            for item in (new, other_new):
                (source / item['relativeLocation']).mkdir()
                (source / item['relativeLocation'] / 'package.json').write_text(json.dumps({'publisher': item['identifier']['id'].split('.')[0], 'name': item['identifier']['id'].split('.')[1]}), encoding='utf-8')
            (source / 'extensions.json').write_text(json.dumps([new, other_new]), encoding='utf-8')
            (target / 'extensions.json').write_text(json.dumps([old, other]), encoding='utf-8')
            self.assertEqual(module.seed(source, target), 1)
            result = json.loads((target / 'extensions.json').read_text(encoding='utf-8'))
            self.assertEqual({e['identifier']['id']: e['version'] for e in result},
                             {'devforge.assistant-devforge': '0.2.0', 'someone.extension': '3.0.0'})
            self.assertEqual(module.seed(source, target), 0)

    def test_optional_devcontainer_template(self):
        path = ROOT / 'examples/devcontainer-python/.devcontainer'
        cfg = json.loads((path / 'devcontainer.json').read_text(encoding='utf-8'))
        self.assertEqual(cfg['remoteUser'], 'vscode')
        self.assertIn('uv', (path / 'Dockerfile').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
