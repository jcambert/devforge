"""Checks that prevent malformed GitHub Actions workflows from reaching GitHub."""
from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]


class UniqueKeyLoader(yaml.BaseLoader):
    """Use YAML 1.2-like string keys and reject duplicate mappings."""


def construct_unique_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise yaml.constructor.ConstructorError(
                'while constructing a mapping', node.start_mark,
                f'duplicate key: {key}', key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_unique_mapping
)


class WorkflowTests(unittest.TestCase):
    def test_duplicate_keys_are_rejected(self):
        with self.assertRaises(yaml.constructor.ConstructorError):
            yaml.load('job:\n  steps: []\n  steps: []\n', Loader=UniqueKeyLoader)

    def test_workflows_have_unique_keys_and_valid_dependencies(self):
        paths = sorted((ROOT / '.github' / 'workflows').glob('*.yml'))
        paths += sorted((ROOT / '.github' / 'workflows').glob('*.yaml'))
        self.assertTrue(paths, 'No GitHub Actions workflows found')
        for path in paths:
            with self.subTest(workflow=path.name):
                workflow = yaml.load(path.read_text(encoding='utf-8'), Loader=UniqueKeyLoader)
                jobs = workflow['jobs']
                self.assertIsInstance(jobs, dict)
                for name, job in jobs.items():
                    dependencies = job.get('needs', [])
                    if isinstance(dependencies, str):
                        dependencies = [dependencies]
                    self.assertTrue(set(dependencies) <= jobs.keys(), name)
                    self.assertNotIn(name, dependencies)
                if path.name == 'qualify.yml':
                    self.assertIn('candidate-artifact', jobs)
                    self.assertIn('qualification-result', jobs)
                    self.assertIn('qualification-result', jobs['candidate-artifact']['needs'])


if __name__ == '__main__':
    unittest.main()
