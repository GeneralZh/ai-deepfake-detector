"""AI 深伪检测 Web 服务。

上传本地图片/视频 或 提交公网链接 → 调用鉴真 API（Meiya PICO AI Detection V2 协议）→ 返回判定结果。

Usage:
    ai-deepfake-web                     # 默认 127.0.0.1:8765
    python -m ai_deepfake_detector.webapp --port 9000
"""
from __future__ import annotations

import argparse
import base64
import logging
import os
import uuid
from pathlib import Path

# 本机代理可能不稳定，且鉴真 API 可直连：默认绕过系统代理（可用 DETECTOR_USE_SYSTEM_PROXY=1 恢复）
if os.getenv("DETECTOR_USE_SYSTEM_PROXY", "") != "1":
    for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
              "http_proxy", "https_proxy", "all_proxy"):
        os.environ.pop(k, None)

import httpx
import uvicorn
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response

from .client import DetectorClient, detect_file, detect_url, infer_data_type

# 强制绕过系统代理直连鉴真 API（本机代理隧道握手不稳定；DETECTOR_USE_SYSTEM_PROXY=1 可恢复）
if os.getenv("DETECTOR_USE_SYSTEM_PROXY", "") != "1":
    _orig_client_init = DetectorClient.__init__

    def _direct_client_init(self, api_base=None, api_key=None, timeout=None):
        _orig_client_init(self, api_base, api_key, timeout)
        self._client = httpx.AsyncClient(timeout=self.timeout, trust_env=False)

    DetectorClient.__init__ = _direct_client_init

logger = logging.getLogger("webapp")
logging.basicConfig(level="INFO", format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

UPLOAD_DIR = Path.cwd() / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
PREVIEW_LIMIT_MB = 8

app = FastAPI(title="AI 深伪检测")


# ────────────────────────────────────────────────────────────────
# API
# ────────────────────────────────────────────────────────────────

def _type_or_none(dt):
    # type: (str) -> str
    return None if dt in ("auto", "", None) else dt


@app.post("/api/detect")
def api_detect(
    file: UploadFile = File(None),
    url: str = Form(""),
    data_type: str = Form("auto"),
):
    """统一检测入口：multipart 里带 file 或 url 字段。"""
    try:
        if file is not None and file.filename:
            suffix = Path(file.filename).suffix.lower()
            if not suffix:
                return JSONResponse({"ok": False, "message": "无法识别文件扩展名，请上传 jpg/png/webp/bmp/mp4 等文件"}, status_code=400)
            if data_type == "auto":
                try:
                    infer_data_type("x" + suffix)
                except ValueError:
                    return JSONResponse({"ok": False, "message": "不支持的文件类型: {s}".format(s=suffix)}, status_code=400)

            save_path = UPLOAD_DIR / "{u}{s}".format(u=uuid.uuid4().hex, s=suffix)
            content = file.file.read()
            save_path.write_bytes(content)
            logger.info("uploaded %s (%.1f KB) -> %s", file.filename, len(content) / 1024, save_path.name)

            result = detect_file(str(save_path), data_type=_type_or_none(data_type), end_user_id="webui")

            payload = result.to_dict()
            payload["source_name"] = file.filename
            if len(content) <= PREVIEW_LIMIT_MB * 1024 * 1024 and suffix != ".mp4":
                payload["preview"] = "data:image/{t};base64,{d}".format(
                    t=suffix.lstrip(".").replace("jpg", "jpeg"),
                    d=base64.b64encode(content).decode(),
                )
            return {"ok": True, **payload}

        url = (url or "").strip()
        if not url:
            return JSONResponse({"ok": False, "message": "请上传文件或填写链接"}, status_code=400)
        if not url.startswith(("http://", "https://")):
            return JSONResponse({"ok": False, "message": "链接必须以 http:// 或 https:// 开头"}, status_code=400)
        if data_type == "auto":
            try:
                infer_data_type(url)
            except ValueError:
                return JSONResponse({"ok": False, "message": "无法从链接推断类型，请在表单中指定 图片/视频"}, status_code=400)

        result = detect_url(url, data_type=_type_or_none(data_type), end_user_id="webui")

        payload = result.to_dict()
        payload["source_name"] = url
        payload["source_url"] = url
        return {"ok": True, **payload}
    except Exception as e:  # noqa: BLE001
        logger.exception("detect failed")
        return JSONResponse({"ok": False, "message": "服务内部错误: {e}".format(e=e)}, status_code=500)


@app.get("/api/proxy")
def api_proxy(url: str):
    """代理拉取远端图片用于结果页预览（仅限图片，限制 20MB）。"""
    if not url.startswith(("http://", "https://")):
        return JSONResponse({"ok": False}, status_code=400)
    # 部分 CDN 按指纹拦截"浏览器 UA + Python TLS"组合，403 时退回工具型 UA
    uas = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        "curl/8.0.1",
    ]
    r = None
    try:
        for ua in uas:
            r = httpx.get(url, timeout=15, follow_redirects=True, trust_env=False,
                          headers={"User-Agent": ua})
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/"):
                break
    except httpx.HTTPError:
        return JSONResponse({"ok": False}, status_code=502)
    ctype = r.headers.get("content-type", "")
    if r.status_code != 200 or not ctype.startswith("image/") or len(r.content) > 20 * 1024 * 1024:
        return JSONResponse({"ok": False}, status_code=404)
    return Response(content=r.content, media_type=ctype)


# ────────────────────────────────────────────────────────────────
# 前端页面（内嵌单页）
# ────────────────────────────────────────────────────────────────

PAGE = """<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI 深伪检测</title>
<style>
:root{--bg:#f5f7fb;--card:#fff;--ink:#1c2333;--muted:#6b7280;--line:#e5e9f2;
--green:#16a34a;--red:#dc2626;--amber:#d97706;--gray:#6b7280;--brand:#2456e6}
*{box-sizing:border-box}
body{margin:0;font-family:"Microsoft YaHei",system-ui,sans-serif;background:var(--bg);color:var(--ink)}
.wrap{max-width:960px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:22px;margin:0 0 4px}h1 span{color:var(--brand)}
.sub{color:var(--muted);font-size:13px;margin-bottom:24px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px;margin-bottom:16px}
.drop{border:2px dashed #c3cdf0;border-radius:12px;padding:36px 16px;text-align:center;cursor:pointer;transition:.15s}
.drop:hover,.drop.on{background:#f0f4ff;border-color:var(--brand)}
.drop .big{font-size:15px;margin-bottom:6px}.drop .tip{color:var(--muted);font-size:12px}
.or{display:flex;align-items:center;gap:12px;color:var(--muted);font-size:12px;margin:18px 0}
.or::before,.or::after{content:"";flex:1;height:1px;background:var(--line)}
.row{display:flex;gap:10px;flex-wrap:wrap}
input[type=text]{flex:1;min-width:240px;padding:11px 14px;border:1px solid var(--line);border-radius:10px;font-size:14px}
select{padding:11px;border:1px solid var(--line);border-radius:10px;background:#fff;font-size:13px}
button.go{padding:11px 26px;border:0;border-radius:10px;background:var(--brand);color:#fff;font-size:14px;cursor:pointer}
button.go:disabled{opacity:.55;cursor:wait}
.err{margin-top:14px;color:var(--red);font-size:13px}
#result{display:none}
.badge{display:inline-flex;align-items:center;gap:8px;font-size:17px;font-weight:700;padding:10px 18px;border-radius:999px;color:#fff}
.b-real{background:var(--green)}.b-fake{background:var(--red)}.b-uncertain{background:var(--amber)}.b-error{background:var(--gray)}
.bar{height:10px;background:#eceff5;border-radius:999px;margin:16px 0 6px;overflow:hidden}
.bar i{display:block;height:100%;width:0;border-radius:999px;background:linear-gradient(90deg,#f59e0b,#ef4444);transition:.6s}
.conf{font-size:12px;color:var(--muted)}
.evi{margin-top:12px;font-size:14px;line-height:1.7}
.meta{margin-top:8px;font-size:12px;color:var(--muted);word-break:break-all}
.grid{display:grid;grid-template-columns:minmax(180px,300px) 1fr;gap:20px;margin-top:16px}
@media(max-width:680px){.grid{grid-template-columns:1fr}}
.pv{position:relative;width:100%;border-radius:10px;overflow:hidden;border:1px solid var(--line)}
.pv canvas{display:block;width:100%;height:auto}
table{border-collapse:collapse;width:100%;font-size:13px;margin-top:10px}
th,td{border:1px solid var(--line);padding:6px 10px;text-align:left}
th{background:#f4f6fc}
.hm{max-width:320px;margin-top:12px;border:1px solid var(--line);border-radius:10px}
details{margin-top:14px}pre{background:#0f172a;color:#dbeafe;padding:14px;border-radius:10px;overflow:auto;font-size:12px;line-height:1.5}
.tag{display:inline-block;font-size:11px;padding:2px 8px;border-radius:6px;background:#eef2ff;color:var(--brand);margin-left:8px;vertical-align:middle}
</style>
</head>
<body>
<div class="wrap">
  <h1>AI 深伪检测 <span>· Meiya PICO AI Detection V2</span></h1>
  <div class="sub">上传图片/视频或粘贴公网链接，检测是否为 AI 深度伪造内容。判定规则：label=1 伪造 · label=0 真实 · 其他 存疑（fakeProperty 仅作置信度参考）</div>

  <div class="card">
    <div class="drop" id="drop">
      <div class="big">📄 拖拽图片到此处，或点击选择文件</div>
      <div class="tip">支持 jpg / jpeg / png / bmp / webp / mp4 / avi / mov / mkv</div>
      <div id="fname" style="margin-top:8px;color:var(--brand);font-size:13px"></div>
      <input type="file" id="fileInput" accept=".jpg,.jpeg,.png,.bmp,.webp,.mp4,.avi,.mov,.mkv" hidden>
    </div>
    <div class="or">或者</div>
    <div class="row">
      <input type="text" id="urlInput" placeholder="https://… 输入图片/视频公网直链">
      <select id="dataType">
        <option value="auto">自动识别类型</option>
        <option value="image">强制图片</option>
        <option value="video">强制视频</option>
      </select>
      <button class="go" id="goBtn">开始检测</button>
    </div>
    <div class="err" id="err"></div>
  </div>

  <div class="card" id="result">
    <span class="badge" id="badge"></span><span class="meta" id="srcname"></span>
    <div class="bar"><i id="barFill"></i></div>
    <div class="conf">伪造置信度 fakeProperty：<b id="confTxt"></b></div>
    <div class="evi" id="evi"></div>
    <div class="meta" id="meta"></div>
    <div class="grid">
      <div>
        <div class="pv"><canvas id="cv"></canvas></div>
        <img id="hm" class="hm" style="display:none" alt="热力图">
      </div>
      <div id="faceBox" style="display:none">
        <b style="font-size:14px">人脸明细</b>
        <table><thead><tr><th>#</th><th>区域 [x,y,w,h]</th><th>伪造置信度</th><th>标签</th></tr></thead><tbody id="tbody"></tbody></table>
      </div>
    </div>
    <details><summary style="cursor:pointer;font-size:13px">查看原始协议 JSON</summary><pre id="rawjson"></pre></details>
  </div>
</div>

<script>
const $=id=>document.getElementById(id);
let picked=null;
const drop=$('drop');
drop.onclick=()=>$('fileInput').click();
$('fileInput').onchange=e=>{if(e.target.files[0])pick(e.target.files[0])};
['dragover','dragenter'].forEach(ev=>drop.addEventListener(ev,e=>{e.preventDefault();drop.classList.add('on')}));
['dragleave','drop'].forEach(ev=>drop.addEventListener(ev,e=>{e.preventDefault();drop.classList.remove('on')}));
drop.addEventListener('drop',e=>{if(e.dataTransfer.files[0])pick(e.dataTransfer.files[0])});
function pick(f){picked=f;$('fname').textContent='已选择：'+f.name+' ('+(f.size/1024).toFixed(1)+' KB)';$('urlInput').value=''}
$('urlInput').addEventListener('input',()=>{if($('urlInput').value)picked=null,$('fname').textContent=''});

$('goBtn').onclick=async()=>{
  const err=$('err');err.textContent='';
  const fd=new FormData();
  fd.append('data_type',$('dataType').value);
  if(picked){fd.append('file',picked)}
  else{const u=$('urlInput').value.trim();if(!u){err.textContent='请先选择文件或填写链接';return}fd.append('url',u)}
  $('goBtn').disabled=true;$('goBtn').textContent='检测中…';
  $('result').style.display='none';
  try{
    const r=await fetch('/api/detect',{method:'POST',body:fd});
    const j=await r.json();
    if(!j.ok){err.textContent=j.message||'请求失败'}else{render(j)}
  }catch(e){err.textContent='网络错误：'+e}
  finally{$('goBtn').disabled=false;$('goBtn').textContent='开始检测'}
};

function render(d){
  $('result').style.display='block';
  $('result').scrollIntoView({behavior:'smooth'});
  const map={real:['✓ 判定：真实，未检出 AI 生成痕迹','b-real'],
             fake:['⚠ 判定：高度疑似 AI 深度伪造','b-fake'],
             uncertain:['❓ 判定：未能确定真伪，建议人工复核','b-uncertain'],
             error:['✗ 检测失败','b-error']};
  const [txt,cls]=map[d.verdict]||map.error;
  const b=$('badge');b.textContent=txt;b.className='badge '+cls;
  $('srcname').textContent=(d.source_name||'').length>70?(d.source_name||'').slice(0,70)+'…':(d.source_name||'');
  $('barFill').style.width=Math.max(2,Math.min(100,d.confidence||0))+'%';
  $('confTxt').textContent=(d.confidence??0).toFixed(2)+'%';
  $('evi').textContent=d.verdict==='error'?('失败原因：'+(d.reason||'未知')):(d.evidence||'');
  $('meta').textContent=[d.model?('模型 '+d.model):'',d.key?('流水号 '+d.key):'',
    d.label!==''&&d.label!==undefined?('原始标签 label='+d.label):'',
    d.face_num!=null?('人脸数 '+d.face_num):''].filter(Boolean).join('  ·  ');
  $('rawjson').textContent=JSON.stringify(d.raw,null,2);

  // 人脸表
  const fl=d.face_info_list||[];
  if(fl.length){$('faceBox').style.display='block';
    $('tbody').innerHTML=fl.map((f,i)=>'<tr><td>'+(i+1)+'</td><td>['+(f.face_rect||[]).join(', ')+']</td><td>'+
      (+f.fake_property).toFixed(2)+'%</td><td>'+(f.label==='1'?'<span style="color:var(--red)">疑似伪造</span>':'真实')+'</td></tr>').join('');
  }else{$('faceBox').style.display='none'}

  // 预览图 + 人脸框
  const cv=$('cv'),ctx=cv.getContext('2d');
  const drawRects=img=>{
    cv.width=img.naturalWidth||img.width;cv.height=img.naturalHeight||img.height;
    ctx.drawImage(img,0,0,cv.width,cv.height);
    ctx.font='bold 13px sans-serif';
    (d.face_info_list||[]).forEach(f=>{
      const[x,y,w,h]=f.face_rect||[];if(w==null)return;
      const fake=f.label==='1'||+f.fake_property>=70;
      ctx.strokeStyle=fake?'#ef4444':'#22c55e';ctx.lineWidth=3;ctx.strokeRect(x,y,w,h);
      const t=(fake?'疑似伪造 ':'真实 ')+(+f.fake_property).toFixed(1)+'%';
      const tw=ctx.measureText(t).width+10;
      ctx.fillStyle=fake?'rgba(239,68,68,.85)':'rgba(34,197,94,.85)';
      ctx.fillRect(x,y-20,tw,20);ctx.fillStyle='#fff';ctx.fillText(t,x+5,y-5);
    });
  };
  $('hm').style.display='none';
  if(d.preview){const im=new Image();im.onload=()=>drawRects(im);im.src=d.preview;}
  else if(d.source_url){
    fetch('/api/proxy?url='+encodeURIComponent(d.source_url))
      .then(r=>{if(!r.ok)throw 0;return r.blob()})
      .then(b=>{const im=new Image();im.onload=()=>drawRects(im);im.src=URL.createObjectURL(b)})
      .catch(()=>{cv.width=280;cv.height=140;ctx.fillStyle='#f4f6fc';ctx.fillRect(0,0,280,140);
        ctx.fillStyle='#98a2b3';ctx.font='13px sans-serif';ctx.fillText('(远程图片无法预览)',60,75)});
  }else{cv.width=0;cv.height=0}

  // 热力图
  if(d.heat_map_base64){$('hm').style.display='block';$('hm').src='data:image/png;base64,'+d.heat_map_base64}
}
</script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def index():
    return PAGE


def main():
    parser = argparse.ArgumentParser(description="AI 深伪检测 Web 服务")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
