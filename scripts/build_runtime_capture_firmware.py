"""Offline runtime capture firmware profile; original runtime image unchanged."""
import argparse,hashlib,json,subprocess
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.build_runtime_firmware import ROOT,header,tools,audit

def build(out):
    out.mkdir(parents=True, exist_ok=True)
    if (ROOT / 'firmware/openrf.h').read_text() != header():
        raise RuntimeError('Firmware header differs from frozen ABI specification')
    t = tools()
    versions = {k: subprocess.check_output([v, '--version'], text=True).splitlines()[0]
                for k, v in t.items()}
    flags = ['--target=riscv32-unknown-elf', '-march=rv32i', '-mabi=ilp32',
             '-ffreestanding', '-fno-builtin', '-nostdlib', '-nostartfiles',
             '-msmall-data-limit=0', '-mno-relax', '-fno-jump-tables', '-Os', '-fno-stack-protector',
             '-fno-unwind-tables', '-fno-asynchronous-unwind-tables']
    hashes = []
    for n in (0, 1):
        elf = out / f'firmware-{n}.elf'
        sources = ['firmware/start.S','firmware/runtime_capture/control.c']
        cmd = [t['clang'], *flags, '--ld-path=' + t['lld'],
               '-Wl,--build-id=none', '-Wl,--no-relax', '-Wl,-T,firmware/link.ld',
               '-Ifirmware', *sources, '-o', str(elf)]
        (out / f'command-{n}.json').write_text(json.dumps(cmd, indent=2))
        subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True)
        hashes.append(hashlib.sha256(elf.read_bytes()).hexdigest())
    if hashes[0] != hashes[1]: raise RuntimeError('Non-reproducible ELF')
    elf = out / 'firmware-0.elf'
    dis = subprocess.check_output([t['objdump'], '-d', '-M', 'no-aliases', str(elf)], text=True)
    (out / 'firmware.dis').write_text(dis)
    result = audit(dis)
    subprocess.run([t['objcopy'], '-O', 'binary', str(elf), str(out / 'firmware.bin')], check=True)
    raw = (out / 'firmware.bin').read_bytes()
    if len(raw) > 4096 or len(raw) % 4: raise RuntimeError('ROM bounds/alignment')
    image = raw + bytes.fromhex('6f000000') * ((4096-len(raw))//4)
    (out / 'firmware.hex').write_text(''.join(f'{int.from_bytes(image[i:i+4], "little"):08x}\n'
                                           for i in range(0, 4096, 4)))
    size = subprocess.check_output([t['size'], str(elf)], text=True)
    (out / 'size.txt').write_text(size)
    result.update(versions=versions, flags=flags, elf_sha256=hashes[0],
                  rom_sha256=hashlib.sha256(image).hexdigest(),
                  binary_sha256=hashlib.sha256(raw).hexdigest(),
                  firmware_profile='runtime-capture-v1',
                  sources=['firmware/start.S','firmware/runtime_capture/control.c'],
                  image_bytes=4096, payload_bytes=len(raw), ram_bytes=1024,
                  entry='0x80000000', reproducible=True)
    (out / 'manifest.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'build/lifcl40/runtime_capture/firmware-build')
    build(parser.parse_args().output)
