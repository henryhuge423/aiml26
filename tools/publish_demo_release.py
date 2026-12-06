"""Publish verified demo artifacts to the configured Eye Sentinel GitHub release."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import http.client
import json
import mimetypes
from pathlib import Path
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
REPO = 'henryhuge423/aiml26'


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


class GitHub:
    def __init__(self):
        token = ''.join((ROOT / '.secrets/github.token').read_text(encoding='utf-8-sig').split())
        if not re.fullmatch(r'[A-Za-z0-9_-]+', token):
            raise RuntimeError('The local GitHub token has an invalid format')
        self.headers = {'Authorization': 'Bearer ' + token, 'User-Agent': 'Eye-Sentinel-release',
                        'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'}
        self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def api(self, method, endpoint, data=None, allow_missing=False):
        body = json.dumps(data).encode('utf-8') if data is not None else None
        headers = dict(self.headers)
        if body is not None: headers['Content-Type'] = 'application/json'
        request = urllib.request.Request('https://api.github.com/' + endpoint, body, headers, method=method)
        try:
            with self.http.open(request, timeout=60) as response:
                raw = response.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as error:
            if allow_missing and error.code == 404: return None
            raise RuntimeError(f'GitHub API returned HTTP {error.code} for {method} {endpoint}') from None

    def upload(self, release_id, path):
        connection = http.client.HTTPSConnection('uploads.github.com', timeout=300)
        endpoint = f'/repos/{REPO}/releases/{release_id}/assets?name=' + urllib.parse.quote(path.name)
        try:
            connection.putrequest('POST', endpoint)
            for key, value in self.headers.items(): connection.putheader(key, value)
            connection.putheader('Content-Type', mimetypes.guess_type(path.name)[0] or 'application/octet-stream')
            connection.putheader('Content-Length', str(path.stat().st_size))
            connection.endheaders()
            with path.open('rb') as source:
                while block := source.read(4 * 1024 * 1024): connection.send(block)
            response = connection.getresponse()
            raw = response.read()
            if response.status != 201:
                raise RuntimeError(f'Asset upload returned HTTP {response.status}: {path.name}')
            asset = json.loads(raw)
            if asset['size'] != path.stat().st_size:
                raise RuntimeError(f'Uploaded asset size differs: {path.name}')
            digest = asset.get('digest')
            if digest and digest != 'sha256:' + sha256(path):
                raise RuntimeError(f'Uploaded asset digest differs: {path.name}')
            print('Uploaded:', path.name, flush=True)
            return asset
        finally:
            connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--notes', type=Path, required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--tag', default='demo-2026-12-06')
    args = parser.parse_args()
    directory = args.directory.resolve()
    sums = directory / 'SHA256SUMS.txt'
    expected = {}
    for line in sums.read_text(encoding='utf-8').splitlines():
        digest, name = line.split('  ', 1)
        path = directory / name
        if not path.resolve().is_relative_to(directory) or sha256(path) != digest:
            raise RuntimeError('A release artifact fails its checksum manifest')
        expected[name] = digest
    files = [directory / name for name in expected] + [sums]
    github = GitHub()
    release = github.api('GET', f'repos/{REPO}/releases/tags/{args.tag}', allow_missing=True)
    if release is None:
        release = github.api('POST', f'repos/{REPO}/releases', {
            'tag_name': args.tag, 'target_commitish': args.commit,
            'name': 'Eye Sentinel - One-screen workbench and final presentation',
            'body': args.notes.read_text(encoding='utf-8'), 'draft': True, 'prerelease': False})
    existing = {asset['name']: asset for asset in github.api('GET', f'repos/{REPO}/releases/{release["id"]}/assets?per_page=100')}
    pending = []
    for path in files:
        asset = existing.get(path.name)
        if asset and asset.get('digest') == 'sha256:' + sha256(path):
            print('Already current:', path.name, flush=True)
            continue
        if asset:
            github.api('DELETE', f'repos/{REPO}/releases/assets/{asset["id"]}')
        pending.append(path)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda path: github.upload(release['id'], path), pending))
    assets = github.api('GET', f'repos/{REPO}/releases/{release["id"]}/assets?per_page=100')
    by_name = {asset['name']: asset for asset in assets}
    for path in files:
        asset = by_name.get(path.name)
        if not asset or asset['size'] != path.stat().st_size:
            raise RuntimeError('The final release asset set is incomplete')
        if asset.get('digest') and asset['digest'] != 'sha256:' + sha256(path):
            raise RuntimeError('A final release asset checksum differs')
    release = github.api('PATCH', f'repos/{REPO}/releases/{release["id"]}', {
        'body': args.notes.read_text(encoding='utf-8'), 'draft': False, 'prerelease': False, 'make_latest': 'true'})
    result = dict(url=release['html_url'], tag=release['tag_name'], commit=args.commit,
                  assets=[dict(name=a['name'], size=a['size'], digest=a.get('digest')) for a in assets])
    (directory.parent / 'published-release.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('Published:', release['html_url'], flush=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except Exception as error:
        print('Release publication failed:', str(error) if isinstance(error, RuntimeError) else type(error).__name__, flush=True)
        raise SystemExit(1) from None
