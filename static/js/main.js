async function sendChat(noteId) {
  const input = document.getElementById("chat-input");
  const status = document.getElementById("chat-status");
  const box = document.getElementById("chat-box");
  if (!input || !input.value.trim()) {
    return;
  }
  const question = input.value.trim();
  input.value = "";
  if (status) status.textContent = "Thinking...";
  try {
    const res = await fetch("/api/chat/" + noteId, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: question })
    });
    const data = await res.json();
    if (!res.ok) {
      if (status) status.textContent = data.error || "Chat failed.";
      return;
    }
    if (status) status.textContent = "";
    if (box) {
      const div = document.createElement("div");
      div.className = "bg-slate-100 rounded-xl p-3 text-sm";
      const q = document.createElement("p");
      q.className = "font-semibold";
      q.textContent = "You: " + question;
      const a = document.createElement("p");
      a.className = "mt-1 text-slate-700";
      a.textContent = "AI: " + data.answer;
      div.appendChild(q);
      div.appendChild(a);
      box.prepend(div);
    }
  } catch (err) {
    if (status) status.textContent = "Chat failed: " + err.message;
  }
}
