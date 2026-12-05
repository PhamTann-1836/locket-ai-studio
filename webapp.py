from __future__ import annotations
import io, json, os, secrets, threading, time
from collections import defaultdict, deque
from pathlib import Path
from functools import wraps
from flask import Flask, jsonify, request, session, send_file, redirect, url_for, render_template
from werkzeug.security import safe_join
from PIL import Image, ImageOps
from backend_py.server import Config, create_openai_editor, AppError
from backend_py.composition import compose_images, CompositionError
from backend_py.storage import FileImageStore, image_type

ROOT = Path(__file__).resolve().parent
SITE_PASSWORD = os.environ.get('SITE_PASSWORD', '')
SECRET_KEY = os.environ.get('FLASK_SECRET_KEY', '')
API_KEY = os.environ.get('OPENAI_API_KEY', '')
MODEL = os.environ.get('OPENAI_IMAGE_MODEL', 'gpt-image-2.5-flare')
TTL = int(os.environ.get('IMAGE_TTL_SECONDS', '900'))
MAX_UPLOAD = 10 * 1024 * 1024

app = Flask(__name__)
app.secret_key = SECRET_KEY or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                  SESSION_COOKIE_SECURE=os.environ.get('COOKIE_SECURE', 'true').lower() == 'true',
                  MAX_CONTENT_LENGTH=42 * 1024 * 1024)
store = FileImageStore(os.environ.get('DATA_DIR', '/tmp/locket-generated'), TTL)
config = Config(api_key=API_KEY, model=MODEL)
editor = create_openai_editor(config)
rate_lock = threading.Lock()
requests_by_ip = defaultdict(deque)


def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get('authenticated'):
            if request.path.startswith('/api/'):
                return jsonify(error='Vui lòng đăng nhập lại.'), 401
            return redirect(url_for('login'))
        return fn(*args, **kwargs)
    return wrapped


def throttle():
    ip = request.headers.get('X-Forwarded-For', request.remote_addr or 'unknown').split(',')[0].strip()
    now = time.time()
    with rate_lock:
        q = requests_by_ip[ip]
        while q and now-q[0] > 60: q.popleft()
        if len(q) >= 5: return False
        q.append(now)
    return True


def read_upload(file):
    if not file or not file.filename: raise ValueError('Bạn chưa chọn ảnh.')
    data = file.stream.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD: raise ValueError('Mỗi ảnh tối đa 10 MB.')
    mime = image_type(data)
    if mime not in ('image/png','image/jpeg','image/webp'): raise ValueError('Chỉ hỗ trợ PNG, JPG hoặc WebP hợp lệ.')
    try:
        with Image.open(io.BytesIO(data)) as im:
            if im.width * im.height > 25_000_000 or getattr(im, 'n_frames', 1) != 1: raise ValueError()
            im.verify()
    except Exception: raise ValueError('Tệp ảnh không hợp lệ hoặc có kích thước quá lớn.')
    return data, mime


@app.after_request
def headers(resp):
    resp.headers['X-Content-Type-Options']='nosniff'
    resp.headers['Referrer-Policy']='strict-origin-when-cross-origin'
    resp.headers['X-Frame-Options']='DENY'
    resp.headers['Cache-Control']='no-store'
    resp.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
    return resp


@app.get('/login')
def login():
    return render_template('login.html')

@app.post('/login')
def login_post():
    if not SITE_PASSWORD or not SECRET_KEY:
        return render_template('login.html', error='Máy chủ chưa cấu hình SITE_PASSWORD hoặc FLASK_SECRET_KEY.'), 503
    supplied=request.form.get('password','')
    import hmac
    if hmac.compare_digest(supplied, SITE_PASSWORD):
        session.clear(); session['authenticated']=True
        return redirect(url_for('index'))
    return render_template('login.html', error='Mật khẩu không đúng.'), 401

@app.post('/logout')
@login_required
def logout():
    session.clear(); return redirect(url_for('login'))

@app.get('/')
@login_required
def index(): return render_template('index.html')

@app.get('/api/presets')
@login_required
def presets():
    path=ROOT/'assets'/'filters'/'render-presets.json'
    manifest=json.loads(path.read_text(encoding='utf-8'))
    rows=[]
    for pid,item in manifest.get('presets',{}).items():
        asset=ROOT/'assets'/'filters'/Path(item.get('asset','')).name
        rows.append({'id':pid,'kind':item.get('kind'),'size':item.get('size'),'available':asset.is_file()})
    return jsonify(presets=rows)

@app.post('/api/edit')
@login_required
def edit():
    if not API_KEY: return jsonify(error='Máy chủ chưa cấu hình OPENAI_API_KEY.'),503
    if not throttle(): return jsonify(error='Bạn thao tác quá nhanh. Vui lòng đợi một phút.'),429
    try:
        image=read_upload(request.files.get('image'))
        prompt=request.form.get('prompt','').strip()
        if not prompt or len(prompt)>2000: raise ValueError('Mô tả phải có từ 1 đến 2.000 ký tự.')
        data,mime=editor(image,prompt)
        name=store.save(data,mime)
        return jsonify(url='/images/'+name, expiresInSeconds=TTL)
    except ValueError as e: return jsonify(error=str(e)),400
    except AppError as e: return jsonify(error=e.message),e.status
    except Exception: return jsonify(error='Không thể xử lý ảnh lúc này.'),500

@app.post('/api/compose')
@login_required
def compose():
    if not throttle(): return jsonify(error='Bạn thao tác quá nhanh. Vui lòng đợi một phút.'),429
    try:
        preset=request.form.get('presetId','')
        files=request.files.getlist('images')
        if len(files) not in (1,4): raise ValueError('Hãy chọn 1 hoặc 4 ảnh.')
        images=[read_upload(f) for f in files]
        data,mime,meta=compose_images(images,preset,asset_root=ROOT/'assets'/'filters')
        name=store.save(data,mime)
        return jsonify(url='/images/'+name, expiresInSeconds=TTL, **meta)
    except ValueError as e: return jsonify(error=str(e)),400
    except CompositionError as e: return jsonify(error=e.message),e.status
    except Exception: return jsonify(error='Không thể ghép ảnh lúc này.'),500

@app.get('/images/<name>')
@login_required
def image(name):
    result=store.read(name)
    if not result: return 'Ảnh đã hết hạn hoặc không tồn tại.',404
    data,mime=result
    return send_file(io.BytesIO(data),mimetype=mime,download_name='locket-ai-result.'+('png' if mime=='image/png' else 'jpg'),as_attachment=False)

@app.get('/health')
def health(): return jsonify(ok=True, aiConfigured=bool(API_KEY), presetManifest=(ROOT/'assets/filters/render-presets.json').is_file())

@app.errorhandler(413)
def too_large(_): return jsonify(error='Tổng dung lượng yêu cầu vượt giới hạn.'),413

if __name__ == '__main__':
    app.run(host='0.0.0.0',port=int(os.environ.get('PORT','10000')))
