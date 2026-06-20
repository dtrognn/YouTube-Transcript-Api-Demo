from flask import Flask, request, jsonify, render_template_string
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound, VideoUnavailable
from deep_translator import GoogleTranslator
import re, concurrent.futures

app = Flask(__name__)

HTML = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SubSync</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --bg: #0e0e11;
  --surface: #16161a;
  --surface2: #1e1e24;
  --border: #2a2a35;
  --accent: #7c6aff;
  --accent2: #a78bfa;
  --text: #e8e8f0;
  --muted: #6b6b80;
  --active-bg: #1a1830;
  --green: #4ade80;
  --red: #f87171;
  --yellow: #fbbf24;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: var(--bg); color: var(--text); font-family: 'Inter', sans-serif; min-height: 100vh; display: flex; flex-direction: column; }

/* HEADER */
header { padding: 14px 28px; border-bottom: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between; }
.logo { font-size: 16px; font-weight: 600; color: var(--accent2); letter-spacing: -0.3px; }
.logo span { color: var(--muted); font-weight: 300; }
.lang-select { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--muted); }
.lang-select select { background: var(--surface2); border: 1px solid var(--border); color: var(--text); padding: 4px 10px; border-radius: 6px; font-size: 12px; outline: none; cursor: pointer; }

/* LAYOUT */
.main { display: grid; grid-template-columns: 1fr 400px; flex: 1; height: calc(100vh - 53px); overflow: hidden; }

/* LEFT */
.left { display: flex; flex-direction: column; overflow: hidden; }
.video-wrap { background: #000; position: relative; }
.video-wrap iframe, #player { width: 100%; }

.input-area { padding: 14px 20px; border-bottom: 1px solid var(--border); display: flex; gap: 8px; flex-shrink: 0; }
input[type="text"] { flex: 1; background: var(--surface2); border: 1px solid var(--border); border-radius: 8px; padding: 9px 14px; color: var(--text); font-family: 'JetBrains Mono', monospace; font-size: 12px; outline: none; transition: border-color 0.2s; }
input[type="text"]:focus { border-color: var(--accent); }
input[type="text"]::placeholder { color: var(--muted); }
button { background: var(--accent); color: #fff; border: none; border-radius: 8px; padding: 9px 18px; font-size: 13px; font-weight: 500; cursor: pointer; transition: opacity 0.2s; white-space: nowrap; }
button:hover { opacity: 0.85; }
button:disabled { opacity: 0.4; cursor: not-allowed; }

/* CURRENT SUB DISPLAY */
.current-sub-area { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 20px 28px; gap: 12px; min-height: 0; }
.current-en { font-size: 20px; font-weight: 500; line-height: 1.5; text-align: center; color: #fff; max-width: 580px; min-height: 32px; }
.current-vi { font-size: 14px; color: var(--muted); text-align: center; max-width: 580px; min-height: 22px; line-height: 1.6; }
.current-en.empty { color: var(--muted); font-size: 14px; font-weight: 400; }

/* RECORD AREA */
.record-area { padding: 16px 20px; border-top: 1px solid var(--border); display: flex; align-items: center; gap: 12px; flex-shrink: 0; }
.record-btn { background: var(--surface2); border: 1px solid var(--border); border-radius: 50px; padding: 10px 20px; display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--text); cursor: pointer; transition: all 0.2s; }
.record-btn:hover { border-color: var(--accent); }
.record-btn.recording { background: rgba(248,113,113,0.1); border-color: var(--red); color: var(--red); }
.record-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--muted); flex-shrink: 0; }
.record-btn.recording .record-dot { background: var(--red); animation: pulse 1s infinite; }
@keyframes pulse { 0%,100% { opacity:1; } 50% { opacity:0.3; } }
.record-result { flex: 1; font-size: 13px; color: var(--muted); font-style: italic; }
.score-badge { padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 600; font-family: 'JetBrains Mono', monospace; }
.score-good { background: rgba(74,222,128,0.15); color: var(--green); }
.score-ok   { background: rgba(251,191,36,0.15); color: var(--yellow); }
.score-bad  { background: rgba(248,113,113,0.15); color: var(--red); }

/* RIGHT: subtitle list */
.right { display: flex; flex-direction: column; border-left: 1px solid var(--border); overflow: hidden; }
.sub-header { padding: 12px 20px; border-bottom: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between; flex-shrink: 0; }
.sub-header-title { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; color: var(--muted); }
.sub-count { font-size: 11px; color: var(--muted); font-family: 'JetBrains Mono', monospace; }

.sub-list { flex: 1; overflow-y: auto; padding: 4px 0; }
.sub-list::-webkit-scrollbar { width: 3px; }
.sub-list::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }

.sub-item { display: flex; flex-direction: column; gap: 3px; padding: 10px 20px; cursor: pointer; border-left: 2px solid transparent; transition: all 0.15s; }
.sub-item:hover { background: var(--surface2); }
.sub-item.active { background: var(--active-bg); border-left-color: var(--accent); }
.sub-item-row { display: flex; gap: 10px; align-items: flex-start; }
.sub-time { font-family: 'JetBrains Mono', monospace; font-size: 10px; color: var(--muted); padding-top: 3px; min-width: 36px; flex-shrink: 0; }
.sub-item.active .sub-time { color: var(--accent2); }
.sub-text { font-size: 13px; line-height: 1.5; color: var(--text); }
.sub-item.active .sub-text { color: #fff; font-weight: 500; }
.sub-trans { font-size: 11px; color: var(--muted); padding-left: 46px; line-height: 1.5; display: none; }
.sub-item.active .sub-trans { display: block; color: #8b8ba0; }

.status-bar { padding: 8px 20px; border-top: 1px solid var(--border); display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.dot { width: 6px; height: 6px; border-radius: 50%; background: var(--muted); flex-shrink: 0; }
.dot.live { background: var(--green); animation: pulse 2s infinite; }
#statusText { font-size: 11px; color: var(--muted); }
.err { color: var(--red) !important; }
</style>
</head>
<body>

<header>
  <div class="logo">SubSync <span>/ học tiếng Anh qua YouTube</span></div>
  <div class="lang-select">
    Dịch sang:
    <select id="targetLang" onchange="onLangChange()">
      <option value="vi" selected>🇻🇳 Tiếng Việt</option>
      <option value="ja">🇯🇵 日本語</option>
      <option value="ko">🇰🇷 한국어</option>
      <option value="zh-CN">🇨🇳 中文</option>
      <option value="fr">🇫🇷 Français</option>
      <option value="none">— Tắt dịch</option>
    </select>
  </div>
</header>

<div class="main">
  <!-- LEFT -->
  <div class="left">
    <div class="video-wrap">
      <div id="player"></div>
    </div>

    <div class="input-area">
      <input type="text" id="urlInput"
        placeholder="Dán link YouTube vào đây..."
        value="https://www.youtube.com/watch?v=dQw4w9WgXcQ" />
      <button id="loadBtn" onclick="loadVideo()">▶ Load</button>
    </div>

    <div class="current-sub-area">
      <div class="current-en empty" id="currentEn">Nhập link YouTube và nhấn Load</div>
      <div class="current-vi" id="currentVi"></div>
    </div>

    <!-- RECORD -->
    <div class="record-area">
      <button class="record-btn" id="recordBtn" onclick="toggleRecord()">
        <div class="record-dot"></div>
        <span id="recordLabel">Ghi âm câu này</span>
      </button>
      <div class="record-result" id="recordResult">Nhấn để luyện phát âm câu đang hiển thị</div>
      <div id="scoreBadge"></div>
    </div>
  </div>

  <!-- RIGHT -->
  <div class="right">
    <div class="sub-header">
      <div class="sub-header-title">Subtitles</div>
      <span class="sub-count" id="subCount">—</span>
    </div>
    <div class="sub-list" id="subList">
      <div style="padding:40px 20px;text-align:center;color:var(--muted);font-size:13px;">
        Subtitle sẽ hiện ở đây
      </div>
    </div>
    <div class="status-bar">
      <div class="dot" id="statusDot"></div>
      <span id="statusText">Chờ video...</span>
    </div>
  </div>
</div>

<script>
// ─── STATE ───────────────────────────────────────────────
let player = null;
let transcript = [];   // [{text, start, duration, trans}]
let activeIndex = -1;
let syncInterval = null;
let isRecording = false;
let recognition = null;
let targetLang = 'vi';

// ─── YOUTUBE IFRAME API ──────────────────────────────────
const tag = document.createElement('script');
tag.src = 'https://www.youtube.com/iframe_api';
document.head.appendChild(tag);

function onYouTubeIframeAPIReady() {
  player = new YT.Player('player', {
    height: '240', width: '100%',
    playerVars: { autoplay: 0, rel: 0, modestbranding: 1 },
    events: {
      onStateChange(e) {
        if (e.data === YT.PlayerState.PLAYING) startSync();
        else stopSync();
      }
    }
  });
}

// ─── LOAD VIDEO ──────────────────────────────────────────
function extractId(url) {
  const m = url.match(/(?:v=|youtu\.be\/|embed\/)([^&?\/]+)/);
  return m ? m[1] : url.trim();
}

async function loadVideo() {
  const url = document.getElementById('urlInput').value.trim();
  if (!url) return;
  const videoId = extractId(url);

  setStatus('Đang tải subtitle...', false);
  document.getElementById('loadBtn').disabled = true;
  document.getElementById('subList').innerHTML =
    '<div style="padding:30px 20px;text-align:center;color:var(--muted);font-size:13px;">⏳ Đang tải...</div>';

  try {
    const lang = document.getElementById('targetLang').value;
    const res  = await fetch(`/transcript?video_id=${videoId}&lang=${lang}`);
    const data = await res.json();

    if (data.error) { setStatus(data.error, false, true); return; }

    transcript  = data.transcript;
    activeIndex = -1;
    renderSubList();

    if (player && player.loadVideoById) player.loadVideoById(videoId);

    document.getElementById('subCount').textContent = `${transcript.length} câu`;
    setStatus(`✓ ${transcript.length} câu — ${data.language || 'en'}`, true);

  } catch(e) {
    setStatus('Lỗi kết nối server', false, true);
  }
  document.getElementById('loadBtn').disabled = false;
}

// ─── RENDER SUB LIST ─────────────────────────────────────
function renderSubList() {
  const showTrans = targetLang !== 'none';
  document.getElementById('subList').innerHTML = transcript.map((item, i) => `
    <div class="sub-item" id="sub-${i}" onclick="seekTo(${item.start})">
      <div class="sub-item-row">
        <span class="sub-time">${fmt(item.start)}</span>
        <span class="sub-text">${escHtml(item.text)}</span>
      </div>
      ${showTrans && item.trans
        ? `<div class="sub-trans">${escHtml(item.trans)}</div>`
        : ''}
    </div>
  `).join('');
}

// ─── SYNC ────────────────────────────────────────────────
function startSync() {
  stopSync();
  syncInterval = setInterval(tick, 150);
  setStatus('▶ Đang phát...', true);
}
function stopSync() {
  clearInterval(syncInterval);
  syncInterval = null;
}

function tick() {
  if (!player?.getCurrentTime) return;
  const t = player.getCurrentTime();
  let found = -1;
  for (let i = 0; i < transcript.length; i++) {
    const s = transcript[i];
    if (t >= s.start && t < s.start + s.duration) { found = i; break; }
  }
  if (found === activeIndex) return;

  if (activeIndex >= 0) document.getElementById(`sub-${activeIndex}`)?.classList.remove('active');
  activeIndex = found;

  const enEl = document.getElementById('currentEn');
  const viEl = document.getElementById('currentVi');

  if (found >= 0) {
    const el = document.getElementById(`sub-${found}`);
    el?.classList.add('active');
    el?.scrollIntoView({ block: 'center', behavior: 'smooth' });

    enEl.textContent = transcript[found].text;
    enEl.classList.remove('empty');
    viEl.textContent = transcript[found].trans || '';
  } else {
    enEl.textContent = '...';
    enEl.classList.add('empty');
    viEl.textContent = '';
  }
}

// ─── SEEK ────────────────────────────────────────────────
function seekTo(sec) {
  player?.seekTo(sec, true);
  player?.playVideo();
}

// ─── LANG CHANGE ─────────────────────────────────────────
function onLangChange() {
  targetLang = document.getElementById('targetLang').value;
}

// ─── RECORD / SPEECH RECOGNITION ─────────────────────────
function toggleRecord() {
  if (isRecording) { stopRecord(); return; }
  if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {
    document.getElementById('recordResult').textContent = '⚠ Trình duyệt không hỗ trợ ghi âm (dùng Chrome)';
    return;
  }

  const target = activeIndex >= 0 ? transcript[activeIndex]?.text : null;
  if (!target) {
    document.getElementById('recordResult').textContent = 'Hãy phát video và chọn một câu trước';
    return;
  }

  // Pause video khi ghi âm
  player?.pauseVideo();

  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  recognition = new SpeechRec();
  recognition.lang = 'en-US';
  recognition.interimResults = false;
  recognition.maxAlternatives = 3;

  recognition.onstart = () => {
    isRecording = true;
    document.getElementById('recordBtn').classList.add('recording');
    document.getElementById('recordLabel').textContent = 'Đang nghe...';
    document.getElementById('recordResult').textContent = '🎙 Hãy đọc câu trên...';
    document.getElementById('scoreBadge').innerHTML = '';
  };

  recognition.onresult = (e) => {
    const said = e.results[0][0].transcript.toLowerCase().trim();
    const orig = target.toLowerCase().replace(/[^a-z0-9 ]/g, '').trim();
    const score = similarity(said, orig);
    showScore(said, score, target);
  };

  recognition.onerror = (e) => {
    document.getElementById('recordResult').textContent = `Lỗi: ${e.error}`;
    stopRecord();
  };

  recognition.onend = stopRecord;
  recognition.start();
}

function stopRecord() {
  isRecording = false;
  recognition?.stop();
  document.getElementById('recordBtn').classList.remove('recording');
  document.getElementById('recordLabel').textContent = 'Ghi âm câu này';
}

function showScore(said, score, original) {
  const pct = Math.round(score * 100);
  let cls = pct >= 80 ? 'score-good' : pct >= 50 ? 'score-ok' : 'score-bad';
  let emoji = pct >= 80 ? '🎉' : pct >= 50 ? '👍' : '💪';
  document.getElementById('recordResult').innerHTML =
    `Bạn nói: "<em>${said}</em>"`;
  document.getElementById('scoreBadge').innerHTML =
    `<span class="score-badge ${cls}">${emoji} ${pct}%</span>`;
}

// Levenshtein similarity (word-level)
function similarity(a, b) {
  const wa = a.split(' ').filter(Boolean);
  const wb = b.split(' ').filter(Boolean);
  let matches = 0;
  const used = new Array(wb.length).fill(false);
  for (const w of wa) {
    const idx = wb.findIndex((x, i) => !used[i] && x === w);
    if (idx >= 0) { matches++; used[idx] = true; }
  }
  return matches / Math.max(wa.length, wb.length, 1);
}

// ─── HELPERS ─────────────────────────────────────────────
function fmt(s) {
  const m = Math.floor(s / 60), sec = Math.floor(s % 60);
  return `${m}:${sec.toString().padStart(2,'0')}`;
}
function escHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function setStatus(msg, live=false, isErr=false) {
  const el = document.getElementById('statusText');
  el.textContent = msg;
  el.className = isErr ? 'err' : '';
  document.getElementById('statusDot').className = 'dot' + (live ? ' live' : '');
}

// Enter key
document.getElementById('urlInput').addEventListener('keydown', e => {
  if (e.key === 'Enter') loadVideo();
});
</script>
</body>
</html>"""


# ─── HELPERS ──────────────────────────────────────────────
def extract_video_id(url: str) -> str:
    m = re.search(r'(?:v=|youtu\.be/|embed/)([^&?/\s]+)', url)
    return m.group(1) if m else url.strip()


def translate_batch(texts: list[str], target: str) -> list[str]:
    """Dịch song song từng câu, trả về list translation."""
    if target == 'none' or not texts:
        return [''] * len(texts)
    try:
        translator = GoogleTranslator(source='auto', target=target)
        # Dịch song song tối đa 10 thread
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            futures = [ex.submit(translator.translate, t) for t in texts]
            results = []
            for f in futures:
                try:
                    results.append(f.result(timeout=8) or '')
                except Exception:
                    results.append('')
        return results
    except Exception:
        return [''] * len(texts)


# ─── ROUTES ───────────────────────────────────────────────
@app.route('/')
def index():
    return render_template_string(HTML)


@app.route('/transcript')
def get_transcript():
    video_id = request.args.get('video_id', '').strip()
    target_lang = request.args.get('lang', 'vi').strip()
    if not video_id:
        return jsonify({'error': 'Thiếu video_id'})

    video_id = extract_video_id(video_id)

    try:
        api = YouTubeTranscriptApi()
        tlist = api.list(video_id)

        transcript_obj = None
        lang_used = None

        # Ưu tiên: manual en → auto en → manual any → auto any
        for try_fn in [
            lambda: tlist.find_manually_created_transcript(['en']),
            lambda: tlist.find_generated_transcript(['en']),
            lambda: next(iter(tlist)),
        ]:
            try:
                transcript_obj = try_fn()
                lang_used = transcript_obj.language_code
                break
            except Exception:
                continue

        if not transcript_obj:
            return jsonify({'error': 'Video không có subtitle'})

        raw = transcript_obj.fetch()

        items = []
        texts = []
        for item in raw:
            text  = (item.text  if hasattr(item, 'text')  else item['text']).strip()
            start = item.start  if hasattr(item, 'start') else item['start']
            dur   = item.duration if hasattr(item, 'duration') else item['duration']
            items.append({'text': text, 'start': round(start, 3), 'duration': round(dur, 3), 'trans': ''})
            texts.append(text)

        # Dịch song song
        translations = translate_batch(texts, target_lang)
        for i, t in enumerate(translations):
            items[i]['trans'] = t

        return jsonify({'transcript': items, 'language': lang_used, 'count': len(items)})

    except VideoUnavailable:
        return jsonify({'error': 'Video không tồn tại hoặc bị ẩn'})
    except TranscriptsDisabled:
        return jsonify({'error': 'Video này đã tắt subtitle'})
    except NoTranscriptFound:
        return jsonify({'error': 'Không tìm thấy subtitle cho video này'})
    except Exception as e:
        return jsonify({'error': f'Lỗi: {str(e)}'})


if __name__ == '__main__':
    print("\n🚀  SubSync sẵn sàng tại  http://localhost:8000\n")
    app.run(debug=True, port=8000)
