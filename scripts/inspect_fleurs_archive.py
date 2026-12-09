"""Inspect only a bounded prefix of the publisher's public Kannada archive."""
import tarfile
import urllib.request

URL = 'https://storage.googleapis.com/xtreme_translations/FLEURS102/kn_in.tar.gz'


class BoundedReader:
    def __init__(self, source, limit=20_000_000):
        self.source, self.limit, self.count = source, limit, 0

    def read(self, size=-1):
        if self.count >= self.limit:
            raise RuntimeError('Bounded archive inspection limit reached')
        block = self.source.read(min(size if size >= 0 else 65536, self.limit-self.count))
        self.count += len(block)
        return block


if __name__ == '__main__':
    with urllib.request.urlopen(URL, timeout=60) as response:
        stream = BoundedReader(response)
        with tarfile.open(fileobj=stream, mode='r|gz') as archive:
            for index, member in enumerate(archive):
                print(member.name, member.size, flush=True)
                if index >= 12:
                    break
        print('compressed_bytes_read', stream.count)
