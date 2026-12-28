(() => {
  const box = document.getElementById('chat-messages');
  const form = document.getElementById('chat-form');
  const input = document.getElementById('chat-input');
  if (!box || !form || !input) return;

  const ticketId = box.dataset.ticketId;

  function getCsrfToken() {
    const match = document.cookie.match(new RegExp('(^| )csrftoken=([^;]+)'));
    if (match) return decodeURIComponent(match[2]);
    const hidden = form.querySelector('input[name="csrfmiddlewaretoken"]');
    return hidden ? hidden.value : '';
  }

  function appendNotice(text) {
    const el = document.createElement('div');
    el.style.cssText = 'padding:8px 12px;border-radius:8px;border:1px solid rgba(255,255,255,0.25);font-size:13px;';
    el.textContent = text;
    box.appendChild(el);
    box.scrollTop = box.scrollHeight;
  }

  function renderMessages(items) {
    box.innerHTML = '';
    if (!items.length) {
      box.innerHTML = '<div style="color:var(--muted);font-size:13px;">Сообщений пока нет.</div>';
      return;
    }
    for (const m of items) {
      const el = document.createElement('div');
      const align = m.sender === 'user' ? 'flex-end' : 'flex-start';
      const bg = m.sender === 'admin' ? '#ffffff' : '#141414';
      const fg = m.sender === 'admin' ? '#0a0a0a' : '#f5f5f5';
      el.style.cssText = `align-self:${align};max-width:78%;padding:10px 12px;border-radius:10px;background:${bg};color:${fg};border:1px solid rgba(255,255,255,0.16);font-size:14px;`;
      const meta = document.createElement('div');
      meta.style.cssText = 'font-size:11px;opacity:0.7;margin-bottom:4px;';
      meta.textContent = `${m.sender} · ${m.created_at}`;
      const body = document.createElement('div');
      body.textContent = m.text;
      el.appendChild(meta);
      el.appendChild(body);
      box.appendChild(el);
    }
    box.scrollTop = box.scrollHeight;
  }

  async function loadMessages() {
    try {
      const res = await fetch(`/api/support/${ticketId}/messages/`, { credentials: 'same-origin' });
      if (!res.ok) return;
      const data = await res.json();
      if (Array.isArray(data.messages)) renderMessages(data.messages);
    } catch (_) {}
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;

    const body = new URLSearchParams({ text });
    const res = await fetch(`/api/support/${ticketId}/send/`, {
      method: 'POST',
      credentials: 'same-origin',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        'X-CSRFToken': getCsrfToken(),
      },
      body: body.toString(),
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      appendNotice(data.error || `Ошибка отправки (${res.status})`);
      return;
    }

    input.value = '';
    await loadMessages();
  });

  box.scrollTop = box.scrollHeight;
  loadMessages();
  setInterval(loadMessages, 3000);
})();