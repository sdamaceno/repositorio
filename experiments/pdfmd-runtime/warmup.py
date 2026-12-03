"""Genuine inference at image build. Fails image build if Granite cannot run."""
import json
from pathlib import Path
import tempfile
from reportlab.pdfgen import canvas
from runtime import infer, cached
with tempfile.TemporaryDirectory(prefix='pdfmd_build_') as td:
    pdf = Path(td) / 'check.pdf'
    cv = canvas.Canvas(str(pdf))
    cv.setFont('Helvetica', 14)
    cv.drawString(72, 700, 'Granite Docling real inference verification')
    cv.drawString(72, 670, 'SD-WAN link and secure communication')
    cv.save()
    result = infer(pdf, 1)
    assert result.get('status') == 'ok' and len(result['pages'][0]['markdown']) > 20, result
    assert 'SD-WAN' in result['pages'][0]['markdown'].upper(), 'PDF rendering/font error or OCR failure'
    assert cached(), 'Checkpoint not cached for offline runtime'
    print('GRANITE_REAL_WARMUP_PASS',json.dumps({'preset':result['preset'],'pages':1,
        'characters':len(result['pages'][0]['markdown'])}), flush=True)
