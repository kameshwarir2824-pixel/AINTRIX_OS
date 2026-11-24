"""Content-addressed assets and narrowly scoped Desk Page cache upgrades."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).parent


@lru_cache(maxsize=1)
def asset_manifest():
    path = ROOT / 'public' / 'ui-release.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'assets': {}}


def asset_url(logical):
    return '/assets/aintrix_os/' + asset_manifest()['assets'].get(logical, logical)


def build_assets(root=ROOT):
    public = root / 'public'
    sources = sorted(p for p in public.rglob('*') if p.suffix in ('.css', '.js')
                     and not re.search(r'\.[a-f0-9]{16}\.(css|js)$', p.name))
    pages = sorted((root / 'aintrix_os' / 'page').rglob('*.js'))
    digest = sha256(Path(__file__).read_bytes())
    for path in [*sources, *pages]:
        digest.update(str(path.relative_to(root)).replace('\\', '/').encode())
        digest.update(b'\0' + path.read_bytes())
    version = digest.hexdigest()[:16]
    mapping = {str(path.relative_to(public)).replace('\\', '/'):
               str(path.relative_to(public).with_name(path.stem + '.' + version + path.suffix)).replace('\\', '/')
               for path in sources}
    for path in sources:
        logical = str(path.relative_to(public)).replace('\\', '/')
        text = path.read_text(encoding='utf-8-sig')
        if logical == 'css/registry.css':
            for dependency in ['aurora.css', 'registry-tokens.css']:
                text = text.replace('./' + dependency, './' + Path(mapping['css/' + dependency]).name)
        if logical == 'js/aurora_shell.js':
            text = '''(() => {
    if (!window.frappe || frappe.boot?.sitename !== 'aintrix-phase2-workflow.localhost') return;
    try {
        const version = VERSION;
        if (localStorage.getItem('aintrix-ui-release') !== version) {
            for (const key of Object.keys(localStorage)) {
                if (key.startsWith('_page:aintrix-')) localStorage.removeItem(key);
            }
            localStorage.setItem('aintrix-ui-release', version);
        }
    } catch { /* Native Desk remains usable when browser storage is unavailable. */ }
})();
'''.replace('VERSION', json.dumps(version)) + text
        (public / mapping[logical]).write_text(text, encoding='utf-8')
    manifest = {'version': version, 'assets': mapping}
    (public / 'ui-release.json').write_text(json.dumps(manifest, sort_keys=True), encoding='utf-8')
    return manifest


if __name__ == '__main__':
    manifest = build_assets()
    print('Built AINTRIX UI release', manifest['version'])
