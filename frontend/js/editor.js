/**
 * 字幕校对引擎 — 左右对照 + 导航 + 右侧修订面板
 */
class SubtitleEditor {
  constructor() {
    // Data
    this.segments = [];
    this.reviews = [];
    this.edited = {};
    this.issueIndices = [];
    this.currentIssueIdx = -1;
    this.reviewApplied = false;

    this.onSegmentClick = null;

    // DOM — Left
    this.$leftList = document.getElementById('leftSubList');

    // DOM — Right
    this.$rightList = document.getElementById('rightSubList');
    this.$rightStatus = document.getElementById('rightStatus');

    // DOM — Right editor panel
    this.$rightEditor = document.getElementById('rightEditor');
    this.$reTitle = document.getElementById('reTitle');
    this.$reOriginal = document.getElementById('reOriginal');
    this.$reIssue = document.getElementById('reIssue');
    this.$reTextarea = document.getElementById('reTextarea');
    this.$reSubmit = document.getElementById('reSubmit');
    this.$reSkip = document.getElementById('reSkip');
    this.$reKeep = document.getElementById('reKeep');
    this.$reClose = document.getElementById('reClose');

    // DOM — Center nav
    this.$prevBtn = document.getElementById('prevBtn');
    this.$nextBtn = document.getElementById('nextBtn');
    this.$issueTotal = document.getElementById('issueTotal');
    this.$issueFixed = document.getElementById('issueFixed');

    // DOM — Bottom
    this.$totalCount = document.getElementById('totalCount');
    this.$exportBtn = document.getElementById('exportBtn');

    this._editingIndex = null;

    // Events
    this.$prevBtn.addEventListener('click', () => this.prevIssue());
    this.$nextBtn.addEventListener('click', () => this.nextIssue());
    this.$reSubmit.addEventListener('click', () => this._submitEdit());
    this.$reSkip.addEventListener('click', () => { this.closeEditor(); this.nextIssue(); });
    this.$reKeep.addEventListener('click', () => this._keepAsIs());
    this.$reClose.addEventListener('click', () => this.closeEditor());
    this.$exportBtn.addEventListener('click', () => this._exportSrt());

    this._initSyncScroll();

    // Keyboard
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') this.closeEditor();
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        if (this.$rightEditor.classList.contains('active')) this._submitEdit();
      }
    });
  }

  // ── 加载原始字幕数据 ──

  load(segments, reviews) {
    this.segments = segments;
    this.reviews = reviews || [];
    this.edited = {};
    this.issueIndices = [];
    this.currentIssueIdx = -1;
    this.reviewApplied = false;
    this.closeEditor();

    this.reviews.forEach(r => {
      if (!r.is_ok) this.issueIndices.push(r.index);
    });

    this.$rightStatus.textContent = '（待审校）';
    this._renderLeft();
    this._renderRight();
    this._updateCounts();

    document.getElementById('bottomBar').style.display = 'flex';
    document.getElementById('mainContent').style.display = 'flex';
    document.querySelector('.empty-state').classList.add('hidden');
  }

  // ── 应用 LLM 审校 ──

  applyReview() {
    if (this.reviewApplied) return;
    this.reviewApplied = true;
    this.$rightStatus.textContent = `（${this.issueIndices.length} 处待修）`;
    this._renderRight();
    this._updateCounts();

    if (this.issueIndices.length > 0) {
      this.currentIssueIdx = 0;
    }
  }

  // ── 同步滚动 ──

  _initSyncScroll() {
    let syncing = false;
    const sync = (from, to) => {
      if (syncing) return;
      syncing = true;
      to.scrollTop = from.scrollTop;
      syncing = false;
    };
    this.$leftList.addEventListener('scroll', () => sync(this.$leftList, this.$rightList));
    this.$rightList.addEventListener('scroll', () => sync(this.$rightList, this.$leftList));
  }

  // ── 渲染左侧 ──

  _renderLeft() {
    this.$leftList.innerHTML = '';
    const reviewMap = {};
    this.reviews.forEach(r => { reviewMap[r.index] = r; });
    this.segments.forEach(seg => {
      const el = this._createItem(seg, 'left', reviewMap);
      this.$leftList.appendChild(el);
    });
  }

  // ── 渲染右侧 ──

  _renderRight() {
    this.$rightList.innerHTML = '';

    if (!this.reviewApplied) {
      const msg = document.createElement('div');
      msg.style.cssText = 'display:flex;align-items:center;justify-content:center;height:100%;color:var(--text-muted);font-size:14px;text-align:center;padding:40px';
      msg.innerHTML = '点击上方「LLM 审校」按钮<br>查看优化结果和待修标记';
      this.$rightList.appendChild(msg);
      return;
    }

    const reviewMap = {};
    this.reviews.forEach(r => { reviewMap[r.index] = r; });
    this.segments.forEach(seg => {
      const el = this._createItem(seg, 'right', reviewMap);
      this.$rightList.appendChild(el);
    });
  }

  // ── 创建字幕条目 ──

  _createItem(seg, side, reviewMap) {
    const div = document.createElement('div');
    div.className = 'sub-item';
    div.dataset.index = seg.index;

    const isEdited = this.edited[seg.index] !== undefined;
    const review = reviewMap ? reviewMap[seg.index] : null;
    const hasIssue = review && !review.is_ok;

    let displayText;
    if (side === 'left') {
      displayText = seg.text;
    } else {
      displayText = isEdited ? this.edited[seg.index] : seg.text;
    }

    // 两侧都标记问题样式（左侧红色边，右侧 badge）
    if (hasIssue && !isEdited) {
      div.classList.add('has-issue');
    }
    if (isEdited) {
      div.classList.add('fixed');
    }

    const idxSpan = document.createElement('span');
    idxSpan.className = 'index';
    idxSpan.textContent = seg.index;

    const timeSpan = document.createElement('span');
    timeSpan.className = 'time';
    timeSpan.textContent = `${this._fmt(seg.start)} → ${this._fmt(seg.end)}`;
    timeSpan.title = `${this._fmtSrt(seg.start)} --> ${this._fmtSrt(seg.end)}`;

    const textSpan = document.createElement('span');
    textSpan.className = 'text';
    if (side === 'right' && isEdited) textSpan.classList.add('edited-text');
    textSpan.textContent = displayText;

    div.append(idxSpan, timeSpan, textSpan);

    // 两侧都显示问题标签
    if (hasIssue && !isEdited) {
      const badge = document.createElement('span');
      badge.className = `issue-badge ${review.severity || 'medium'}`;
      badge.textContent = this._issueLabel(review.issue_type);
      div.appendChild(badge);
    }

    // 点击 → 播到该处；右侧未修项打开编辑器
    div.addEventListener('click', () => {
      if (this.onSegmentClick) this.onSegmentClick(seg.start);
      if (hasIssue && !isEdited) {
        this.openEditor(seg.index);
      }
    });

    return div;
  }

  // ── 高亮 ──

  highlightActive(index) {
    [this.$leftList, this.$rightList].forEach(container => {
      container.querySelectorAll('.sub-item').forEach(el => {
        el.classList.toggle('active', parseInt(el.dataset.index) === index);
      });
    });
    const active = this.$leftList.querySelector('.sub-item.active');
    if (active) active.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }

  // ── 右侧编辑面板 ──

  openEditor(index) {
    const review = this.reviews.find(r => r.index === index);
    const seg = this.segments.find(s => s.index === index);
    if (!review || !seg) return;

    this._editingIndex = index;
    this.$reTitle.textContent = `第 ${index} 条 — ${this._issueLabel(review.issue_type)}`;
    this.$reOriginal.textContent = seg.text;
    this.$reIssue.textContent = review.description || '';
    this.$reTextarea.value = review.suggestion || seg.text;

    this.$rightEditor.classList.add('active');
    this.$reTextarea.focus();
    this.$reTextarea.select();
  }

  closeEditor() {
    this.$rightEditor.classList.remove('active');
    this._editingIndex = null;
  }

  _submitEdit() {
    const idx = this._editingIndex;
    const text = this.$reTextarea.value.trim();
    if (!text || idx === null) return;

    this.edited[idx] = text;

    const pos = this.issueIndices.indexOf(idx);
    if (pos >= 0) this.issueIndices.splice(pos, 1);

    this.closeEditor();
    this._renderLeft();
    this._renderRight();
    this._updateCounts();
    this._enableExportIfDone();

    this.nextIssue();
  }

  /** 不修订：标记为已审（原文不变），从待修列表移除 */
  _keepAsIs() {
    const idx = this._editingIndex;
    if (idx === null) return;

    const seg = this.segments.find(s => s.index === idx);
    if (!seg) return;

    // 用原文标记为"已审"，效果等同修订 ✓
    this.edited[idx] = seg.text;

    const pos = this.issueIndices.indexOf(idx);
    if (pos >= 0) this.issueIndices.splice(pos, 1);

    this.closeEditor();
    this._renderLeft();
    this._renderRight();
    this._updateCounts();
    this._enableExportIfDone();

    this.nextIssue();
  }

  // ── 导航 ──

  nextIssue() {
    if (this.issueIndices.length === 0) return;
    this.currentIssueIdx = (this.currentIssueIdx + 1) % this.issueIndices.length;
    this._scrollToIssue();
  }

  prevIssue() {
    if (this.issueIndices.length === 0) return;
    this.currentIssueIdx = (this.currentIssueIdx - 1 + this.issueIndices.length) % this.issueIndices.length;
    this._scrollToIssue();
  }

  _scrollToIssue() {
    const idx = this.issueIndices[this.currentIssueIdx];
    if (idx === undefined) return;
    const seg = this.segments.find(s => s.index === idx);
    if (seg && this.onSegmentClick) this.onSegmentClick(seg.start);
    this.openEditor(idx);
  }

  // ── 统计 ──

  _updateCounts() {
    const total = this.issueIndices.length + Object.keys(this.edited).length;
    this.$issueTotal.textContent = total;
    this.$issueFixed.textContent = Object.keys(this.edited).length;
    this.$totalCount.textContent = this.segments.length;
  }

  _enableExportIfDone() {
    if (this.issueIndices.length === 0 && Object.keys(this.edited).length > 0) {
      this.$exportBtn.disabled = false;
    }
  }

  // ── 导出 SRT ──

  _exportSrt() {
    const lines = [];
    let seq = 0;
    this.segments.forEach(seg => {
      const text = this.edited[seg.index] ?? seg.text;
      if (!text.trim()) return;
      seq++;
      lines.push(String(seq));
      lines.push(`${this._fmtSrt(seg.start)} --> ${this._fmtSrt(seg.end)}`);
      lines.push(text);
      lines.push('');
    });
    return lines.join('\n');
  }

  // ── 工具 ──

  _fmt(sec) {
    if (!sec && sec !== 0) return '00:00';
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
  }

  _fmtSrt(sec) {
    if (!sec && sec !== 0) return '00:00:00,000';
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = Math.floor(sec % 60);
    const ms = Math.floor((sec - Math.floor(sec)) * 1000);
    return `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')},${String(ms).padStart(3,'0')}`;
  }

  _issueLabel(type) {
    const map = {
      stt_error: 'STT错误',
      unclear: '语义不通',
      audio_quality: '音频异常',
      speaker_mistake: '口误',
      homophone_error: '同音错',
    };
    return map[type] || '待审';
  }

  getEditedCount() { return Object.keys(this.edited).length; }
  getIssueCount() { return this.issueIndices.length; }
}
