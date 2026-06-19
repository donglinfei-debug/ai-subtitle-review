/**
 * 音频播放器 — 精简引擎
 * 职责：Audio 管理、播放控制、进度回调
 */
class SubtitlePlayer {
  constructor() {
    this.audio = new Audio();
    this.audio.preload = 'auto';
    this._callbacks = { timeupdate: null, loaded: null, end: null };

    // DOM
    this._dragging = false;      // 正在拖动中
    this._holdPosition = false;  // 拖动结束后保持位置（等待 seek 完成）
    this._dragTarget = 0;        // 用户拖到的百分比值
    this._holdTimer = null;      // 安全兜底计时器

    this.$playBtn = document.getElementById('playBtn');
    this.$progress = document.getElementById('progressSlider');
    this.$currentTime = document.getElementById('currentTime');
    this.$totalTime = document.getElementById('totalTime');
    this.$speed = document.getElementById('speedSelect');
    this.$playerSection = document.getElementById('playerSection');

    // Events
    this.audio.addEventListener('timeupdate', () => this._emit('timeupdate', this.audio.currentTime));
    this.audio.addEventListener('loadedmetadata', () => this._onLoad());
    this.audio.addEventListener('ended', () => { this.$playBtn.textContent = '▶'; this._emit('end'); });
    // seeked = 音频真正跳转完成 → 释放滑块（快速路径）
    this.audio.addEventListener('seeked', () => {
      this._dragging = false;
      this._holdPosition = false;
      if (this._holdTimer) { clearTimeout(this._holdTimer); this._holdTimer = null; }
    });

    this.$playBtn.addEventListener('click', () => this.toggle());
    this.$progress.addEventListener('input', (e) => {
      this._dragging = true;
      this._holdPosition = true;
      this._dragTarget = parseFloat(e.target.value);
      if (this._holdTimer) { clearTimeout(this._holdTimer); this._holdTimer = null; }
      const dur = this.audio.duration || 0;
      if (dur > 0) this.audio.currentTime = (this._dragTarget / 100) * dur;
    });
    // change = 用户松开鼠标 → 结束拖动状态但保持位置等待 seeked
    // 安全兜底：2 秒后无论 seeked 是否触发都释放
    this.$progress.addEventListener('change', () => {
      this._dragging = false;
      // _holdPosition 保持 true
      if (this._holdTimer) clearTimeout(this._holdTimer);
      this._holdTimer = setTimeout(() => {
        this._holdPosition = false;
        this._holdTimer = null;
      }, 2000);
    });
    this.$speed.addEventListener('change', (e) => {
      this.audio.playbackRate = parseFloat(e.target.value);
    });
  }

  /** 挂载事件监听 */
  on(event, fn) { this._callbacks[event] = fn; }

  _emit(event, ...args) { if (this._callbacks[event]) this._callbacks[event](...args); }

  /** 加载音频（完整预加载为 Blob，确保可随意 seek） */
  load(audioUrl) {
    this.$playerSection.classList.remove('hidden');
    this.$playBtn.disabled = false;
    this.$progress.disabled = false;
    this.$playBtn.textContent = '▶';
    this.$progress.value = 0;

    fetch(audioUrl)
      .then(res => res.blob())
      .then(blob => {
        this.audio.src = URL.createObjectURL(blob);
        this.audio.load();
      })
      .catch(err => {
        console.warn('Blob 预加载失败，降级为直接播放', err);
        this.audio.src = audioUrl;
        this.audio.load();
      });
  }

  /** 播放/暂停切换 */
  toggle() {
    if (this.audio.paused) {
      this.audio.play().catch(() => {});
      this.$playBtn.textContent = '⏸';
    } else {
      this.audio.pause();
      this.$playBtn.textContent = '▶';
    }
  }

  /** 跳转到指定时间 */
  seekTo(time) {
    this.audio.currentTime = time;
    if (this.audio.paused) {
      this.audio.play().catch(() => {});
      this.$playBtn.textContent = '⏸';
    }
  }

  _onLoad() {
    const dur = this.audio.duration || 0;
    this.$totalTime.textContent = this._fmt(dur);
    this._emit('loaded', dur);
  }

  /** 更新进度条：拖拽中用拖拽目标值，seek 中用已计算的百分比，正常用 currentTime */
  updateProgress(currentTime) {
    const dur = this.audio.duration || 0;
    if (this._dragging || this._holdPosition) {
      // 拖拽中或 seek 未完成 → 保持用户拖到的位置不变
      this.$progress.value = this._dragTarget || 0;
    } else if (dur > 0) {
      this.$progress.value = (currentTime / dur) * 100;
    }
    this.$currentTime.textContent = this._fmt(currentTime);
  }

  _fmt(sec) {
    if (!sec || isNaN(sec)) return '00:00';
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
  }
}
