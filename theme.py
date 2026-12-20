"""Giao diện công nghệ (dark + cyan/tím neon). Chỉ là lớp CSS, không đụng logic."""
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500&display=swap');
:root{--bg:#070b14;--card:#0e1626;--line:#1c2a42;--cy:#22d3ee;--vi:#8b5cf6;--tx:#e6edf7;--mu:#7f93b2}
html,body,[class*="css"]{font-family:'Inter',sans-serif}
.stApp{background:radial-gradient(900px 420px at 85% -10%,rgba(139,92,246,.18),transparent 60%),
 radial-gradient(800px 400px at -5% 0%,rgba(34,211,238,.12),transparent 55%),var(--bg)}
.block-container{padding-top:1.6rem;max-width:1280px}
header[data-testid="stHeader"]{background:transparent}
.hero{display:flex;align-items:center;gap:16px;padding:18px 22px;margin-bottom:14px;border:1px solid var(--line);
 border-radius:16px;background:linear-gradient(135deg,rgba(34,211,238,.08),rgba(139,92,246,.08));backdrop-filter:blur(6px)}
.hero .dot{width:12px;height:12px;border-radius:50%;background:var(--cy);box-shadow:0 0 14px var(--cy);animation:p 2s infinite}
@keyframes p{50%{opacity:.35}}
.hero h1{margin:0;font-size:1.45rem;font-weight:700;letter-spacing:-.01em;
 background:linear-gradient(90deg,#fff,var(--cy) 60%,var(--vi));-webkit-background-clip:text;color:transparent}
.hero p{margin:2px 0 0;color:var(--mu);font-size:.85rem}
.hero .tag{margin-left:auto;font:500 .72rem 'JetBrains Mono',monospace;color:var(--cy);border:1px solid rgba(34,211,238,.4);
 padding:4px 10px;border-radius:99px}
[data-testid="stElementContainer"]:has(style){display:none}
section[data-testid="stSidebar"]{background:#0a1120;border-right:1px solid var(--line)}
section[data-testid="stSidebar"] h2,section[data-testid="stSidebar"] h3{font-size:.78rem;text-transform:uppercase;
 letter-spacing:.12em;color:var(--cy);margin-top:.6rem}
button[data-baseweb="tab"]{font-weight:600;color:var(--mu)}
button[data-baseweb="tab"][aria-selected="true"]{color:var(--cy)}
div[data-baseweb="tab-highlight"]{background:linear-gradient(90deg,var(--cy),var(--vi));height:3px;border-radius:3px}
[data-testid="stMetric"]{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;
 transition:.2s}
[data-testid="stMetric"]:hover{border-color:var(--cy);box-shadow:0 0 0 1px rgba(34,211,238,.25),0 8px 24px rgba(34,211,238,.08)}
[data-testid="stMetricLabel"]{color:var(--mu)}
[data-testid="stMetricValue"]{font-family:'JetBrains Mono',monospace;color:var(--cy)}
.stButton>button{border-radius:10px;border:1px solid var(--line);background:var(--card);font-weight:600;transition:.2s}
.stButton>button:hover{border-color:var(--cy);color:var(--cy)}
.stButton>button[kind="primary"]{background:linear-gradient(90deg,#0891b2,var(--vi));border:0;color:#fff;
 box-shadow:0 6px 20px rgba(139,92,246,.3)}
[data-testid="stFileUploader"] section{background:var(--card);border:1.5px dashed #2a3d5e;border-radius:14px}
[data-testid="stFileUploader"] section:hover{border-color:var(--cy)}
[data-testid="stAlert"]{border-radius:12px;border:1px solid var(--line)}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:12px;overflow:hidden}
[data-testid="stChatMessage"]{background:var(--card);border:1px solid var(--line);border-radius:14px}
video{max-height:460px;width:100%;object-fit:contain;background:#000;border-radius:12px;border:1px solid var(--line)}
[data-testid="stImage"] img{max-height:480px;object-fit:contain;border-radius:12px;border:1px solid var(--line)}
::-webkit-scrollbar{width:8px}::-webkit-scrollbar-thumb{background:#243654;border-radius:8px}
[data-testid="stSidebarUserContent"]{padding-top:.4rem}
.brand{display:flex;align-items:center;gap:11px;padding:6px 2px 14px;margin:0 0 6px;border-bottom:1px solid var(--line)}
.brand svg{width:38px;height:38px;flex:none;filter:drop-shadow(0 0 8px rgba(34,211,238,.55))}
.brand b{display:block;font:700 1.25rem 'Inter',sans-serif;letter-spacing:.14em;
 background:linear-gradient(90deg,#fff,var(--cy) 55%,var(--vi));-webkit-background-clip:text;color:transparent}
.brand small{display:block;color:var(--mu);font-size:.68rem;letter-spacing:.04em;margin-top:1px}
section[data-testid="stSidebar"] h3{border-top:1px solid var(--line);padding-top:.9rem;margin-top:.9rem}
section[data-testid="stSidebar"] label p{font-size:.8rem;color:#b6c4dc}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{font-size:.72rem;line-height:1.35}
section[data-testid="stSidebar"] [data-baseweb="input"],section[data-testid="stSidebar"] [data-baseweb="select"]>div{
 background:#0b1424;border-color:var(--line);border-radius:10px}
section[data-testid="stSidebar"] [data-baseweb="input"]:focus-within,section[data-testid="stSidebar"] [data-baseweb="select"]>div:hover{border-color:var(--cy)}
section[data-testid="stSidebar"] [role="slider"]{background:var(--cy);box-shadow:0 0 10px rgba(34,211,238,.6)}
section[data-testid="stSidebar"] a[data-testid="stBaseLinkButton-secondary"]{border-color:rgba(34,211,238,.5);color:var(--cy)}
[data-testid="stFileUploaderDropzoneInstructions"] span,[data-testid="stFileUploaderDropzoneInstructions"] small{font-size:0!important}
[data-testid="stFileUploaderDropzoneInstructions"] span:before{content:'Kéo và thả video vào đây';font-size:.9rem}
[data-testid="stFileUploaderDropzoneInstructions"] small:before{content:'Tối đa 200MB mỗi tệp · MP4, MOV, AVI, MKV, WEBM';font-size:.72rem}
[data-testid="stFileUploaderDropzone"] button{font-size:0!important}
[data-testid="stFileUploaderDropzone"] button:after{content:'Chọn tệp';font-size:.85rem}
</style>
"""
BRAND = ("<div class='brand'><svg viewBox='0 0 40 40' xmlns='http://www.w3.org/2000/svg'><defs><linearGradient id='bg' x1='0' y1='0' x2='1' y2='1'>"
 "<stop offset='0' stop-color='#22d3ee'/><stop offset='1' stop-color='#8b5cf6'/></linearGradient></defs>"
 "<path d='M20 3 35 11.5v17L20 37 5 28.5v-17Z' fill='#0e1626' stroke='url(#bg)' stroke-width='2'/>"
 "<path d='M9 20q11-12 22 0q-11 12-22 0Z' fill='none' stroke='url(#bg)' stroke-width='2'/><circle cx='20' cy='20' r='4.2' fill='#22d3ee'/></svg>"
 "<div><b>AI VISION</b><small>Hệ thống nhận diện hành vi</small></div></div>")

HERO = """<div class="hero"><span class="dot"></span><div><h1>Nhận diện hành vi nguy hiểm</h1>
<p>Phân tích video &amp; camera trực tiếp bằng AI · thống kê · hỏi đáp</p></div><span class="tag">AI VISION</span></div>"""

# ===================== THẺ THỐNG KÊ & GIÁM SÁT HỆ THỐNG =====================
PANEL_CSS = """<style>
.usage{margin-top:.8rem;padding:12px 14px;border:1px solid var(--line);border-radius:12px;background:var(--card)}
.usage .ut{font:500 .66rem 'JetBrains Mono',monospace;letter-spacing:.14em;color:var(--mu)}
.usage .uv{font:700 1.5rem 'JetBrains Mono',monospace;color:var(--cy)}
.usage .us{font-size:.72rem;color:var(--mu)}
.sysbox{margin-top:.8rem;padding:12px 14px;border:1px solid var(--line);border-radius:12px;background:var(--card)}
.sysbox .st{font:500 .66rem 'JetBrains Mono',monospace;letter-spacing:.14em;color:var(--mu);margin-bottom:8px;display:flex;justify-content:space-between}
.sysbox .st i{color:#34d399;font-style:normal}
.sysbox .row{margin:7px 0 0}.sysbox .lb{display:flex;justify-content:space-between;font-size:.74rem;color:var(--tx)}
.sysbox .lb span{font-family:'JetBrains Mono',monospace;color:var(--mu);font-size:.7rem}
.sysbox .bar{height:6px;border-radius:6px;background:#16233b;margin-top:4px;overflow:hidden}
.sysbox .bar b{display:block;height:100%;border-radius:6px;transition:width .5s}
</style>"""

CSS = CSS + PANEL_CSS


def usage_html(llm) -> str:
    """Thẻ nhỏ ở thanh bên: token đã dùng, số lần gọi, mô hình đang chạy."""
    import html
    tk = getattr(llm, "tokens", 0)
    n = getattr(llm, "calls", 0)
    lat = f" · TB {getattr(llm, 'lat_sum', 0.0) / n:.1f}s/lần" if n else ""
    kn = f" · 🔑×{llm.n_keys}" if getattr(llm, "n_keys", 1) > 1 else ""
    used = html.escape(str(llm.model_used))  # tên mô hình có thể do người dùng gõ -> phải escape
    note = "" if llm.model_used == llm.model else f"<br><b>↪ dự phòng:</b> {used}"
    return (f"<div class='usage'><div class='ut'>TOKEN ĐÃ DÙNG</div><div class='uv'>{tk:,}</div>"
            f"<div class='us'>{getattr(llm, 'calls', 0)} lần gọi{lat}{kn} · {html.escape(str(llm.model_used).split('/')[-1])}{note}</div></div>")


_cpu_primed = False
try:
    import psutil as _ps_init
    _ps_init.cpu_percent(interval=None)
    _cpu_primed = True
except Exception:
    pass


def sys_html(pipe_stats: dict | None = None) -> str:
    """Bảng trạng thái máy: CPU, RAM, ổ đĩa (ổ C trên Windows), RAM của riêng app."""
    global _cpu_primed
    import os, shutil
    try:
        import psutil
    except ImportError:
        return "<div class='sysbox'><div class='st'>TRẠNG THÁI MÁY</div><div class='us'>Cần cài: pip install psutil</div></div>"
    gb = 1024 ** 3
    vm = psutil.virtual_memory()
    root = "C:\\" if os.name == "nt" else "/"
    try:
        du = shutil.disk_usage(root)
        disk = (du.used / du.total * 100, f"{du.used / gb:.0f} / {du.total / gb:.0f} GB")
    except OSError:
        disk = (0, "n/a")
    proc = psutil.Process().memory_info().rss
    cpu_pct = psutil.cpu_percent(interval=None if _cpu_primed else 0.05)
    _cpu_primed = True
    rows = [("CPU", cpu_pct, f"{psutil.cpu_count()} luồng"),
            ("RAM", vm.percent, f"{vm.used / gb:.1f} / {vm.total / gb:.1f} GB"),
            (f"Ổ {'C' if os.name == 'nt' else '/'}", disk[0], disk[1]),
            ("RAM của app", proc / vm.total * 100, f"{proc / 1024 ** 2:.0f} MB")]
    if pipe_stats:
        q_cur = pipe_stats.get("queued", 0)
        q_max = max(1, pipe_stats.get("maxsize", 3))
        q_act = pipe_stats.get("active", 0)
        q_drop = pipe_stats.get("dropped", 0)
        rows.append(("Hàng đợi AI (OS)", min(100.0, q_cur / q_max * 100), f"{q_cur}/{q_max} chờ · {q_act} chạy · bỏ {q_drop}"))
    cg = cgroup_stats()
    if cg:  # đang chạy trong container (Docker/cgroup): hiện thêm RAM/CPU thực của container
        lim = cg["limit"] or vm.total
        rows.append(("RAM container", cg["used"] / lim * 100, f"{cg['used'] / gb:.2f} / {lim / gb:.1f} GB"))
        if cg["cpu"] is not None:
            rows.append(("CPU container", min(cg["cpu"], 100), f"{cg['cpu']:.0f}% của 1 lõi"))
    out = "<div class='sysbox'><div class='st'>TRẠNG THÁI MÁY<i>● LIVE</i></div>"
    for name, pct, note in rows:
        col = "#22d3ee" if pct < 70 else "#f59e0b" if pct < 90 else "#ef4444"
        out += (f"<div class='row'><div class='lb'>{name}<span>{pct:.0f}% · {note}</span></div>"
                f"<div class='bar'><b style='width:{min(pct, 100):.0f}%;background:{col}'></b></div></div>")
    return out + "</div>"


import threading as _th
import time as _time

_cg_lock = _th.Lock()
_cg_prev = {"t": 0.0, "u": 0.0}


def _rd(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return None


def cgroup_stats(base: str = "/sys/fs/cgroup"):
    """RAM/CPU thực của container qua cgroup v2 (rồi v1); trừ inactive_file (page cache). None nếu không có cgroup."""
    cur, mx, stat = _rd(f"{base}/memory.current"), _rd(f"{base}/memory.max"), _rd(f"{base}/memory.stat")
    if cur is None:  # cgroup v1
        cur, mx = _rd(f"{base}/memory/memory.usage_in_bytes"), _rd(f"{base}/memory/memory.limit_in_bytes")
        stat = _rd(f"{base}/memory/memory.stat")
    if cur is None or not cur.isdigit():
        return None
    inactive = 0
    for line in (stat or "").splitlines():
        k, _, v = line.partition(" ")
        if k in ("inactive_file", "total_inactive_file") and v.isdigit():
            inactive = int(v)
    limit = int(mx) if mx and mx.isdigit() and int(mx) < (1 << 60) else None
    cpu, cs = None, _rd(f"{base}/cpu.stat")
    usec = next((int(l.split()[1]) for l in (cs or "").splitlines() if l.startswith("usage_usec")), None)
    if usec is not None:
        now = _time.monotonic()
        with _cg_lock:  # đọc - tính - cập nhật là 1 thao tác nguyên tử; chặn chia cho 0 khi nhiều client cùng polling
            dt = now - _cg_prev["t"]
            if _cg_prev["t"] and dt >= 0.2:
                cpu = (usec - _cg_prev["u"]) / 1e6 / dt * 100
            if not _cg_prev["t"] or dt >= 0.2:
                _cg_prev.update(t=now, u=usec)
    return {"used": max(0, int(cur) - inactive), "limit": limit, "cpu": cpu}
