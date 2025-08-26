(() => {
  const $ = (sel) => document.querySelector(sel);

  const baseUrlInput = $('#baseUrl');
  const fileInput = $('#fileInput');
  const uploadBtn = $('#uploadBtn');
  const uploadStatus = $('#uploadStatus');
  const askBtn = $('#askBtn');
  const question = $('#question');
  const answerText = $('#answerText');
  const cypherText = $('#cypherText');

  function setStatus(msg, ok = true){
    uploadStatus.textContent = msg;
    uploadStatus.style.color = ok ? '#10b981' : '#ef4444';
  }

  async function uploadFile(){
    const base = baseUrlInput.value.trim().replace(/\/$/, '');
    const file = fileInput.files?.[0];
    if(!file){
      setStatus('请选择文件后再上传', false); return;
    }
    setStatus('正在上传与构建知识图谱...');
    const fd = new FormData();
    fd.append('file', file);
    try{
      const res = await fetch(`${base}/upload`, {
        method: 'POST',
        body: fd
      });
      if(!res.ok){
        const t = await res.text();
        throw new Error(t || `Upload failed: ${res.status}`);
      }
      const json = await res.json();
      setStatus(json.message || '上传成功');
    }catch(err){
      console.error(err);
      setStatus(`上传失败: ${err.message || err}`, false);
    }
  }

  async function ask(){
    const base = baseUrlInput.value.trim().replace(/\/$/, '');
    const q = question.value.trim();
    if(!q){
      answerText.textContent = '请输入问题';
      cypherText.textContent = '';
      return;
    }
    answerText.textContent = '思考中...';
    cypherText.textContent = '';
    try{
      const res = await fetch(`${base}/query`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: q })
      });
      if(!res.ok){
        const t = await res.text();
        throw new Error(t || `Query failed: ${res.status}`);
      }
      const json = await res.json();
      answerText.textContent = json.answer || '';
      cypherText.textContent = json.cypher || '';
    }catch(err){
      console.error(err);
      answerText.textContent = `查询失败: ${err.message || err}`;
      cypherText.textContent = '';
    }
  }

  uploadBtn.addEventListener('click', uploadFile);
  askBtn.addEventListener('click', ask);
})();
