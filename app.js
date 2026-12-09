const codeInput = document.getElementById('codeInput');
const fileInput = document.getElementById('fileInput');
const analyzeBtn = document.getElementById('analyzeBtn');
const charCount = document.getElementById('charCount');
const toast = document.getElementById('toast');
let selectedFile = null;
let latestResult = null;

function showToast(message) {
  toast.textContent = message;
  toast.classList.add('show');
  setTimeout(() => toast.classList.remove('show'), 2600);
}
codeInput.addEventListener('input', () => charCount.textContent = `${codeInput.value.length.toLocaleString()} characters`);
fileInput.addEventListener('change', async () => {
  const file = fileInput.files[0];
  if (!file) return;
  selectedFile = file;
  document.getElementById('fileLabel').textContent = file.name;
  codeInput.value = await file.text();
  charCount.textContent = `${codeInput.value.length.toLocaleString()} characters`;
  showToast(`${file.name} loaded`);
});

document.getElementById('sampleBtn').addEventListener('click', () => {
  selectedFile = null;
  fileInput.value = '';
  document.getElementById('fileLabel').textContent = 'sample_vulnerable.py';
  codeInput.value = `import os

password = "admin123"

def greet(name, items=[]):
    try:
        query = "SELECT * FROM users WHERE name = '" + name + "'"
        print(query)
        result = eval(name)
    except:
        pass
    items.append(name)
    return items

# TODO: improve input validation
greet("guest")`;
  charCount.textContent = `${codeInput.value.length} characters`;
});

analyzeBtn.addEventListener('click', async () => {
  if (!codeInput.value.trim() && !selectedFile) return showToast('Paste code or upload a file first.');
  const data = new FormData();
  data.append('code', codeInput.value);
  data.append('filename', selectedFile?.name || document.getElementById('fileLabel').textContent);
  if (selectedFile) data.append('file', selectedFile);
  analyzeBtn.disabled = true;
  analyzeBtn.innerHTML = '<span>◌</span> Analyzing…';
  try {
    const response = await fetch('/api/analyze', {method:'POST', body:data});
    const result = await response.json();
    if (response.status === 401) {
      window.location.href = '/login';
      return;
    }
    if (!response.ok) throw new Error(result.error || 'Analysis failed');
    latestResult = result;
    renderResults(result);
    document.getElementById('results').classList.remove('hidden');
    document.getElementById('results').scrollIntoView({behavior:'smooth', block:'start'});
  } catch (error) {
    showToast(error.message);
  } finally {
    analyzeBtn.disabled = false;
    analyzeBtn.innerHTML = '<span>✦</span> Analyze code <b>→</b>';
  }
});

function renderResults(r) {
  document.getElementById('reportName').textContent = r.filename;
  document.getElementById('score').textContent = r.score;
  document.getElementById('scoreBar').style.width = `${r.score}%`;
  document.getElementById('grade').textContent = r.grade;
  document.getElementById('totalIssues').textContent = r.summary.total;
  document.getElementById('highIssues').textContent = r.summary.high;
  document.getElementById('otherIssues').textContent = r.summary.medium + r.summary.low;
  document.getElementById('issueCount').textContent = r.issues.length;
  const issueList = document.getElementById('issueList');
  issueList.innerHTML = '';
  if (!r.issues.length) issueList.innerHTML = '<div class="empty-state">No rule-based issues found. Keep testing your code.</div>';
  r.issues.forEach((issue, index) => {
    const item = document.createElement('article');
    item.className = 'issue';
    item.innerHTML = `<div class="issue-top"><span class="severity ${issue.severity}">${issue.severity}</span><span class="issue-title"></span></div><div class="issue-meta">LINE ${issue.line} · ${escapeHtml(issue.category)}</div><p class="issue-explain"></p><p class="issue-suggestion"></p>`;
    item.querySelector('.issue-title').textContent = issue.title;
    item.querySelector('.issue-explain').textContent = issue.explanation;
    item.querySelector('.issue-suggestion').textContent = 'Suggestion: ' + issue.suggestion;
    item.addEventListener('click', () => {
      document.querySelectorAll('.issue').forEach(x => x.classList.remove('selected'));
      item.classList.add('selected');
      const line = document.querySelector(`[data-line="${issue.line}"]`);
      if (line) { line.scrollIntoView({block:'center', behavior:'smooth'}); }
    });
    issueList.appendChild(item);
  });
  const flagged = new Set(r.issues.map(x => x.line));
  const codeView = document.getElementById('codeView');
  codeView.innerHTML = '';
  r.lines.forEach(line => {
    const row = document.createElement('div');
    row.className = 'code-line' + (flagged.has(line.number) ? ' highlight' : '');
    row.dataset.line = line.number;
    const no = document.createElement('span'); no.className = 'line-no'; no.textContent = line.number;
    const content = document.createElement('span'); content.className = 'code-text'; content.textContent = line.text || ' ';
    row.append(no, content); codeView.appendChild(row);
  });
  const ul = document.getElementById('improvementList'); ul.innerHTML = '';
  r.improvements.forEach(t => { const li = document.createElement('li'); li.textContent = t; ul.appendChild(li); });
  document.getElementById('improvedCode').textContent = r.improved_code;
  document.getElementById('notice').textContent = r.notice;
}
function escapeHtml(s) { return String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
document.getElementById('copyBtn').addEventListener('click', async () => {
  if (!latestResult) return;
  try { await navigator.clipboard.writeText(latestResult.improved_code); showToast('Code copied to clipboard'); }
  catch { showToast('Clipboard access was blocked by your browser'); }
});
