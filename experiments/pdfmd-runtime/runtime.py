"""PDFMD Granite Docling V2 500M: private, single-tenant offline inference endpoint."""
from __future__ import annotations
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import tempfile
import threading

PRESET = 'granite_docling_v2_500m'
REPOSITORY = 'ibm-granite/granite-docling-v2-500m'
MAX_BYTES = 25 * 1024 * 1024
LOCK = threading.BoundedSemaphore(1)

def infer(pdf: Path, expected_pages: int) -> dict:
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import VlmConvertOptions, VlmPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.pipeline.vlm_pipeline import VlmPipeline
    converter = DocumentConverter(format_options={
        InputFormat.PDF: PdfFormatOption(
            pipeline_cls=VlmPipeline,
            pipeline_options=VlmPipelineOptions(
                vlm_options=VlmConvertOptions.from_preset(PRESET),
                enable_remote_services=False,
            ),
        )
    })
    result = converter.convert(source=str(pdf), raises_on_error=False)
    if str(result.status).lower() not in ('success', 'conversionstatus.success'):
        return {'status': 'failed', 'reason': 'conversion_incomplete'}
    doc = result.document
    if len(doc.pages) != expected_pages:
        return {'status': 'failed', 'reason': 'page_count_mismatch'}
    pages = []
    for n in range(1, expected_pages + 1):
        markdown = doc.export_to_markdown(page_no=n)
        if not isinstance(markdown, str) or not markdown.strip() or len(markdown) > 2_000_000:
            return {'status': 'failed', 'reason': 'invalid_page_output', 'page': n}
        pages.append({'page': n, 'markdown': markdown})
    return {'status': 'ok', 'preset': PRESET, 'page_count': expected_pages,
            'pages': pages, 'tables': len(doc.tables), 'pictures': len(doc.pictures)}

def cached():
    from huggingface_hub import try_to_load_from_cache
    obj = try_to_load_from_cache(REPOSITORY, 'config.json')
    return isinstance(obj, str) and Path(obj).is_file()

class Handler(BaseHTTPRequestHandler):
    server_version = 'PDFMD-Granite/oci-1'
    sys_version = ''
    def log_message(self, *args):
        return
    def send_json(self, code, value):
        data = json.dumps(value, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)
    def authorized(self):
        token = os.getenv('PDFMD_GRANITE_SERVER_TOKEN', '')
        return len(token) >= 24 and hmac.compare_digest(self.headers.get('Authorization',''), 'Bearer ' + token)
    def do_GET(self):
        if not self.authorized():
            return self.send_json(401, {'status':'unauthorized'})
        if self.path != '/health':
            return self.send_json(404, {'status':'not_found'})
        ready = cached()
        return self.send_json(200, {'status':'ready' if ready else 'unavailable',
                                     'presets':[PRESET] if ready else [], 'inference_kind':'real_docling_vlm'})
    def do_POST(self):
        if not self.authorized():
            return self.send_json(401, {'status':'unauthorized'})
        if self.path != '/v1/convert':
            return self.send_json(404, {'status':'not_found'})
        if self.headers.get('Content-Type','').split(';')[0] != 'application/pdf':
            return self.send_json(415, {'status':'invalid_content_type'})
        try:
            size = int(self.headers.get('Content-Length','0'))
            pages = int(self.headers.get('X-Expected-Pages','0'))
            preset = self.headers.get('X-Granite-Preset','')
            digest = self.headers.get('X-Pdf-Sha256','')
        except ValueError:
            return self.send_json(400, {'status':'invalid_headers'})
        if not (10 <= size <= MAX_BYTES and 1 <= pages <= 150
                and preset == PRESET and len(digest) == 64 and cached()):
            return self.send_json(400, {'status':'invalid_request'})
        if not LOCK.acquire(blocking=False):
            return self.send_json(429, {'status':'busy'})
        try:
            body = self.rfile.read(size)
            if not body.startswith(b'%PDF-') or hashlib.sha256(body).hexdigest() != digest:
                return self.send_json(422, {'status':'invalid_pdf_digest'})
            with tempfile.TemporaryDirectory(prefix='granite_') as directory:
                input_path = Path(directory)/'document.pdf'
                input_path.write_bytes(body)
                del body
                result = infer(input_path, pages)
            if result.get('status') != 'ok':
                return self.send_json(422, result)
            result.update(source_sha256=digest, inference_kind='real_docling_vlm')
            return self.send_json(200, result)
        except Exception as e:
            return self.send_json(500, {'status':'error', 'reason':type(e).__name__})
        finally:
            LOCK.release()

if __name__ == '__main__':
    if len(os.getenv('PDFMD_GRANITE_SERVER_TOKEN', '')) < 24:
        raise SystemExit('PDFMD_GRANITE_SERVER_TOKEN must be 24+ characters')
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    ThreadingHTTPServer(('127.0.0.1', int(os.getenv('PDFMD_GRANITE_PORT','8765'))), Handler).serve_forever()
