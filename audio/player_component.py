"""
Audio Player Component for IPO Bulletin Posts.
Renders accessible HTML/CSS/JS audio player supporting:
- Play / Pause toggle
- Seek +/- 15 seconds
- Variable speed controls (0.75x, 1x, 1.25x, 1.5x, 2x)
- Duration pill: 'Listen · N min'
- Voice toggle (Male / Female)
- Persistent user preference (localStorage)
- Automatic fallback to browser Web Speech API when no MP3 audio file is present.
"""
from __future__ import annotations

import math
from typing import Optional


def render_audio_player_html(
    post_id: int,
    audio_url: str = "",
    title: str = "",
    duration_seconds: int = 180,
    text_content: str = "",
) -> str:
    """Generates the embedded player block for WordPress post templates."""
    min_count = max(1, math.ceil(duration_seconds / 60))
    clean_title = title.replace('"', '&quot;')
    safe_text = text_content[:2000].replace('"', '\\"').replace("\n", " ").replace("'", "\\'")

    return f"""<!-- IPO Bulletin Audio Player Component -->
<div class="ipob-audio-player" id="ipob-audio-{post_id}" data-post-id="{post_id}" data-audio-url="{audio_url}">
  <style>
    .ipob-audio-player {{
      margin: 20px 0 28px 0;
      padding: 14px 18px;
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-left: 4px solid #0284c7;
      border-radius: 8px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      color: #0f172a;
    }}
    .ipob-audio-header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 12px;
    }}
    .ipob-audio-pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 0.88rem;
      font-weight: 600;
      color: #0284c7;
    }}
    .ipob-audio-pill svg {{
      width: 18px;
      height: 18px;
      fill: currentColor;
    }}
    .ipob-audio-controls {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}
    .ipob-btn {{
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 6px 12px;
      font-size: 0.82rem;
      font-weight: 500;
      color: #334155;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      transition: background 0.15s, border-color 0.15s;
    }}
    .ipob-btn:hover {{
      background: #f1f5f9;
      border-color: #94a3b8;
    }}
    .ipob-btn-primary {{
      background: #0284c7;
      color: #ffffff;
      border-color: #0284c7;
    }}
    .ipob-btn-primary:hover {{
      background: #0369a1;
      border-color: #0369a1;
    }}
    .ipob-audio-progress-wrap {{
      display: flex;
      align-items: center;
      gap: 10px;
      margin-top: 6px;
    }}
    .ipob-progress-bar {{
      flex: 1;
      height: 6px;
      background: #e2e8f0;
      border-radius: 3px;
      position: relative;
      cursor: pointer;
    }}
    .ipob-progress-fill {{
      height: 100%;
      background: #0284c7;
      border-radius: 3px;
      width: 0%;
    }}
    .ipob-time-display {{
      font-size: 0.78rem;
      color: #64748b;
      min-width: 75px;
      text-align: right;
    }}
    .ipob-select {{
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 5px 8px;
      font-size: 0.8rem;
      color: #334155;
      cursor: pointer;
    }}
  </style>

  <div class="ipob-audio-header">
    <div class="ipob-audio-pill">
      <svg viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 14.5v-9l6 4.5-6 4.5z"/></svg>
      <span>Listen to article · {min_count} min</span>
    </div>

    <div class="ipob-audio-controls">
      <button class="ipob-btn ipob-btn-primary ipob-play-toggle" aria-label="Play or Pause">
        <span class="ipob-play-label">Play</span>
      </button>

      <button class="ipob-btn ipob-skip-back" title="Rewind 15 seconds" aria-label="Rewind 15s">-15s</button>
      <button class="ipob-btn ipob-skip-forward" title="Fast forward 15 seconds" aria-label="Forward 15s">+15s</button>

      <select class="ipob-select ipob-speed-select" aria-label="Playback speed" title="Playback Speed">
        <option value="0.75">0.75x</option>
        <option value="1.0" selected>1.0x</option>
        <option value="1.25">1.25x</option>
        <option value="1.5">1.5x</option>
        <option value="2.0">2.0x</option>
      </select>

      <select class="ipob-select ipob-voice-select" aria-label="Voice gender preference" title="Voice Choice">
        <option value="female" selected>Female</option>
        <option value="male">Male</option>
      </select>
    </div>
  </div>

  <div class="ipob-audio-progress-wrap">
    <div class="ipob-progress-bar" role="slider" aria-label="Seek time" aria-valuenow="0" aria-valuemin="0" aria-valuemax="100">
      <div class="ipob-progress-fill"></div>
    </div>
    <span class="ipob-time-display">0:00 / {min_count}:00</span>
  </div>

  <audio class="ipob-audio-element" preload="none" src="{audio_url}"></audio>

  <script>
  (function() {{
    const root = document.getElementById('ipob-audio-{post_id}');
    if (!root) return;

    const audio = root.querySelector('.ipob-audio-element');
    const playBtn = root.querySelector('.ipob-play-toggle');
    const playLabel = root.querySelector('.ipob-play-label');
    const skipBack = root.querySelector('.ipob-skip-back');
    const skipFwd = root.querySelector('.ipob-skip-forward');
    const speedSel = root.querySelector('.ipob-speed-select');
    const voiceSel = root.querySelector('.ipob-voice-select');
    const progBar = root.querySelector('.ipob-progress-bar');
    const progFill = root.querySelector('.ipob-progress-fill');
    const timeDisp = root.querySelector('.ipob-time-display');
    const textFallback = "{safe_text}";

    // Restore user speed & voice preferences
    const savedSpeed = localStorage.getItem('ipob_audio_speed');
    if (savedSpeed && speedSel) {{
      speedSel.value = savedSpeed;
      if (audio) audio.playbackRate = parseFloat(savedSpeed);
    }}
    const savedVoice = localStorage.getItem('ipob_audio_voice');
    if (savedVoice && voiceSel) {{
      voiceSel.value = savedVoice;
    }}

    function formatTime(s) {{
      const mins = Math.floor(s / 60);
      const secs = Math.floor(s % 60);
      return mins + ':' + (secs < 10 ? '0' : '') + secs;
    }}

    let isSynthesizing = false;

    playBtn.addEventListener('click', function() {{
      if (audio && audio.getAttribute('src')) {{
        if (audio.paused) {{
          audio.play().catch(function(e) {{ console.log('Audio playback error', e); }});
          playLabel.textContent = 'Pause';
        }} else {{
          audio.pause();
          playLabel.textContent = 'Play';
        }}
      }} else if ('speechSynthesis' in window) {{
        // Browser Speech API fallback
        if (window.speechSynthesis.speaking) {{
          if (window.speechSynthesis.paused) {{
            window.speechSynthesis.resume();
            playLabel.textContent = 'Pause';
          }} else {{
            window.speechSynthesis.pause();
            playLabel.textContent = 'Play';
          }}
        }} else {{
          const utter = new SpeechSynthesisUtterance(textFallback);
          utter.rate = parseFloat(speedSel ? speedSel.value : 1.0);
          utter.lang = 'en-IN';
          utter.onend = function() {{ playLabel.textContent = 'Play'; }};
          window.speechSynthesis.speak(utter);
          playLabel.textContent = 'Pause';
        }}
      }}
    }});

    if (skipBack && audio) {{
      skipBack.addEventListener('click', function() {{
        audio.currentTime = Math.max(0, audio.currentTime - 15);
      }});
    }}

    if (skipFwd && audio) {{
      skipFwd.addEventListener('click', function() {{
        audio.currentTime = Math.min(audio.duration || 9999, audio.currentTime + 15);
      }});
    }}

    if (speedSel) {{
      speedSel.addEventListener('change', function() {{
        const rate = parseFloat(this.value);
        if (audio) audio.playbackRate = rate;
        localStorage.setItem('ipob_audio_speed', this.value);
      }});
    }}

    if (voiceSel) {{
      voiceSel.addEventListener('change', function() {{
        localStorage.setItem('ipob_audio_voice', this.value);
      }});
    }}

    if (audio) {{
      audio.addEventListener('timeupdate', function() {{
        if (!audio.duration) return;
        const pct = (audio.currentTime / audio.duration) * 100;
        progFill.style.width = pct + '%';
        timeDisp.textContent = formatTime(audio.currentTime) + ' / ' + formatTime(audio.duration);
      }});

      audio.addEventListener('ended', function() {{
        playLabel.textContent = 'Play';
        progFill.style.width = '0%';
      }});
    }}

    if (progBar && audio) {{
      progBar.addEventListener('click', function(e) {{
        if (!audio.duration) return;
        const rect = progBar.getBoundingClientRect();
        const pos = (e.clientX - rect.left) / rect.width;
        audio.currentTime = pos * audio.duration;
      }});
    }}
  }})();
  </script>
</div>
<!-- /IPO Bulletin Audio Player Component -->
"""
