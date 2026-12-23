#!/usr/bin/env python3
"""Render a report PDF for manual visual review; never asserts visual approval."""

import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pdf', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--scale', type=float, default=1.7)
    opts = parser.parse_args()
    if opts.scale <= 0:
        parser.error('--scale must be positive')
    import pypdfium2 as pdfium
    from PIL import Image, ImageDraw

    source = opts.pdf.resolve(strict=True)
    output = opts.output_dir.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error('Use an empty output directory to avoid stale page images')
    output.mkdir(parents=True, exist_ok=True)
    thumbs = []
    names = []
    with pdfium.PdfDocument(str(source)) as doc:
        count = len(doc)
        for i in range(count):
            page = doc[i]
            bitmap = page.render(scale=opts.scale)
            im = bitmap.to_pil().convert('RGB')
            name = f'page-{i+1}.png'
            im.save(output / name)
            im.thumbnail((288, 395))
            thumbs.append(im)
            names.append(name)
            bitmap.close()
            page.close()
    contacts = []
    # Bounded sheets keep long reports readable without allocating a huge canvas.
    for start in range(0, count, 12):
        batch = thumbs[start:start+12]
        sheet = Image.new('RGB', (1200, 430 * ((len(batch) + 3) // 4)), '#dddddd')
        draw = ImageDraw.Draw(sheet)
        for j, im in enumerate(batch):
            x = (j % 4) * 300 + 6
            y = (j // 4) * 430 + 23
            sheet.paste(im, (x, y))
            draw.text((x, y-18), f'Page {start+j+1}', fill='black')
        name = f'contact-{len(contacts)+1}.png'
        sheet.save(output / name)
        contacts.append(name)
    manifest = {
        'source_pdf': str(source), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'page_count': count, 'pages': names, 'contacts': contacts,
        'visual_review': 'pending_manual_inspection',
    }
    (output / 'render_manifest.json').write_text(
        json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'pages': count, 'output_dir': str(output), 'visual_review': manifest['visual_review']}))


if __name__ == '__main__':
    main()
