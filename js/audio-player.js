/**
 * Izaline Book Collection — Unified Companion Audio Player & Inline 45s Preview Engine
 * Features:
 * - Single shared <audio> element (zero eager bandwidth storms)
 * - Per-book localStorage resume (track, timestamp, playback speed)
 * - Lock-screen & headphone controls via Media Session API
 * - Auto-advance on track end + onplay/onpause OS state sync + user-visible onerror retry
 * - Keyboard-accessible <button> track rows + aria-current + aria-label
 * - Standardized Umami analytics ({ book, track } + audio-complete)
 * - Inline 45-second preview player for homepage & book landing pages (`[data-preview-audio]`)
 */
(function () {
  'use strict';

  function fmtTime(sec) {
    if (!isFinite(sec) || sec < 0) return '0:00';
    var total = Math.floor(sec);
    var h = Math.floor(total / 3600);
    var m = Math.floor((total % 3600) / 60);
    var s = total % 60;
    if (h > 0) {
      return h + ':' + String(m).padStart(2, '0') + ':' + String(s).padStart(2, '0');
    }
    return m + ':' + String(s).padStart(2, '0');
  }

  function trackUmami(name, payload) {
    if (window.umami && typeof window.umami.track === 'function') {
      try {
        window.umami.track(name, payload);
      } catch (e) {}
    }
  }

  // --- 1. Full Companion Audiobook Portal Controller ---
  function initBookPortal() {
    var configEl = document.getElementById('izaline-audio-config');
    if (!configEl) return;

    var cfg;
    try {
      cfg = JSON.parse(configEl.textContent || '{}');
    } catch (e) {
      return;
    }

    var audio = document.getElementById('main-audio');
    var tracklistEl = document.getElementById('chapter-tracklist');
    var playBtn = document.getElementById('play-btn');
    var playIcon = document.getElementById('play-icon');
    var pauseIcon = document.getElementById('pause-icon');
    var prevBtn = document.getElementById('prev-track-btn');
    var nextBtn = document.getElementById('next-track-btn');
    var skipBackBtn = document.getElementById('skip-back-btn');
    var skipFwdBtn = document.getElementById('skip-fwd-btn');
    var seekBar = document.getElementById('seek-bar');
    var curTimeEl = document.getElementById('cur-time');
    var durTimeEl = document.getElementById('dur-time');
    var trackTitleEl = document.getElementById('player-track-title');
    var trackSubEl = document.getElementById('player-track-sub');
    var speedBtn = document.getElementById('speed-btn');
    var startBtn = document.getElementById('hero-start-btn');
    var errorBanner = document.getElementById('player-error');
    var errorMsgEl = document.getElementById('player-error-msg');
    var retryBtn = document.getElementById('player-retry-btn');
    var resumePill = document.getElementById('resume-pill');

    if (!audio || !tracklistEl) return;

    var storageKey = 'izaline_audio_state_v1_' + cfg.slug;
    var speeds = Array.isArray(cfg.speeds) && cfg.speeds.length ? cfg.speeds : [0.85, 1.0, 1.15];
    var speedIdx = speeds.indexOf(cfg.default_speed || 1.0);
    if (speedIdx === -1) speedIdx = 0;

    var tracks = cfg.tracks || [];
    var editions = cfg.editions || [];
    var parts = cfg.parts || [];
    var activePart = 'all';
    var currentItem = null; // { kind: 'track'|'edition', index: number, data: obj }
    var lastSaveSec = 0;
    var pendingSeekSec = 0;

    function loadSavedState() {
      try {
        var raw = localStorage.getItem(storageKey);
        return raw ? JSON.parse(raw) : null;
      } catch (e) {
        return null;
      }
    }

    function saveState(force) {
      if (!currentItem) return;
      var nowSec = Math.floor(audio.currentTime || 0);
      if (!force && Math.abs(nowSec - lastSaveSec) < 4) return;
      lastSaveSec = nowSec;
      try {
        localStorage.setItem(
          storageKey,
          JSON.stringify({
            kind: currentItem.kind,
            index: currentItem.index,
            file: currentItem.data.file,
            title: currentItem.data.title,
            time: nowSec,
            speed: speeds[speedIdx]
          })
        );
      } catch (e) {}
    }

    function showError(msg) {
      if (errorBanner && errorMsgEl) {
        errorMsgEl.textContent = msg;
        errorBanner.classList.remove('hidden');
      }
    }

    function clearError() {
      if (errorBanner) errorBanner.classList.add('hidden');
    }

    function updatePlayUi(isPlaying) {
      if (playIcon) playIcon.classList.toggle('hidden', isPlaying);
      if (pauseIcon) pauseIcon.classList.toggle('hidden', !isPlaying);
      if (playBtn) {
        playBtn.setAttribute('aria-label', isPlaying ? 'Pause audio' : 'Play audio');
        playBtn.setAttribute('aria-pressed', String(isPlaying));
      }
      if ('mediaSession' in navigator) {
        try {
          navigator.mediaSession.playbackState = isPlaying ? 'playing' : 'paused';
        } catch (e) {}
      }
    }

    function updateSpeedUi() {
      var rate = speeds[speedIdx];
      audio.playbackRate = rate;
      if (speedBtn) {
        var txt = rate === 1 ? '1.0×' : rate + '×';
        speedBtn.textContent = txt;
        speedBtn.setAttribute('aria-label', 'Playback speed ' + txt + ', click to change');
      }
    }

    function updateMediaSession(item) {
      if (!('mediaSession' in navigator) || !window.MediaMetadata) return;
      try {
        navigator.mediaSession.metadata = new MediaMetadata({
          title: item.data.title,
          artist: cfg.author || 'Izaline Book Collection',
          album: cfg.book_title || cfg.slug,
          artwork: cfg.cover_url
            ? [{ src: cfg.cover_url, sizes: '480x720', type: 'image/webp' }]
            : []
        });
        navigator.mediaSession.setActionHandler('play', function () {
          audio.play().catch(function () {});
        });
        navigator.mediaSession.setActionHandler('pause', function () {
          audio.pause();
        });
        navigator.mediaSession.setActionHandler('seekbackward', function (d) {
          skipBy(-(d && d.seekOffset ? d.seekOffset : 15));
        });
        navigator.mediaSession.setActionHandler('seekforward', function (d) {
          skipBy(d && d.seekOffset ? d.seekOffset : 15);
        });
        navigator.mediaSession.setActionHandler('previoustrack', function () {
          stepTrack(-1);
        });
        navigator.mediaSession.setActionHandler('nexttrack', function () {
          stepTrack(1);
        });
      } catch (e) {}
    }

    function highlightActiveRows() {
      var rows = document.querySelectorAll('[data-audio-row]');
      for (var i = 0; i < rows.length; i++) {
        var row = rows[i];
        var isCurrent =
          currentItem &&
          row.getAttribute('data-kind') === currentItem.kind &&
          Number(row.getAttribute('data-index')) === currentItem.index;
        row.classList.toggle('border-amber-500/70', Boolean(isCurrent));
        row.classList.toggle('bg-amber-500/10', Boolean(isCurrent));
        row.classList.toggle('border-slate-800', !isCurrent);
        row.setAttribute('aria-current', isCurrent ? 'true' : 'false');
      }
    }

    function selectAndPlay(kind, index, startSec, autoPlay) {
      var list = kind === 'edition' ? editions : tracks;
      if (index < 0 || index >= list.length) return;
      var data = list[index];

      // Clicking the already-active row toggles play/pause instead of restarting from 0:00
      if (
        autoPlay &&
        !startSec &&
        currentItem &&
        currentItem.kind === kind &&
        currentItem.index === index &&
        audio.src
      ) {
        togglePlayPause();
        return;
      }

      clearError();
      currentItem = { kind: kind, index: index, data: data };
      pendingSeekSec = startSec || 0;

      var srcUrl = cfg.base_url.replace(/\/+$/, '') + '/' + data.file;
      audio.src = srcUrl;
      audio.playbackRate = speeds[speedIdx];

      if (trackTitleEl) trackTitleEl.textContent = data.title;
      if (trackSubEl) trackSubEl.textContent = data.subtitle || cfg.book_title || '';
      if (durTimeEl && data.dur) durTimeEl.textContent = data.dur;
      if (curTimeEl) curTimeEl.textContent = fmtTime(pendingSeekSec);
      if (seekBar) seekBar.value = 0;

      highlightActiveRows();
      updateMediaSession(currentItem);
      saveState(true);

      if (startBtn && kind === 'track') {
        startBtn.textContent = 'Resume ' + (cfg.unit_label || 'Chapter') + ' ' + data.id;
      }

      if (autoPlay) {
        var p = audio.play();
        if (p && typeof p.then === 'function') {
          p.then(function () {
            updatePlayUi(true);
            trackUmami('audio-play', { book: cfg.slug, track: data.file });
          }).catch(function () {
            updatePlayUi(false);
            showError('Playback was blocked or interrupted. Tap Play to try again.');
          });
        }
      }
    }

    function togglePlayPause() {
      if (!currentItem) {
        selectAndPlay('track', 0, 0, true);
        return;
      }
      clearError();
      if (audio.paused) {
        var p = audio.play();
        if (p && typeof p.then === 'function') {
          p.then(function () {
            updatePlayUi(true);
          }).catch(function () {
            updatePlayUi(false);
            showError('Could not resume playback. Check your connection and tap Retry.');
          });
        }
      } else {
        audio.pause();
      }
    }

    function skipBy(deltaSec) {
      if (!audio.duration || !isFinite(audio.duration)) return;
      audio.currentTime = Math.max(0, Math.min(audio.duration, audio.currentTime + deltaSec));
      saveState(true);
    }

    function stepTrack(delta) {
      if (!currentItem) {
        selectAndPlay('track', 0, 0, true);
        return;
      }
      if (currentItem.kind === 'track') {
        var nextIdx = currentItem.index + delta;
        if (nextIdx >= 0 && nextIdx < tracks.length) {
          selectAndPlay('track', nextIdx, 0, true);
        }
      }
    }

    function renderTracklist() {
      tracklistEl.textContent = '';

      function buildRow(item, idx) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.setAttribute('data-audio-row', '1');
        btn.setAttribute('data-kind', 'track');
        btn.setAttribute('data-index', String(idx));
        btn.className =
          'w-full text-left p-4 rounded-xl bg-nordic-900/90 hover:bg-nordic-800 border border-slate-800 hover:border-amber-500/40 transition-all flex items-center gap-3.5 group min-h-[60px]';

        var badge = document.createElement('span');
        badge.className =
          'w-10 h-10 rounded-full bg-nordic-950 border border-slate-700 group-hover:border-amber-500/60 flex items-center justify-center text-xs font-mono font-bold text-amber-400 shrink-0';
        badge.textContent = String(item.id).padStart(2, '0');

        var textWrap = document.createElement('span');
        textWrap.className = 'flex-grow min-w-0 space-y-0.5';

        var titleSpan = document.createElement('span');
        titleSpan.className =
          'block text-sm sm:text-base font-semibold text-white group-hover:text-amber-300 transition-colors leading-snug break-words';
        titleSpan.setAttribute('lang', 'da');
        titleSpan.textContent = item.title;

        var subSpan = document.createElement('span');
        subSpan.className = 'block text-xs text-slate-400 leading-snug break-words';
        subSpan.textContent = item.subtitle || '';

        textWrap.appendChild(titleSpan);
        if (item.subtitle) textWrap.appendChild(subSpan);

        var durSpan = document.createElement('span');
        durSpan.className = 'text-xs font-mono text-slate-400 shrink-0 pl-2';
        durSpan.textContent = item.dur || '';

        btn.appendChild(badge);
        btn.appendChild(textWrap);
        btn.appendChild(durSpan);

        btn.addEventListener('click', function () {
          selectAndPlay('track', idx, 0, true);
        });
        return btn;
      }

      if (parts.length > 1) {
        for (var p = 0; p < parts.length; p++) {
          var partObj = parts[p];
          if (activePart !== 'all' && String(partObj.part) !== String(activePart)) continue;
          var heading = document.createElement('h3');
          heading.className =
            'text-xs uppercase tracking-widest text-amber-400 font-semibold pt-4 first:pt-0 pb-1';
          heading.setAttribute('lang', 'da');
          heading.textContent = partObj.heading;
          tracklistEl.appendChild(heading);

          for (var i = 0; i < tracks.length; i++) {
            if (tracks[i].part === partObj.part) {
              tracklistEl.appendChild(buildRow(tracks[i], i));
            }
          }
        }
      } else {
        for (var t = 0; t < tracks.length; t++) {
          tracklistEl.appendChild(buildRow(tracks[t], t));
        }
      }
      highlightActiveRows();
    }

    // Wire edition cards if present
    document.querySelectorAll('[data-edition-index]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var idx = Number(btn.getAttribute('data-edition-index'));
        selectAndPlay('edition', idx, 0, true);
      });
    });

    // Wire part filter tabs if present
    document.querySelectorAll('[data-part-filter]').forEach(function (tab) {
      tab.addEventListener('click', function () {
        activePart = tab.getAttribute('data-part-filter') || 'all';
        document.querySelectorAll('[data-part-filter]').forEach(function (b) {
          var active = b === tab;
          b.setAttribute('aria-pressed', String(active));
          b.className = active
            ? 'px-3.5 py-2 rounded-lg bg-amber-500 text-slate-950 font-bold text-xs transition-all min-h-[40px]'
            : 'px-3.5 py-2 rounded-lg bg-nordic-900 hover:bg-nordic-800 border border-slate-700 text-slate-300 font-medium text-xs transition-all min-h-[40px]';
        });
        renderTracklist();
      });
    });

    // Audio event listeners
    audio.addEventListener('loadedmetadata', function () {
      if (isFinite(audio.duration)) {
        if (durTimeEl) durTimeEl.textContent = fmtTime(audio.duration);
        if (pendingSeekSec > 0 && pendingSeekSec < audio.duration - 2) {
          audio.currentTime = pendingSeekSec;
        }
        pendingSeekSec = 0;
      }
      audio.playbackRate = speeds[speedIdx];
    });

    audio.addEventListener('timeupdate', function () {
      if (isFinite(audio.duration) && audio.duration > 0) {
        if (seekBar) seekBar.value = String((audio.currentTime / audio.duration) * 100);
        if (curTimeEl) curTimeEl.textContent = fmtTime(audio.currentTime);
        saveState(false);
      }
    });

    audio.addEventListener('play', function () {
      updatePlayUi(true);
    });

    audio.addEventListener('pause', function () {
      updatePlayUi(false);
      saveState(true);
    });

    audio.addEventListener('ended', function () {
      updatePlayUi(false);
      if (currentItem) {
        trackUmami('audio-complete', { book: cfg.slug, track: currentItem.data.file });
        if (currentItem.kind === 'track' && currentItem.index + 1 < tracks.length) {
          selectAndPlay('track', currentItem.index + 1, 0, true);
          return;
        }
      }
      var reviewBanner = document.getElementById('post-listen-review');
      if (reviewBanner) reviewBanner.classList.remove('hidden');
    });

    audio.addEventListener('error', function () {
      updatePlayUi(false);
      showError('Audio stream could not load. Please check your internet connection and tap Retry.');
    });

    if (playBtn) playBtn.addEventListener('click', togglePlayPause);
    if (prevBtn) prevBtn.addEventListener('click', function () { stepTrack(-1); });
    if (nextBtn) nextBtn.addEventListener('click', function () { stepTrack(1); });
    if (skipBackBtn) skipBackBtn.addEventListener('click', function () { skipBy(-15); });
    if (skipFwdBtn) skipFwdBtn.addEventListener('click', function () { skipBy(15); });

    if (seekBar) {
      seekBar.addEventListener('input', function () {
        if (isFinite(audio.duration) && audio.duration > 0) {
          audio.currentTime = (Number(seekBar.value) / 100) * audio.duration;
        }
      });
    }

    if (speedBtn) {
      speedBtn.addEventListener('click', function () {
        speedIdx = (speedIdx + 1) % speeds.length;
        updateSpeedUi();
        saveState(true);
      });
    }

    if (retryBtn) {
      retryBtn.addEventListener('click', function () {
        if (currentItem) {
          selectAndPlay(currentItem.kind, currentItem.index, Math.floor(audio.currentTime || 0), true);
        } else {
          selectAndPlay('track', 0, 0, true);
        }
      });
    }

    if (startBtn) {
      startBtn.addEventListener('click', function () {
        var saved = loadSavedState();
        if (saved && typeof saved.index === 'number') {
          selectAndPlay(saved.kind || 'track', saved.index, saved.time || 0, true);
        } else {
          selectAndPlay('track', 0, 0, true);
        }
      });
    }

    // Restore saved speed & resume pill on load (without auto-playing)
    var savedState = loadSavedState();
    if (savedState && savedState.speed) {
      var savedIdx = speeds.indexOf(savedState.speed);
      if (savedIdx !== -1) speedIdx = savedIdx;
    }
    updateSpeedUi();
    renderTracklist();

    if (savedState && typeof savedState.index === 'number' && savedState.title) {
      if (resumePill) {
        resumePill.textContent = 'Resume: ' + savedState.title + ' • ' + fmtTime(savedState.time || 0);
        resumePill.classList.remove('hidden');
        resumePill.addEventListener('click', function () {
          selectAndPlay(savedState.kind || 'track', savedState.index, savedState.time || 0, true);
        });
      }
      if (startBtn && savedState.kind === 'track') {
        var unitNum = tracks[savedState.index] ? tracks[savedState.index].id : 1;
        startBtn.textContent = 'Resume ' + (cfg.unit_label || 'Chapter') + ' ' + unitNum;
      }
    }
  }

  // --- 2. Inline 45-Second Preview Player (Homepage & /books/<slug>/) ---
  function initInlinePreviews() {
    var buttons = document.querySelectorAll('[data-preview-audio]');
    if (!buttons.length) return;

    var previewAudio = new Audio();
    previewAudio.preload = 'none';
    var activeBtn = null;
    var PREVIEW_MAX_SEC = 45;

    function resetBtn(btn) {
      if (!btn) return;
      btn.setAttribute('aria-pressed', 'false');
      var label = btn.getAttribute('data-preview-idle') || 'Listen 45s Preview';
      var span = btn.querySelector('[data-preview-text]');
      if (span) span.textContent = label;
    }

    previewAudio.addEventListener('timeupdate', function () {
      if (!activeBtn) return;
      var rem = Math.max(0, Math.ceil(PREVIEW_MAX_SEC - previewAudio.currentTime));
      var span = activeBtn.querySelector('[data-preview-text]');
      if (span) span.textContent = 'Pause Preview (' + rem + 's)';
      if (previewAudio.currentTime >= PREVIEW_MAX_SEC) {
        previewAudio.pause();
        previewAudio.currentTime = 0;
        resetBtn(activeBtn);
        activeBtn = null;
      }
    });

    previewAudio.addEventListener('ended', function () {
      resetBtn(activeBtn);
      activeBtn = null;
    });

    previewAudio.addEventListener('error', function () {
      if (activeBtn) {
        var span = activeBtn.querySelector('[data-preview-text]');
        if (span) span.textContent = 'Audio unavailable — open player';
        activeBtn.setAttribute('aria-pressed', 'false');
        activeBtn = null;
      }
    });

    buttons.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var url = btn.getAttribute('data-preview-audio');
        var book = btn.getAttribute('data-preview-book') || '';
        if (!url) return;

        if (activeBtn === btn && !previewAudio.paused) {
          previewAudio.pause();
          resetBtn(btn);
          activeBtn = null;
          return;
        }

        if (activeBtn && activeBtn !== btn) {
          resetBtn(activeBtn);
        }

        activeBtn = btn;
        btn.setAttribute('aria-pressed', 'true');
        var span = btn.querySelector('[data-preview-text]');
        if (span) span.textContent = 'Loading preview...';

        if (previewAudio.src !== url) {
          previewAudio.src = url;
        }
        previewAudio.currentTime = 0;
        previewAudio.play().then(function () {
          if (span) span.textContent = 'Pause Preview (45s)';
          trackUmami('audio-preview-play', { book: book });
        }).catch(function () {
          resetBtn(btn);
          activeBtn = null;
        });
      });
    });
  }

  function init() {
    initBookPortal();
    initInlinePreviews();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
