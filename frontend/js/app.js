/**
 * 字幕校对工具 — 主逻辑
 */
document.addEventListener('DOMContentLoaded', () => {
  const player = new SubtitlePlayer();
  const editor = new SubtitleEditor();

  let currentTaskId = null;
  let audioUrl = null;

  // DOM
  const $fileInput = document.getElementById('fileInput');
  const $fileName = document.getElementById('fileName');
  const $fileBtn = document.getElementById('fileBtn');
  const $processBtn = document.getElementById('processBtn');
  const $reviewBtn = document.getElementById('reviewBtn');
  const $progressBar = document.getElementById('progressBar');
  const $progressText = document.getElementById('progressText');
  const $emptyState = document.getElementById('emptyState');
  const $mainContent = document.getElementById('mainContent');
  const $bottomBar = document.getElementById('bottomBar');

  // ─── 文件选择 ───

  $fileBtn.addEventListener('click', () => $fileInput.click());

  $fileInput.addEventListener('change', () => {
    const file = $fileInput.files[0];
    if (!file) {
      $fileName.textContent = '';
      $processBtn.disabled = true;
      return;
    }
    // 标记步骤①完成
    $fileBtn.classList.add('step-done');
    $fileBtn.textContent = '✓ 已选择';
    $fileName.textContent = file.name;
    $processBtn.disabled = false;
  });

  // ─── 开始处理 ───

  $processBtn.addEventListener('click', startProcess);

  async function startProcess() {
    const file = $fileInput.files[0];
    if (!file) return;

    // UI 状态：标记步骤②开始
    $processBtn.disabled = true;
    $processBtn.textContent = '处理中...';
    $progressBar.classList.add('active');
    $progressText.textContent = '上传文件中...';
    $reviewBtn.classList.add('btn-hidden');

    try {
      // 上传文件
      const formData = new FormData();
      formData.append('file', file);

      const uploadResp = await fetch('/api/upload', { method: 'POST', body: formData });
      if (!uploadResp.ok) {
        const err = await uploadResp.json();
        throw new Error(err.detail || '上传失败');
      }
      const { task_id } = await uploadResp.json();
      currentTaskId = task_id;

      // 轮询进度
      await pollStatus(task_id);

      // 步骤②完成
      $processBtn.classList.add('step-done');
      $processBtn.textContent = '✓ 已完成';

    } catch (err) {
      $progressText.textContent = `❌ ${err.message}`;
      $processBtn.disabled = false;
      $processBtn.textContent = '开始处理';
      setTimeout(() => $progressBar.classList.remove('active'), 3000);
    }
  }

  async function pollStatus(taskId) {
    while (true) {
      const resp = await fetch(`/api/status/${taskId}`);
      const data = await resp.json();

      $progressText.textContent = data.progress || data.status;

      // "subtitle_done" 也算完成（审校是独立的后续步骤）
      if (data.status === 'completed' || data.status === 'subtitle_done') {
        await loadResult(taskId);
        return;
      }
      if (data.status === 'error') {
        throw new Error(data.error || '处理失败');
      }
      await new Promise(r => setTimeout(r, 2000));
    }
  }

  // ─── 加载结果 ───

  async function loadResult(taskId) {
    const resp = await fetch(`/api/result/${taskId}`);
    if (!resp.ok) throw new Error('获取结果失败');
    const data = await resp.json();

    audioUrl = `/api/audio/${taskId}`;

    // 加载音频
    player.load(audioUrl);

    // 加载字幕和审校
    editor.load(data.segments || [], data.reviews || []);

    // UI 恢复
    $progressBar.classList.remove('active');
    $processBtn.disabled = false;
    $processBtn.textContent = '开始处理';
    $emptyState.classList.add('hidden');
    $mainContent.style.display = 'flex';
    $bottomBar.style.display = 'flex';

    // 显示 LLM 审校按钮
    $reviewBtn.classList.remove('btn-hidden');
    $reviewBtn.disabled = false;
    $reviewBtn.textContent = 'LLM 审校';

    // 注册回调
    editor.onSegmentClick = (time) => player.seekTo(time);

    player.on('timeupdate', (currentTime) => {
      player.updateProgress(currentTime);
      const idx = findSegmentIndex(data.segments, currentTime);
      if (idx >= 0) editor.highlightActive(data.segments[idx].index);
    });

    player.on('loaded', () => {
      player.updateProgress(0);
    });

    // 开启下载
    const $exportBtn = document.getElementById('exportBtn');
    $exportBtn.addEventListener('click', () => {
      const srt = editor._exportSrt();
      const blob = new Blob([srt], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `校对字幕_${taskId}.srt`;
      a.click();
      URL.revokeObjectURL(url);
    });

    // 第一次处理完成时，自动启用导出（不需要 disable）
    $exportBtn.disabled = false;
  }

  // ─── LLM 审校按钮 ───

  $reviewBtn.addEventListener('click', async () => {
    if (!currentTaskId) return;

    // UI：显示加载状态
    $reviewBtn.disabled = true;
    $reviewBtn.textContent = '审校中...';
    $progressBar.classList.add('active');
    $progressText.textContent = '正在 DeepSeek 语义审校...';

    try {
      const resp = await fetch(`/api/review/${currentTaskId}`, { method: 'POST' });
      const data = await resp.json();

      if (data.status === 'failed') {
        throw new Error(data.error || '审校失败');
      }

      // 重新获取结果（包含审校数据）
      const resultResp = await fetch(`/api/result/${currentTaskId}`);
      const resultData = await resultResp.json();

      // 重新加载字幕和审校数据
      editor.load(resultData.segments || [], resultData.reviews || []);
      editor.applyReview();

      $reviewBtn.classList.add('step-done');
      $reviewBtn.textContent = '✓ 已审校';

    } catch (err) {
      $progressText.textContent = `❌ ${err.message}`;
      $reviewBtn.disabled = false;
      $reviewBtn.textContent = 'LLM 审校（重试）';
      setTimeout(() => { if (!$reviewBtn.disabled) $progressBar.classList.remove('active'); }, 3000);
      return;
    }

    $progressBar.classList.remove('active');
  });

  // ─── 工具 ───

  function findSegmentIndex(segments, currentTime) {
    for (let i = segments.length - 1; i >= 0; i--) {
      if (currentTime >= segments[i].start && currentTime < segments[i].end) return i;
    }
    for (let i = segments.length - 1; i >= 0; i--) {
      if (currentTime >= segments[i].start) return i;
    }
    return -1;
  }

  // 阻止浏览器默认拖放打开文件
  document.addEventListener('dragover', (e) => e.preventDefault());
  document.addEventListener('drop', (e) => e.preventDefault());
});
