"""Protect OS-specific documentation against mixed command examples."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'documentation' / 'docs'


class EnvironmentTabsTests(unittest.TestCase):
    def test_development_tabs_have_all_three_choices(self):
        expected = {'conteneur', 'linux', 'windows'}
        for name in ('22-utiliser-stack.md', '23-flux-dev-prod-uv.md'):
            text = (DOCS / name).read_text(encoding='utf-8-sig')
            groups = re.findall(r'<Tabs groupId="devforge-environnement"[^>]*>(.*?)</Tabs>', text, re.S)
            self.assertTrue(groups, name)
            for group in groups:
                values = re.findall(r'<TabItem value="([^"]+)"', group)
                self.assertEqual(len(values), len(expected), name)
                self.assertEqual(set(values), expected, name)

    def test_browser_pulp_uses_actions_and_windows_keeps_native_commands(self):
        text = (DOCS / '22-utiliser-stack.md').read_text(encoding='utf-8-sig')
        group = text[text.index('#### 2. Installer la CLI Pulp'):text.index('#### 3. Connecter la CLI')]
        container = group.index('<TabItem value="conteneur"')
        end = group.index('</TabItem>', container)
        self.assertIn('aucune installation', group[container:end].lower())
        self.assertNotIn('uv pip install', group[container:end])
        windows = group.index('<TabItem value="windows"')
        end = group.index('</TabItem>', windows)
        self.assertIn(r'.venv-pulp\Scripts\python.exe', group[windows:end])


if __name__ == '__main__':
    unittest.main()
