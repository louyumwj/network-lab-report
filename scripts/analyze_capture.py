#!/usr/bin/env python3
"""Export reproducible Wireshark evidence from existing packet captures."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile


FIELDS = [
    'frame.number', 'frame.time_relative', 'frame.len', 'frame.cap_len',
    'eth.src', 'eth.dst', 'eth.type', 'arp.opcode', 'arp.src.hw_mac',
    'arp.src.proto_ipv4', 'arp.dst.hw_mac', 'arp.dst.proto_ipv4',
    'ip.src', 'ip.dst', 'ip.len', 'ip.hdr_len', 'ip.id', 'ip.flags.mf',
    'ip.frag_offset', 'ip.ttl', 'icmp.type', 'icmp.code', 'icmp.seq',
    '_ws.col.Protocol', '_ws.col.Info',
]
BASE_FILTERS = [
    'arp', 'icmp', 'ip', 'udp', 'tcp', 'arp.opcode == 1',
    'arp.opcode == 2', 'eth.dst == ff:ff:ff:ff:ff:ff',
]


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def run(binary, args, timeout):
    proc = subprocess.run([binary, *args], capture_output=True, timeout=timeout)
    if proc.returncode:
        detail = proc.stderr.decode('utf-8', errors='replace').strip()
        raise RuntimeError(f'TShark failed ({proc.returncode}): {detail}')
    return proc.stdout.decode('utf-8', errors='replace')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures', nargs='+', type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--tshark', default='tshark', help='Executable path or command')
    parser.add_argument('--host-ip', help='Current IPv4 address for additional filters')
    parser.add_argument('--filter', action='append', default=[], help='Extra display filter')
    parser.add_argument('--local-copy', action='store_true', help='Analyze a verified temp copy')
    parser.add_argument('--timeout', type=int, default=120, help='Per TShark command, seconds')
    opts = parser.parse_args()
    sources = [p.resolve(strict=True) for p in opts.captures]
    stems = [p.stem.casefold() for p in sources]
    if len(stems) != len(set(stems)):
        parser.error('Capture stems must be unique to avoid overwriting evidence')
    output = opts.output_dir.resolve()
    generated = {'analysis.json'}
    for p in sources:
        generated.update(p.stem + suffix for suffix in ['.tsv', '.verbose.txt', '.stats.txt'])
    if any(p.parent == output and p.name in generated for p in sources):
        parser.error('Output would overwrite an input capture')
    if any(not p.is_file() for p in sources):
        parser.error('Every input must be a file')
    binary = shutil.which(opts.tshark)
    if not binary:
        parser.error(f'TShark executable not found: {opts.tshark}')
    version = run(binary, ['--version'], opts.timeout).splitlines()[0]
    filters = list(BASE_FILTERS)
    if opts.host_ip:
        from ipaddress import IPv4Address
        host = str(IPv4Address(opts.host_ip))
        filters.extend([
            f'ip.addr == {host}',
            f'arp.src.proto_ipv4 == {host} or arp.dst.proto_ipv4 == {host}',
        ])
    filters = list(dict.fromkeys(filters + opts.filter))
    summary = {}
    output.mkdir(parents=True, exist_ok=True)
    for source in sources:
        original_hash = sha256(source)
        with tempfile.TemporaryDirectory(prefix='network-lab-') as tmp:
            active = source
            if opts.local_copy:
                active = Path(tmp) / source.name
                shutil.copyfile(source, active)
                if sha256(active) != original_hash:
                    raise RuntimeError(f'Temporary copy hash differs: {source}')
            args = ['-n', '-r', str(active), '-T', 'fields', '-E', 'header=y',
                    '-E', 'separator=/t', '-E', 'quote=d']
            for field in FIELDS:
                args.extend(['-e', field])
            tsv = run(binary, args, opts.timeout)
            rows = list(csv.DictReader(io.StringIO(tsv), delimiter='\t'))
            counts = {'ALL': len(rows)}
            for expression in filters:
                raw = run(binary, ['-n', '-r', str(active), '-Y', expression,
                                   '-T', 'fields', '-e', 'frame.number'], opts.timeout)
                counts[expression] = len(raw.splitlines())
            verbose = run(binary, ['-n', '-r', str(active), '-V', '-x'], opts.timeout)
            stats = run(binary, ['-n', '-r', str(active), '-q', '-z', 'io,phs'], opts.timeout)
            if sha256(source) != original_hash:
                raise RuntimeError(f'Input changed during analysis: {source}')
        for suffix, content in [('.tsv', tsv), ('.verbose.txt', verbose), ('.stats.txt', stats)]:
            (output / (source.stem + suffix)).write_text(content, encoding='utf-8')
        summary[source.stem] = {
            'source': str(source), 'sha256': original_hash,
            'bytes': source.stat().st_size, 'tshark_version': version,
            'counts': counts, 'packets': rows,
        }
    (output / 'analysis.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({name: data['counts'] for name, data in summary.items()}, indent=2))


if __name__ == '__main__':
    main()
