"""Read selected official ZIP members with CRC verification and bounded HTTP ranges."""
import io
import json
from pathlib import Path
import time
import requests
import zipfile


def get(url, **kwargs):
    error = None
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=45, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as exc:
            error = exc
            if attempt < 2:
                time.sleep(1)
    raise error


class RangeFile(io.RawIOBase):
    def __init__(self, url, size, cache):
        self.url, self.size, self.position = url, size, 0
        self.spans = []
        cache = Path(cache)
        cache.parent.mkdir(parents=True, exist_ok=True)
        self.start = max(0, size-9_000_000)
        if cache.exists():
            self.tail = cache.read_bytes()
        else:
            self.tail = self.range(self.start, size)
            cache.write_bytes(self.tail)
        if len(self.tail) != size-self.start:
            raise ValueError('ZIP tail size mismatch')

    def range(self, start, end):
        response = get(self.url, headers={'Range': f'bytes={start}-{end-1}'})
        if response.status_code != 206 or len(response.content) != end-start:
            raise ValueError('server did not honor exact byte range')
        expected = f'bytes {start}-{end-1}/{self.size}'
        if response.headers.get('Content-Range') != expected:
            raise ValueError('source archive size or range changed')
        return response.content

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        self.position = offset if whence == 0 else self.position+offset if whence == 1 else self.size+offset
        return self.position

    def read(self, size=-1):
        end = self.size if size < 0 else min(self.size, self.position+size)
        start, self.position = self.position, end
        for span_start, span_end, data in self.spans:
            if start >= span_start and end <= span_end:
                return data[start-span_start:end-span_start]
        if start >= self.start:
            return self.tail[start-self.start:end-self.start]
        return self.range(start, end)

    def prefetch(self, start, end, cache):
        cache = Path(cache)
        data = cache.read_bytes() if cache.exists() else self.range(start, end)
        if len(data) != end-start:
            raise ValueError('ZIP member block size changed')
        if not cache.exists():
            cache.write_bytes(data)
        self.spans.append((start, end, data))


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    out = root/'runs/disc_quality_20261122/source_metadata'
    file = RangeFile('https://ndownloader.figshare.com/files/37875672', 8629271653,
                     out/'chaksu_train_directory.bin')
    with zipfile.ZipFile(file) as archive:
        rows = [dict(name=x.filename, size=x.file_size, compressed=x.compress_size,
                     offset=x.header_offset, crc32=x.CRC) for x in archive.infolist()]
    (out/'chaksu_train_directory.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    from collections import Counter
    print(Counter('/'.join(x['name'].split('/')[:3]) for x in rows).most_common(30))
    print([x for x in rows if x['name'].endswith(('.csv', '.txt'))][:15])
