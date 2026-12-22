// Aydınlat arayüzü: imge seç -> /api/enhance -> sohbet tarzında sonuç kartları.
const $ = (s, el = document) => el.querySelector(s);
const state = { low: null, ref: null, sample: null, methods: [], selected: new Set(), space: "hsv",
                filter: false, niqe: true, busy: false };

// ---------------------------------------------------------------- başlangıç
(async function init() {
  const h = new Date().getHours();
  $("#greeting").textContent = h < 6 ? "İyi geceler, ne aydınlatalım?" : h < 12 ? "Günaydın, ne aydınlatalım?"
    : h < 18 ? "İyi günler, ne aydınlatalım?" : "İyi akşamlar, ne aydınlatalım?";

  state.methods = await (await fetch("/api/methods")).json();
  state.methods.forEach(m => state.selected.add(m.key));
  renderMethodChips();

  const samples = await (await fetch("/api/samples")).json();
  const list = $("#sampleList");
  if (!samples.length) list.innerHTML = '<div class="side-label">data/LOL bulunamadı</div>';
  samples.forEach(name => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "sample"; b.dataset.name = name;
    b.innerHTML = `<img src="ornek/${name.split('.')[0]}_low.jpg" alt=""><span>${name}<small>düşük + referans</small></span>`;
    b.onclick = () => pickSample(name);
    list.appendChild(b);
  });
})();

function renderMethodChips() {
  const row = $("#methodRow");
  row.innerHTML = "";
  const all = document.createElement("button");
  all.type = "button"; all.className = "mchip all";
  const allOn = state.selected.size === state.methods.length;
  all.textContent = allOn ? "Hiçbiri" : "Hepsi";
  all.onclick = () => { allOn ? state.selected.clear() : state.methods.forEach(m => state.selected.add(m.key));
                        renderMethodChips(); };
  row.appendChild(all);
  state.methods.forEach(m => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "mchip" + (state.selected.has(m.key) ? " on" : "");
    b.textContent = m.label; b.title = `${m.description}\n${m.params}`;
    b.onclick = () => { state.selected.has(m.key) ? state.selected.delete(m.key) : state.selected.add(m.key);
                        renderMethodChips(); };
    row.appendChild(b);
  });
  updateComposer();
}

// ---------------------------------------------------------------- girişler
function setChip(id, src, label) {
  const chip = $(id);
  chip.hidden = !src;
  if (src) { $("img", chip).src = src; $("span", chip).textContent = label; }
  $("#attachRow").hidden = !state.low && !state.sample;
}

function pickSample(name) {
  state.sample = name; state.low = null; state.ref = null;
  document.querySelectorAll(".sample").forEach(b => b.classList.toggle("on", b.dataset.name === name));
  setChip("#lowChip", `ornek/${name.split('.')[0]}_low.jpg`, `${name} (düşük)`);
  setChip("#refChip", `ornek/${name.split('.')[0]}_high.jpg`, "referans");
  updateComposer();
}

$("#fileInput").onchange = e => {
  const f = e.target.files[0]; if (!f) return;
  state.low = f; state.sample = null;
  document.querySelectorAll(".sample").forEach(b => b.classList.remove("on"));
  setChip("#lowChip", URL.createObjectURL(f), f.name);
  if (!state.ref) setChip("#refChip", null);
  e.target.value = "";
  updateComposer();
};
$("#refInput").onchange = e => {
  const f = e.target.files[0]; if (!f) return;
  if (state.sample) { state.sample = null; setChip("#lowChip", null); }
  state.ref = f;
  setChip("#refChip", URL.createObjectURL(f), `referans: ${f.name}`);
  e.target.value = "";
  updateComposer();
};
document.querySelectorAll("[data-clear]").forEach(b => b.onclick = () => {
  if (b.dataset.clear === "low") { state.low = null; state.sample = null; setChip("#lowChip", null); setChip("#refChip", null); state.ref = null;
    document.querySelectorAll(".sample").forEach(s => s.classList.remove("on")); }
  else { state.ref = null; if (state.sample) { state.sample = null; setChip("#lowChip", null); } setChip("#refChip", null); }
  updateComposer();
});

$("#spaceSeg").onclick = e => {
  const v = e.target.dataset.v; if (!v) return;
  state.space = v;
  [...$("#spaceSeg").children].forEach(b => b.classList.toggle("on", b.dataset.v === v));
};
$("#filterTgl").onclick = e => { state.filter = !state.filter; e.currentTarget.classList.toggle("on", state.filter); };
$("#niqeTgl").onclick = e => { state.niqe = !state.niqe; e.currentTarget.classList.toggle("on", state.niqe); };
$("#newBtn").onclick = () => { $("#thread").innerHTML = ""; document.body.classList.remove("has-thread");
  $("[data-clear=low]").click(); $("#composer").classList.add("centered"); };

function updateComposer() {
  const has = state.low || state.sample;
  const n = state.selected.size;
  const t = $("#composerText");
  t.classList.toggle("ready", !!has);
  t.textContent = !has ? "Bir imge ekle (＋) ya da soldan örnek seç…"
    : n === 0 ? "En az bir yöntem seç."
    : `${n === state.methods.length ? "Bütün yöntemlerle" : n + " yöntemle"} iyileştir`
      + (state.sample || state.ref ? ", referansla karşılaştır." : ".");
  $("#sendBtn").disabled = !has || n === 0 || state.busy;
}

// ---------------------------------------------------------------- gönder
$("#composer").onsubmit = async e => {
  e.preventDefault();
  if ($("#sendBtn").disabled) return;
  const fd = new FormData();
  if (state.sample) fd.append("sample", state.sample);
  else { fd.append("image", state.low); if (state.ref) fd.append("reference", state.ref); }
  fd.append("methods", [...state.selected].join(","));
  fd.append("space", state.space);
  fd.append("filter", state.filter ? "1" : "0");
  fd.append("niqe", state.niqe ? "1" : "0");

  document.body.classList.add("has-thread");
  const thumb = state.sample ? `ornek/${state.sample.split('.')[0]}_low.jpg` : URL.createObjectURL(state.low);
  const label = state.sample ? `LOL eval15 · ${state.sample}` : state.low.name;
  const opts = [state.space === "hsv" ? "HSV-V" : "YCbCr-Y", state.filter ? "süzgeçli" : null,
                `${state.selected.size} yöntem`].filter(Boolean).join(" · ");
  const user = document.createElement("div");
  user.className = "msg-user";
  user.innerHTML = `<div class="bubble"><img src="${thumb}" alt=""><div class="meta">${label} · ${opts}</div></div>`;
  const ai = document.createElement("div");
  ai.className = "msg-ai";
  ai.innerHTML = `<div class="avatar">✺</div><div class="body"><div class="thinking"><span class="spin">✺</span>`
    + `Yöntemler çalışıyor… (Zero-DCE ve NIQE birkaç saniye sürebilir)</div></div>`;
  $("#thread").append(user, ai);
  user.scrollIntoView({ behavior: "smooth" });

  state.busy = true; updateComposer();
  fd.append("stream", "1");
  const body = $(".body", ai);
  const data = { results: [] };
  try {
    const res = await fetch("/api/enhance", { method: "POST", body: fd });
    if (!res.ok) throw new Error((await res.json()).error || res.statusText);
    // NDJSON akışı: her satır bir olay; kartlar sonuç geldikçe dolar.
    const reader = res.body.getReader(), dec = new TextDecoder();
    let buf = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let nl;
      while ((nl = buf.indexOf("\n")) >= 0) {
        const ev = JSON.parse(buf.slice(0, nl)); buf = buf.slice(nl + 1);
        onEvent(body, data, ev);
      }
    }
    renderAnswer(body, data);   // bütün sonuçlar geldi: en iyileri işaretle, özet ve tablo
  } catch (err) {
    body.innerHTML = `<p class="err">Bir sorun çıktı: ${err.message}</p>`;
  } finally {
    state.busy = false; updateComposer();
  }
};

function onEvent(body, data, ev) {
  if (ev.type === "error") throw new Error(ev.error);
  if (ev.type === "meta") Object.assign(data, ev);
  else if (ev.type === "input") {
    data.input = ev;
    body.innerHTML = `<div class="thinking"><span class="spin">✺</span><span class="status">Yöntemler çalışıyor…</span></div><div class="grid"></div>`;
    const grid = $(".grid", body);
    ev.pending.forEach(k => {
      const m = state.methods.find(x => x.key === k);
      const c = document.createElement("div");
      c.className = "card pending"; c.dataset.key = k;
      c.innerHTML = `<div class="card-head"><b>${m ? m.label : k}</b><small>sırada</small></div><div class="skeleton"></div>`;
      grid.appendChild(c);
    });
  } else if (ev.type === "result") {
    data.results.push(ev);
    const old = $(`.card[data-key="${ev.key}"]`, body);
    if (old) old.replaceWith(makeCard(ev, data.input.image, {}, data.input));
    const n = data.input.pending.length, done = data.results.length;
    const st = $(".status", body); if (st) st.textContent = `Yöntemler çalışıyor… ${done}/${n}`;
  } else if (ev.type === "reference") data.reference = ev;
}

// ---------------------------------------------------------------- yanıt
const fmt = (v, d) => (v == null ? "–" : v.toFixed(d));

function bestKey(results, k, higher) {
  const xs = results.filter(r => r[k] != null);
  if (!xs.length) return null;
  return xs.reduce((a, b) => ((higher ? b[k] > a[k] : b[k] < a[k]) ? b : a)).key;
}

function summary(data) {
  const R = data.results, hasRef = R.some(r => r.psnr != null);
  const name = k => R.find(r => r.key === k)?.label;
  const parts = [];
  if (hasRef) {
    const p = bestKey(R, "psnr", true), s = bestKey(R, "ssim", true);
    const rp = R.find(r => r.key === p), rs = R.find(r => r.key === s);
    parts.push(`Referansa en yakın sonuç PSNR'a göre <b>${name(p)}</b> (${fmt(rp.psnr, 2)} dB), `
      + `SSIM'e göre <b>${name(s)}</b> (${fmt(rs.ssim, 3)}).`);
    if (p !== s) parts.push("İki ölçütün farklı yöntemi seçmesi raporda da tartıştığımız durum: PSNR parlaklık "
      + "düzeyini, SSIM yapıyı ve gürültüyü daha çok cezalandırıyor.");
  } else {
    parts.push("Referans imge olmadığı için PSNR/SSIM hesaplanamadı; karşılaştırma NIQE ve göz üzerinden.");
  }
  const n = bestKey(R, "niqe", false);
  if (n) parts.push(`En doğal görünen (NIQE en düşük): <b>${name(n)}</b>.`);
  const t = bestKey(R, "time_ms", false);
  parts.push(`En hızlı: <b>${name(t)}</b> (${fmt(R.find(r => r.key === t).time_ms, 1)} ms).`);
  if (data.resized) parts.push(`<i>İmge ${data.size[0]}×${data.size[1]} boyutuna küçültüldü.</i>`);
  return parts.join(" ");
}

function renderAnswer(body, data) {
  const R = data.results, before = data.input.image;
  const best = { psnr: bestKey(R, "psnr", true), ssim: bestKey(R, "ssim", true),
                 niqe: bestKey(R, "niqe", false), time_ms: bestKey(R, "time_ms", false) };
  body.innerHTML = `<p>${summary(data)}</p><div class="grid"></div>`;
  const grid = $(".grid", body);
  R.forEach(r => grid.appendChild(makeCard(r, before, best, data.input)));
  body.appendChild(makeTable(data, best));
}

function makeCard(r, before, best, input) {
  const card = document.createElement("div");
  const isBest = r.psnr != null && r.key === best.psnr;
  card.className = "card" + (isBest ? " best" : ""); card.dataset.key = r.key;
  const cls = k => (r.key === best[k] ? ' class="top"' : "");
  card.innerHTML = `
    <div class="card-head"><b>${r.label}${isBest ? '<span class="badge">PSNR en iyi</span>' : ""}</b>
      <small>${r.space}${r.filter !== "yok" ? " · " + r.filter : ""}
      <a class="dl" href="${r.image}" download="${r.key}.jpg" title="Sonucu indir">↓</a></small></div>
    <div class="metrics">
      <div>PSNR<b${cls("psnr")}>${fmt(r.psnr, 2)}</b></div><div>SSIM<b${cls("ssim")}>${fmt(r.ssim, 3)}</b></div>
      <div>NIQE<b${cls("niqe")}>${fmt(r.niqe, 2)}</b></div><div>ms<b${cls("time_ms")}>${fmt(r.time_ms, 1)}</b></div>
    </div>
    <canvas class="hist" width="560" height="92"></canvas>
    <div class="card-foot">${r.params}</div>`;
  const cmp = makeCompare(before, r.image);
  card.insertBefore(cmp, $(".metrics", card));
  cmp.onclick = () => openLightbox(r.label, before, r.image);
  drawHist($("canvas", card), input.hist, r.hist);
  return card;
}

function makeTable(data, best) {
  const d = document.createElement("details");
  d.className = "table"; d.open = false;
  const row = (label, r, k) => `<td${k && best[k] === r.key ? ' class="top"' : ""}>`;
  let html = `<summary>Ölçüt tablosu</summary><table><tr><th>Yöntem</th><th>PSNR (dB) ↑</th><th>SSIM ↑</th>`
    + `<th>NIQE ↓</th><th>Süre (ms) ↓</th></tr>`;
  const i = data.input;
  html += `<tr><td>İyileştirmesiz</td><td>${fmt(i.psnr, 2)}</td><td>${fmt(i.ssim, 3)}</td><td>${fmt(i.niqe, 2)}</td><td>–</td></tr>`;
  data.results.forEach(r => {
    html += `<tr><td>${r.label}</td>${row(0, r, "psnr")}${fmt(r.psnr, 2)}</td>${row(0, r, "ssim")}${fmt(r.ssim, 3)}</td>`
      + `${row(0, r, "niqe")}${fmt(r.niqe, 2)}</td>${row(0, r, "time_ms")}${fmt(r.time_ms, 1)}</td></tr>`;
  });
  if (data.reference) html += `<tr><td>Normal ışık (referans)</td><td>–</td><td>–</td><td>${fmt(data.reference.niqe, 2)}</td><td>–</td></tr>`;
  d.innerHTML = html + "</table>";
  return d;
}

// ---------------------------------------------------------------- görseller
function makeCompare(beforeSrc, afterSrc) {
  const el = $("#tplCompare").content.firstElementChild.cloneNode(true);
  $(".after", el).src = afterSrc;
  $(".before", el).src = beforeSrc;
  const set = x => {
    const r = el.getBoundingClientRect();
    const p = Math.min(100, Math.max(0, ((x - r.left) / r.width) * 100));
    $(".before", el).style.clipPath = `inset(0 ${100 - p}% 0 0)`;
    $(".handle", el).style.left = p + "%";
  };
  el.addEventListener("pointermove", e => { if (e.pointerType === "mouse" || e.buttons) set(e.clientX); });
  el.addEventListener("pointerleave", () => { $(".before", el).style.clipPath = ""; $(".handle", el).style.left = ""; });
  return el;
}

function drawHist(cv, h0, h1) {
  // Parlaklık histogramı: gri = düşük ışık, turuncu = sonuç (Ders 3)
  const ctx = cv.getContext("2d"), W = cv.width, H = cv.height;
  const smooth = h => h.map((_, i) => { let s = 0, n = 0; for (let j = i - 2; j <= i + 2; j++) if (h[j] != null) { s += h[j]; n++; } return s / n; });
  const a = smooth(h0), b = smooth(h1);
  const m = Math.max(...b, ...a.slice(3)) || 1;   // düşük ışığın 0 civarı tepesi ölçeği bozmasın
  const area = (h, fill) => {
    ctx.beginPath(); ctx.moveTo(0, H);
    h.forEach((v, i) => ctx.lineTo((i / 255) * W, H - Math.min(1, v / m) * (H - 4)));
    ctx.lineTo(W, H); ctx.closePath(); ctx.fillStyle = fill; ctx.fill();
  };
  ctx.clearRect(0, 0, W, H);
  area(a, "rgba(122,115,102,.35)");
  area(b, "rgba(194,96,60,.55)");
}

function openLightbox(title, before, after) {
  $("#lbTitle").textContent = `${title} · öncesi / sonrası`;
  const box = $("#lbCompare");
  box.replaceWith(Object.assign(makeCompare(before, after), { id: "lbCompare", className: "compare big" }));
  $("#lightbox").hidden = false;
}
$("#lbClose").onclick = () => ($("#lightbox").hidden = true);
$("#lightbox").onclick = e => { if (e.target.id === "lightbox") $("#lightbox").hidden = true; };
document.addEventListener("keydown", e => { if (e.key === "Escape") $("#lightbox").hidden = true; });
