from pathlib import Path
from tempfile import TemporaryDirectory
from frappe.tests import IntegrationTestCase
from aintrix_os.ui_assets import build_assets


class TestUIAssets(IntegrationTestCase):
    def fixture(self, root):
        for name, text in {
            'public/css/registry.css': '@import url("./aurora.css");\n@import url("./registry-tokens.css");',
            'public/css/aurora.css': 'body {color:black}',
            'public/css/registry-tokens.css': ':root {--text:black}',
            'public/js/aurora_shell.js': 'window.testShell = true;',
            'aintrix_os/page/aintrix_home/aintrix_home.js': 'window.testPage = 1;',
        }.items():
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text,encoding='utf-8')

    def test_deterministic_build_and_versioned_css_dependencies(self):
        with TemporaryDirectory() as directory:
            root=Path(directory);self.fixture(root)
            first=build_assets(root);second=build_assets(root)
            self.assertEqual(first,second)
            css=(root/'public'/first['assets']['css/registry.css']).read_text()
            self.assertIn('aurora.'+first['version']+'.css',css)
            self.assertIn('registry-tokens.'+first['version']+'.css',css)

    def test_page_changes_invalidate_app_page_cache_release(self):
        with TemporaryDirectory() as directory:
            root=Path(directory);self.fixture(root)
            first=build_assets(root)
            (root/'aintrix_os/page/aintrix_home/aintrix_home.js').write_text('window.testPage = 2;',encoding='utf-8')
            second=build_assets(root)
            self.assertNotEqual(first['version'],second['version'])
            script=(root/'public'/second['assets']['js/aurora_shell.js']).read_text()
            self.assertIn("key.startsWith('_page:aintrix-')",script)
            self.assertNotIn('localStorage.clear',script)
            self.assertIn('aintrix-phase2-workflow.localhost',script)
