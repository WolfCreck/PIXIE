const chatEl = document.getElementById("chat");
const textEl = document.getElementById("text");
const statusEl = document.getElementById("status");
const micBtn = document.getElementById("mic");
const dirtyEl = document.getElementById("dirty");
const avatarCanvas = document.getElementById("avatar");

let persona = {};
let audioCtx = null;

/* ---------- avatar ---------- */

const avatar = {
  mouth: 0.05,
  targetMouth: 0.05,
  blink: 1,
  talking: false,
  bob: 0,
};

function drawAvatar(t) {
  const ctx = avatarCanvas.getContext("2d");
  const w = avatarCanvas.width;
  const h = avatarCanvas.height;
  ctx.clearRect(0, 0, w, h);

  const color = persona.avatar?.color || "#7c5cff";
  const eyeColor = persona.avatar?.eye_color || "#2b2b40";

  avatar.bob = Math.sin(t / 600) * (avatar.talking ? 4 : 1.5);
  const cy = h / 2 + avatar.bob;
  const r = w * 0.32;

  ctx.save();
  ctx.shadowColor = color;
  ctx.shadowBlur = 30;

  const grad = ctx.createRadialGradient(w / 2, cy - r / 3, r / 4, w / 2, cy, r);
  grad.addColorStop(0, lighten(color, 30));
  grad.addColorStop(1, color);
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.arc(w / 2, cy, r, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  const eyeY = cy - r * 0.18;
  const eyeDx = r * 0.42;
  const eyeH = 8 * avatar.blink;
  for (const dx of [-eyeDx, eyeDx]) {
    ctx.fillStyle = eyeColor;
    ctx.beginPath();
    ctx.ellipse(w / 2 + dx, eyeY, 8, Math.max(1, eyeH), 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "white";
    ctx.beginPath();
    ctx.arc(w / 2 + dx - 2, eyeY - 2, 2.5, 0, Math.PI * 2);
    ctx.fill();
  }

  avatar.mouth += (avatar.targetMouth - avatar.mouth) * 0.35;
  const mouthH = 4 + avatar.mouth * 34;
  const mouthW = r * (0.5 + avatar.mouth * 0.25);
  ctx.fillStyle = "#1c1022";
  ctx.beginPath();
  ctx.ellipse(w / 2, cy + r * 0.28, mouthW, mouthH, 0, 0, Math.PI * 2);
  ctx.fill();

  if (Math.random() < 0.012) avatar.blink = 0.1;
  else if (avatar.blink < 1) avatar.blink = Math.min(1, avatar.blink + 0.12);
}

function lighten(hex, amt) {
  const n = parseInt(hex.slice(1), 16);
  const r = Math.min(255, (n >> 16) + amt);
  const g = Math.min(255, ((n >> 8) & 0xff) + amt);
  const b = Math.min(255, (n & 0xff) + amt);
  return `rgb(${r},${g},${b})`;
}

function loop(t) {
  drawAvatar(t);
  requestAnimationFrame(loop);
}
requestAnimationFrame(loop);

/* ---------- audio playback with lip sync ---------- */

async function playAudio(url) {
  audioCtx = audioCtx || new AudioContext();
  const el = new Audio(url);
  el.crossOrigin = "anonymous";
  const src = audioCtx.createMediaElementSource(el);
  const analyser = audioCtx.createAnalyser();
  analyser.fftSize = 256;
  src.connect(analyser);
  analyser.connect(audioCtx.destination);

  const buf = new Uint8Array(analyser.frequencyBinCount);
  avatar.talking = true;
  el.onended = () => {
    avatar.talking = false;
    avatar.targetMouth = 0.05;
  };
  await el.play();

  (function pump() {
    if (!avatar.talking) return;
    analyser.getByteFrequencyData(buf);
    let sum = 0;
    for (let i = 0; i < 20; i++) sum += buf[i];
    avatar.targetMouth = Math.min(1, sum / 20 / 140);
    requestAnimationFrame(pump);
  })();
}

/* ---------- chat ---------- */

function addMsg(role, text, audioUrl) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.textContent = text;
  if (audioUrl) {
    const play = document.createElement("span");
    play.className = "play";
    play.textContent = "🔊 play";
    play.onclick = () => playAudio(audioUrl);
    div.appendChild(document.createElement("br"));
    div.appendChild(play);
  }
  chatEl.appendChild(div);
  chatEl.scrollTop = chatEl.scrollHeight;
  return div;
}

async function send(text) {
  text = text.trim();
  if (!text) return;
  addMsg("user", text);
  statusEl.textContent = "thinking…";
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
    const data = await res.json();
    addMsg("pixie", data.reply, data.audio);
    if (data.audio) await playAudio(data.audio);
    if (data.persona_changed) await loadPersona();
    statusEl.textContent = "";
  } catch (err) {
    statusEl.textContent = "error: " + err.message;
    addMsg("pixie", "⚠️ " + err.message);
  }
}

document.getElementById("composer").onsubmit = (e) => {
  e.preventDefault();
  send(textEl.value);
  textEl.value = "";
};

/* ---------- microphone ---------- */

let recorder = null;
let chunks = [];

micBtn.addEventListener("pointerdown", async () => {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recorder = new MediaRecorder(stream);
    chunks = [];
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      micBtn.classList.remove("recording");
      const blob = new Blob(chunks, { type: recorder.mimeType });
      statusEl.textContent = "transcribing…";
      const form = new FormData();
      form.append("file", blob, "speech.webm");
      try {
        const res = await fetch("/api/listen", { method: "POST", body: form });
        if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
        const { text } = await res.json();
        statusEl.textContent = "";
        send(text);
      } catch (err) {
        statusEl.textContent = "error: " + err.message;
      }
    };
    recorder.start();
    micBtn.classList.add("recording");
    statusEl.textContent = "listening… release to send";
  } catch (err) {
    statusEl.textContent = "mic error: " + err.message;
  }
});

micBtn.addEventListener("pointerup", () => {
  if (recorder && recorder.state === "recording") recorder.stop();
});
micBtn.addEventListener("pointerleave", () => {
  if (recorder && recorder.state === "recording") recorder.stop();
});

/* ---------- persona editor ---------- */

function setByPath(obj, path, value) {
  const keys = path.split(".");
  let node = obj;
  for (const key of keys.slice(0, -1)) node = node[key] ??= {};
  node[keys.at(-1)] = value;
}

async function loadPersona() {
  const res = await fetch("/api/persona");
  persona = await res.json();
  for (const el of document.querySelectorAll("[data-path]")) {
    const keys = el.dataset.path.split(".");
    let val = persona;
    for (const key of keys) val = val?.[key];
    if (val !== undefined) el.value = val;
  }
  dirtyEl.hidden = true;
}

for (const el of document.querySelectorAll("[data-path]")) {
  el.addEventListener("input", () => {
    setByPath(persona, el.dataset.path, el.value);
    dirtyEl.hidden = false;
  });
}

document.getElementById("save").onclick = async () => {
  await fetch("/api/persona", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ persona }),
  });
  dirtyEl.hidden = true;
  statusEl.textContent = "persona saved";
  setTimeout(() => (statusEl.textContent = ""), 2000);
};

document.getElementById("reload").onclick = loadPersona;

loadPersona().then(() => addMsg("pixie",
  `Hey! I'm ${persona.name}. Tell me who you want me to be — I'll rebuild myself to match.`));
