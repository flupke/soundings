"""Preserve the RGB prints and verify the source for a future encode."""
import hashlib
import json
import struct
import subprocess
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRINTS = ROOT / '.work' / 'take' / 'render'
ARCHIVE = ROOT / 'Frames'
MANIFEST = ROOT / 'Frames.sha256'
SCORE = ROOT / 'Score.wav'
COUNT = 4320


def png_digest(path):
    data = memoryview(path.read_bytes())
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(f'Bad PNG signature in {path}')
    offset = 8
    rgb = srgb = pixels = False
    while offset + 12 <= len(data):
        size, kind = struct.unpack_from('>I4s', data, offset)
        start = offset + 8
        end = start + size
        if end + 4 > len(data):
            raise ValueError(f'Short {kind} in {path}')
        chunk = data[start:end]
        crc = zlib.crc32(chunk, zlib.crc32(kind))
        if crc != struct.unpack_from('>I', data, end)[0]:
            raise ValueError(f'Bad {kind} checksum in {path}')
        if kind == b'IHDR':
            rgb = offset == 8 and chunk == struct.pack('>IIBBBBB', 3840, 2160, 8, 2, 0, 0, 0)
        elif kind == b'sRGB':
            srgb = size == 1
        elif kind == b'IDAT':
            pixels |= size > 0
        elif kind == b'IEND':
            if rgb and srgb and pixels and size == 0 and end + 4 == len(data):
                return hashlib.sha256(data).hexdigest()
            break
        offset = end + 4
    raise ValueError(f'Expected a complete 3840 by 2160 RGB8 sRGB print in {path}')


def score_digest():
    probe = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_streams', '-of', 'json', SCORE])
    sound = json.loads(probe)['streams'][0]
    if (sound['codec_name'], sound['channels'], sound['sample_rate'], sound['time_base'],
            sound['duration_ts']) != ('pcm_f32le', 2, '48000', '1/48000', COUNT * 800):
        raise ValueError(f'Expected 72 seconds of 48 kHz float stereo in {SCORE}')
    with SCORE.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def preserve(count=COUNT):
    if not 1 <= count <= COUNT:
        raise ValueError(count)
    inputs = [PRINTS / f'f{k:04d}.png' for k in range(1, count + 1)]
    for src in inputs:
        if not src.is_file():
            raise FileNotFoundError(src)
    audio = score_digest()
    with ThreadPoolExecutor(max_workers=4) as pool:
        hashes = list(pool.map(png_digest, inputs))
    records = [f'{digest}  Frames/{src.name}\n' for digest, src in zip(hashes, inputs)]
    records.append(f'{audio}  Score.wav\n')
    content = ''.join(records)
    if MANIFEST.exists() and MANIFEST.read_text() != content:
        raise FileExistsError(f'The existing checksums differ in {MANIFEST}')
    if ARCHIVE.is_symlink() or ARCHIVE.resolve() == PRINTS.resolve():
        raise ValueError('Use a separate directory for the preserved files')
    ARCHIVE.mkdir(exist_ok=True)
    for src in inputs:
        dst = ARCHIVE / src.name
        if dst.is_symlink() or (dst.exists() and (not dst.is_file() or dst.samefile(src))):
            raise FileExistsError(dst)
    # Copy on write when available. Never replace a print in either directory.
    print(f'Validated {count} original PNGs, preserving them in {ARCHIVE}', flush=True)
    for start in range(0, count, 128):
        subprocess.run(['cp', '--reflink=auto', '--update=none', '--preserve=timestamps',
                        '--target-directory', ARCHIVE, *inputs[start:start+128]], check=True)
    subprocess.run(['sha256sum', '--check', '--strict', '--quiet', '-'], cwd=ROOT,
                   input=content, text=True, check=True)
    if count == COUNT and not MANIFEST.exists():
        with MANIFEST.open('x', encoding='utf-8') as f:
            f.write(content)
    print(f'Verified {count} prints ({sum(p.stat().st_size for p in inputs):,} bytes) and {SCORE.name}')
    if count == COUNT:
        print(MANIFEST)


if __name__ == '__main__':
    preserve()
