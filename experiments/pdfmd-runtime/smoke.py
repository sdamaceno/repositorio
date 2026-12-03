"""Full HTTP smoke using a synthetic 1-page PDF; no institutional content."""
import hashlib, json, os, tempfile, time, urllib.request
from pathlib import Path
from reportlab.pdfgen import canvas
origin = 'http://127.0.0.1:8765'
token = os.environ['PDFMD_GRANITE_REMOTE_TOKEN']
header = {'Authorization': 'Bearer '+token}
for n in range(45):
    try:
        req = urllib.request.Request(origin+'/health',headers=header)
        with urllib.request.urlopen(req,timeout=5) as res:
            health = json.load(res)
        if health.get('status') == 'ready':
            break
    except Exception:
        pass
    time.sleep(2)
else:
    raise RuntimeError('health_not_ready')
with tempfile.TemporaryDirectory() as td:
    pdf = Path(td)/'synthetic.pdf'
    c = canvas.Canvas(str(pdf))
    c.drawString(72,700,'PDFMD SMOKE TEST SD-WAN')
    c.drawString(72,665,'Test label: CHECKA')
    c.save()
    raw = pdf.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    req=urllib.request.Request(origin+'/v1/convert',data=raw,method='POST',headers={
        **header, 'Content-Type':'application/pdf', 'X-Pdf-Sha256':digest,
        'X-Expected-Pages':'1', 'X-Granite-Preset':'granite_docling_v2_500m'})
    with urllib.request.urlopen(req,timeout=500) as res:
        out=json.load(res)
    assert out['status']=='ok' and out['source_sha256']==digest, out
    assert out['page_count']==1 and len(out['pages'])==1, out
    assert out['inference_kind']=='real_docling_vlm'
    md=out['pages'][0]['markdown']
    assert 'SD-WAN' in md.upper(), md
    print('REAL_SERVER_SMOKE_PASS',json.dumps({'pages':1,'sha256':digest,
        'markdown_chars':len(md),'excerpt':md[:160]}),flush=True)
