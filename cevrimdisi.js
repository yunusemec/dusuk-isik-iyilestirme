// Çevrimdışı katman: /api çağrılarını sunucu yerine önceden hesaplanmış sonuçlarla yanıtlar.
// Sonuçlar app/server.py'nin kendi koduyla eval15 üzerinde üretildi.
const YONTEMLER = [{"key": "gamma", "label": "Gama", "description": "Parlaklığı üstel bir eğriyle açar; karanlık tonlar en çok yükselir.", "params": "gamma = 0.25", "classic": true}, {"key": "he", "label": "HE", "description": "Histogramı bütün aralığa yayar; karşıtlık güçlü, gürültü de artar.", "params": "parametresiz", "classic": true}, {"key": "clahe", "label": "CLAHE", "description": "Kırpmalı histogram eşitleme; aşırı yükseltmeyi sınırlar.", "params": "clip_limit = 16, tile_grid = 1", "classic": true}, {"key": "ssr", "label": "SSR", "description": "Tek ölçekli Retinex: aydınlanmayı Gauss çevreyle kestirip çıkarır.", "params": "sigma = 1000", "classic": true}, {"key": "msr", "label": "MSR", "description": "Çok ölçekli Retinex: üç ölçeğin ortalaması.", "params": "sigmas = [15, 80, 250]", "classic": true}, {"key": "zero_dce", "label": "Zero-DCE", "description": "Derin ağ, piksel başına ışık eğrisi kestirir (hazır ağırlık).", "params": "Epoch99.pth", "classic": false}, {"key": "zero_dce_retrain", "label": "Zero-DCE (our485)", "description": "Aynı ağ, our485 üzerinde yeniden eğitilmiş.", "params": "our485_retrain.pth", "classic": false}];
const ORNEKLER = ["1.png", "22.png", "23.png", "55.png", "79.png", "111.png", "146.png", "179.png", "493.png", "547.png", "665.png", "669.png", "748.png", "778.png", "780.png"];
const yanit = (o, durum = 200) => new Response(typeof o === "string" ? o : JSON.stringify(o), { status: durum });
function betikYukle(src) {
  return new Promise((tamam, hata) => {
    const e = document.createElement("script");
    e.src = src; e.onload = tamam; e.onerror = () => hata(new Error("Sonuç dosyası yüklenemedi: " + src));
    document.head.appendChild(e);
  });
}
window.fetch = async (url, secenek) => {
  if (url === "/api/methods") return yanit(YONTEMLER);
  if (url === "/api/samples") return yanit(ORNEKLER);
  const fd = secenek.body, ornek = fd.get("sample");
  if (!ornek) return yanit({ error: "Bu sürüm sunucusuz çalışır; kendi fotoğrafın için canlı arayüz gerekir. Soldan bir örnek seç." }, 400);
  const ad = `${ornek.split(".")[0]}_${fd.get("space")}_${fd.get("filter")}`;
  if (!(window.HAZIR || {})[ad]) await betikYukle(`veri/${ad}.js`);
  const d = structuredClone(window.HAZIR[ad]), secili = new Set(fd.get("methods").split(","));
  const { results, input, reference, ...meta } = d;
  const kalan = results.filter(r => secili.has(r.key));
  input.pending = kalan.map(r => r.key);
  if (fd.get("niqe") !== "1") [input, reference, ...kalan].forEach(x => delete x.niqe);
  const olaylar = [{ type: "meta", ...meta }, { type: "input", ...input },
    ...kalan.map(r => ({ type: "result", ...r })), { type: "reference", ...reference }];
  return yanit(olaylar.map(o => JSON.stringify(o) + "\n").join(""));
};
