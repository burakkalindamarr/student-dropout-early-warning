const $ = (id) => document.getElementById(id);
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[c],
  );
const pct = (p) =>
  new Intl.NumberFormat("tr-TR", {
    style: "percent",
    maximumFractionDigits: 1,
  }).format(p);
const fmt = (n) =>
  Number(n).toLocaleString("tr-TR", { maximumFractionDigits: 3 });
const names = [
  "Genel Bakış",
  "Öğrenci Analizi",
  "Tek Öğrenci Tahmini",
  "Model Performansı",
  "Model ve Yöntem",
  "Öğrenci Detayı",
  "Veri Seti Analizi",
  "Açıklanabilir Yapay Zekâ",
];
const subs = [
  "Araştırmanın temel sonuçları ve iki tahmin aşaması.",
  "Örnek kayıtların model skorları ve bireysel açıklamaları.",
  "Girdi değişkenleriyle model tahminini deneyimleme.",
  "Çapraz doğrulama, eşik analizi ve model karşılaştırmaları.",
  "Veri, deney tasarımı ve bilimsel sınırlılıklar.",
  "Bireysel risk skoru ve SHAP katkıları.",
  "Analiz örneklemi ve öğrenci dağılımları.",
  "İki modelin karar mekanizmasının incelenmesi.",
];
const fields = [
  "Marital status",
  "Application mode",
  "Application order",
  "Course",
  "Daytime/evening attendance",
  "Previous qualification",
  "Previous qualification (grade)",
  "Mother's qualification",
  "Father's qualification",
  "Mother's occupation",
  "Father's occupation",
  "Admission grade",
  "Displaced",
  "Scholarship holder",
  "Age at enrollment",
  "Curricular units 1st sem (credited)",
  "Curricular units 1st sem (enrolled)",
  "Curricular units 1st sem (evaluations)",
  "Curricular units 1st sem (approved)",
  "Curricular units 1st sem (grade)",
  "Curricular units 1st sem (without evaluations)",
];
const labels = [
  "Medeni durum",
  "Başvuru biçimi",
  "Tercih sırası",
  "Bölüm",
  "Öğretim türü",
  "Önceki eğitim",
  "Önceki eğitim notu (0–200)",
  "Anne eğitim düzeyi",
  "Baba eğitim düzeyi",
  "Anne mesleği",
  "Baba mesleği",
  "Giriş notu (0–200)",
  "Yer değiştirme",
  "Burs durumu",
  "Kayıt yaşı",
  "Muaf ders",
  "Kayıtlı ders",
  "Değerlendirme sayısı",
  "Geçilen ders",
  "Dönem notu (0–20)",
  "Değerlendirmesiz ders",
];
const tierLabel = (t) =>
  ({
    yuksek: "Yüksek risk",
    izlenecek: "İzlenecek",
    dusuk: "Düşük risk",
  })[t] || t;
const routes = [
  "genel-bakis",
  "ogrenciler",
  "tek-tahmin",
  "performans",
  "yontem",
  "ogrenci",
  "veri-seti",
  "xai",
];
const stageNames = { kayit: "Dönem başı", donem1: "1. dönem sonu" };
const sourceNotes = {
  example: "Sentetik örnek profiller · CatBoost model çıktısı",
  csv: "CSV girdileri · CatBoost model çıktısı",
  manual: "Tek öğrenci girdisi · CatBoost model çıktısı",
};
const resultWarning =
  "Bu araştırma skorlarını öğrenciler hakkında otomatik karar vermek için kullanmayın.";
const unavailable =
  "Model servisine şu anda ulaşılamıyor. Bir süre sonra yeniden deneyin.";
const stage = () => $("stage").value;
const stageFields = () =>
  schema?.models?.[stage()]?.features ||
  fields.slice(0, stage() === "kayit" ? 15 : 21);
const options = (field) => schema?.categories?.fields?.[field]?.options || [];
const valueLabel = (field, value) =>
  options(field).find((option) => Number(option.value) === Number(value))
    ?.label ?? value;
const courseName = (value) => valueLabel("Course", value);
const emptyFilters = () => {
  filter = "all";
  query = "";
};
const status = (message) => {
  $("banner").textContent = message;
  $("banner").hidden = !message;
};

let page = 0;
let schema = null;
let selected = null;
let currentReceipt = "";
let unavailableService = false;
let working = false;
let filter = "all";
let query = "";
let routeVersion = 0;
const lists = {};
const drafts = {};

function writeRoute(replace = false) {
  const url = new URL(location.href);
  url.searchParams.set("asama", stage());
  url.hash =
    routes[page] + (page === 5 && currentReceipt ? "/" + currentReceipt : "");
  if (url.href !== location.href)
    history[replace ? "replaceState" : "pushState"]({}, "", url);
}

function go(nextPage, replace = false) {
  routeVersion++;
  page = nextPage;
  $("error").textContent = "";
  writeRoute(replace);
  render();
  window.scrollTo(0, 0);
}

function showDetail(row) {
  const { receipt, ...snapshot } = row;
  currentReceipt = receipt;
  selected = snapshot;
  try {
    sessionStorage.setItem(
      "akademik-detay-" + receipt,
      JSON.stringify(snapshot),
    );
  } catch {}
  go(5);
}

function buttonNav() {
  $("nav").innerHTML = [0, 6, 1, 2, 3, 7, 4]
    .map((i) => {
      const active =
        page === i ||
        (page === 5 && i === (selected?.source === "manual" ? 2 : 1));
      return `<button ${active ? 'class="active" aria-current="page"' : ""} data-page="${i}">${["▦", "☷", "＋", "◷", "ⓘ", "·", "▤", "◇"][i]} &nbsp; ${names[i]}</button>`;
    })
    .join("");
  document
    .querySelectorAll("[data-page]")
    .forEach((b) => (b.onclick = () => go(+b.dataset.page)));
}

function table(rows) {
  return `<div class="tablewrap student-table"><table aria-label="Öğrenci sonuçları">
    <thead><tr><th scope="col">Öğrenci</th><th scope="col">Bölüm</th><th scope="col">Tahmini risk</th><th scope="col">Kademe</th><th scope="col">İncele</th></tr></thead>
    <tbody>${rows
      .map(
        (
          r,
        ) => `<tr><td><strong>${esc(r.id)}</strong></td><td>${esc(courseName(r.course))}</td>
      <td><small class="cell-label" aria-hidden="true">Tahmini risk</small><strong>${pct(r.risk_probability)}</strong></td>
      <td class="${esc(r.tier)}"><small class="cell-label" aria-hidden="true">Kademe</small>${esc(r.tier_label)}</td>
      <td><button data-id="${esc(r.id)}" aria-label="${esc(r.id)} detay">Detay →</button></td></tr>`,
      )
      .join("")}</tbody>
    </table></div>`;
}

function detailPage() {
  const r = selected;
  const back = `<div class="toolbar"><button id="backDetail">← ${r?.source === "manual" ? "Tek öğrenci tahminine dön" : "Öğrenci analizine dön"}</button></div>`;
  if (!r) {
    const message =
      currentReceipt && !$("error").textContent
        ? "Öğrenci detayı yükleniyor…"
        : "Görüntülemek için öğrenci listesinden bir kayıt seçin.";
    return back + `<div class="panel muted">${message}</div>`;
  }
  const max = Math.max(1, ...r.top_factors.map((f) => Math.abs(f.shap)));
  return (
    back +
    `<p class="note">${esc(sourceNotes[r.source])}</p><div class="panel section">
    <div class="spread"><div><small>${esc(r.id)} · ${esc(courseName(r.course))}</small><div id="detail-score" class="metric ${esc(r.tier)}">${pct(r.risk_probability)}</div></div><span class="tag ${esc(r.tier)}">${esc(r.tier_label)}</span></div>
    <small>CatBoost ${esc(r.model_version)} · ${stageNames[r.stage]}</small>
    <p class="note">${resultWarning}</p>
    ${r.flags.length ? `<div class="banner">${r.flags.map((f) => `<p>${esc(f)}</p>`).join("")}</div>` : ""}
    <h2 class="section">Öğrenciye özel SHAP açıklamaları</h2>
    <p>Model bir başlangıç düzeyinden yola çıkar. Bu öğrencide pozitif katkılar skoru yükseltir, negatif katkılar düşürür. Çubuk uzadıkça katkı büyür.</p>
    <p class="note">Aşağıda en güçlü beş katkı gösterilir. Değerler modelin log-odds ölçeğindedir. Yüzde puan olarak okunmaz ve okulu bırakmanın nedenini göstermez.</p>
    ${r.top_factors
      .map((f) => {
        const width = (Math.abs(f.shap) / max) * 50;
        const color = f.shap > 0 ? "red" : "green";
        return `<div class="contribution"><div>${esc(f.label)}<br><small>Değer: ${esc(valueLabel(f.feature, f.value))} · ${esc(f.direction)}</small></div>
        <div class="axis" aria-hidden="true"><i style="left:${f.shap >= 0 ? 50 : 50 - width}%;width:${width}%;background:var(--${color})"></i></div>
        <b class="${f.shap > 0 ? "yuksek" : f.shap < 0 ? "dusuk" : ""}">${f.shap > 0 ? "+" : ""}${fmt(f.shap)}</b></div>`;
      })
      .join("")}
    <p class="note">Bu detay bağlantısı skoru ve katkı özetini içerir. Yalnızca sentetik sonuçların bağlantısını paylaşın.</p></div>`
  );
}

function analysis() {
  const list = lists[stage()];
  if (!list)
    return `<div class="panel muted">${working ? "Öğrenciler analiz ediliyor…" : "Sonuçları görmek için örnek veriyle analiz başlatın veya CSV yükleyin."}</div>`;
  const rows = list.rows
    .filter(
      (r) =>
        (filter === "all" || r.tier === filter) &&
        `${r.id} ${courseName(r.course)}`
          .toLocaleLowerCase("tr")
          .includes(query.trim().toLocaleLowerCase("tr")),
    )
    .sort((a, b) => b.risk_probability - a.risk_probability);
  const levels = [
    ["all", "Tüm risk seviyeleri"],
    ["yuksek", tierLabel("yuksek")],
    ["izlenecek", tierLabel("izlenecek")],
    ["dusuk", tierLabel("dusuk")],
  ];
  return `<p class="note">${sourceNotes[list.source]}. ${resultWarning}</p>
    <div class="panel"><div class="filter-controls">
      <label for="search">Öğrenci veya bölüm ara<input id="search" type="search" value="${esc(query)}"></label>
      <label for="filter">Risk kademesi<select id="filter">${levels
        .map(
          ([key, label]) =>
            `<option value="${key}" ${key === filter ? "selected" : ""}>${label}</option>`,
        )
        .join("")}</select></label></div>
    ${rows.length ? table(rows) : '<p>Sonuç bulunamadı.</p><button id="resetFilters">Filtreleri temizle</button>'}
    <p class="note" role="status">${rows.length} kayıt</p></div>`;
}

function form() {
  return `<div class="panel"><h2>${stage() === "kayit" ? "Kayıt bilgileri" : "Kayıt ve akademik bilgiler"}</h2>
    <p class="muted">${schema ? "Form sentetik bir profil ile başlar. Değerleri değiştirerek tahmin oluşturabilirsiniz." : "Tahmin servisi hazır olduğunda formu kullanabilirsiniz."}</p>
    <form id="prediction"><div class="formgrid">${stageFields()
      .map((f, i) => {
        const categories = options(f);
        const label = labels[fields.indexOf(f)] || f;
        const value = drafts[stage()]?.[f] ?? schema?.example?.[f] ?? "";
        const input = categories.length
          ? `<select required id="f${i}" data-field="${esc(f)}"><option value="">Seçiniz</option>${categories
              .map(
                (o) =>
                  `<option value="${esc(o.value)}" ${value !== "" && Number(value) === o.value ? "selected" : ""}>${esc(o.label)}</option>`,
              )
              .join("")}</select>`
          : `<input id="f${i}" data-field="${esc(f)}" type="number" step="any" required value="${esc(value)}">`;
        return `<div class="field"><label for="f${i}">${esc(label)}</label>${input}</div>`;
      })
      .join(
        "",
      )}</div><div class="toolbar"><button class="primary" ${!schema || working ? "disabled" : ""}>Risk tahmini oluştur</button></div></form></div>`;
}

const globalShap = [
  ["Curricular units 1st sem (approved)", 1.729],
  ["Curricular units 1st sem (grade)", 0.516],
  ["Age at enrollment", 0.392],
  ["Course", 0.381],
  ["Scholarship holder", 0.367],
  ["Curricular units 1st sem (enrolled)", 0.361],
  ["Application mode", 0.167],
  ["Curricular units 1st sem (credited)", 0.116],
  ["Admission grade", 0.112],
  ["Father's qualification", 0.096],
  ["Curricular units 1st sem (evaluations)", 0.085],
  ["Daytime/evening attendance", 0.084],
  ["Previous qualification (grade)", 0.072],
  ["Mother's occupation", 0.07],
  ["Father's occupation", 0.07],
  ["Marital status", 0.051],
  ["Application order", 0.044],
  ["Mother's qualification", 0.039],
  ["Displaced", 0.026],
  ["Previous qualification", 0.023],
  ["Curricular units 1st sem (without evaluations)", 0.016],
];
const sourceLink =
  '<a href="https://github.com/burakkalindamarr/student-dropout-early-warning/blob/main/ml/docs/MODEL_KARTI.md" target="_blank" rel="noopener">Araştırma model kartı ↗</a>';
const shapLink =
  '<a href="https://github.com/burakkalindamarr/student-dropout-early-warning/blob/main/ml/reports/tables/shap_final_ortalama.csv" target="_blank" rel="noopener">Global SHAP kaynak tablosu ↗</a>';
const num = (v) => v.toFixed(3).replace(".", ",");
const metricCards = (items) =>
  `<div class="cards">${items.map(([l, v, n]) => `<div class="panel"><small>${l}</small><div class="metric">${v}</div><small>${n}</small></div>`).join("")}</div>`;
const barRow = (name, value, color = "var(--accent)", max = 1, display) =>
  `<div class="lineitem"><div class="spread"><span>${esc(name)}</span><b>${display ?? num(value)}</b></div><div class="bar"><i style="width:${Math.max(0, Math.min(100, (value / max) * 100))}%;background:${color}"></i></div></div>`;
const section = (title, body) =>
  `<div class="panel section"><h2>${title}</h2>${body}</div>`;
const perfData = {
  kayit: [
    [0.5, 0.391, 0.238],
    [0.798, 0.713, 0.177],
    [0.8, 0.719, 0.176],
  ],
  donem1: [
    [0.5, 0.391, 0.238],
    [0.921, 0.911, 0.099],
    [0.925, 0.916, 0.097],
  ],
};
const thresholdData = {
  kayit: [
    [0.2, 0.901, 0.517, 0.541, 0.682],
    [0.3, 0.828, 0.58, 0.386, 0.559],
    [0.4, 0.726, 0.636, 0.267, 0.446],
    [0.5, 0.587, 0.683, 0.175, 0.336],
    [0.6, 0.461, 0.727, 0.111, 0.248],
  ],
  donem1: [
    [0.2, 0.887, 0.726, 0.215, 0.479],
    [0.3, 0.849, 0.792, 0.144, 0.42],
    [0.4, 0.802, 0.835, 0.102, 0.376],
    [0.5, 0.761, 0.879, 0.067, 0.339],
    [0.6, 0.725, 0.913, 0.044, 0.311],
  ],
};
const subgroupData = {
  kayit: [0.286, 0.637, 0.841, 0.636, 0.119],
  donem1: [0.635, 0.776, 0.872, 0.796, 0.425],
};

function overview() {
  return (
    metricCards([
      ["Analiz örneklemi", "3.630", "4.424 ham kayıt"],
      ["Dönem başı ROC-AUC", "0,800", "15 değişken"],
      ["1. dönem sonu ROC-AUC", "0,925", "21 değişken"],
      ["Okul bırakma oranı", "%39,15", "Veri seti"],
    ]) +
    `<div class="grid"><div class="panel"><h2>Araştırmanın amacı</h2><p>Okulu bırakma riskini iki farklı zaman noktasında tahmin etmek ve modelin değişkenlere bağımlılığını SHAP ile incelemek.</p><h2 class="section">Hedef sınıf dağılımı</h2>${barRow("Okulu bırakan", 0.3915, "var(--red)", 1, "%39,15")}${barRow("Mezun", 0.6085, "var(--green)", 1, "%60,85")}</div><div class="panel"><h2>Model performansı</h2>${barRow("Dönem başı", 0.8, "#648ca5", 1, "0,800 ± 0,016")}${barRow("1. dönem sonu", 0.925, "var(--accent)", 1, "0,925 ± 0,011")}<p class="note">ROC-AUC · 3 tekrarlı, 5 katlı tabakalı çapraz doğrulama.</p></div></div><div class="grid"><div class="panel"><h2>Dönem başı · Öne çıkan değişkenler</h2>${registrationShap
      .slice(0, 5)
      .map(([f, v]) =>
        barRow(labels[fields.indexOf(f)] || f, v, "#648ca5", 1.8),
      )
      .join(
        "",
      )}</div><div class="panel"><h2>1. dönem sonu · Öne çıkan değişkenler</h2>${globalShap
      .slice(0, 5)
      .map(([f, v]) =>
        barRow(labels[fields.indexOf(f)] || f, v, "var(--accent)", 1.8),
      )
      .join("")}</div></div>`
  );
}
function dataset() {
  return (
    metricCards([
      ["Ham veri", "4.424", "Öğrenci kaydı"],
      ["Analiz edilen", "3.630", "Sonucu belirli kayıtlar"],
      ["Analiz dışı", "794", "Enrolled"],
      ["Dropout oranı", "%39,15", "Analiz edilen kayıtlar"],
    ]) +
    `<div class="grid"><div class="panel"><h2>Örneklem seçimi</h2>${barRow("Analiz edilen", 3630, "var(--accent)", 4424, "3.630 öğrenci")}${barRow("Analiz dışı", 794, "#9aabb9", 4424, "794 öğrenci")}<p>Sonucu henüz belli olmayan Enrolled öğrenciler dışarıda tutulmuştur.</p></div><div class="panel"><h2>Hedef sınıf dağılımı</h2>${barRow("Okulu bırakan", 0.3915, "var(--red)", 1, "%39,15")}${barRow("Mezun", 0.6085, "var(--green)", 1, "%60,85")}<p class="note">3.630 kayıt; model kartındaki yuvarlanmış bırakma oranından.</p></div></div><div class="grid"><div class="panel"><h2>Yaş dağılımı</h2>${[
      ["20 yaş ve altı", 2080],
      ["21–25 yaş", 646],
      ["25 yaş üzeri", 904],
    ]
      .map(([n, v]) =>
        barRow(
          n,
          v,
          "var(--accent)",
          3630,
          fmt(v) + " öğrenci · " + pct(v / 3630),
        ),
      )
      .join("")}</div><div class="panel"><h2>Burs dağılımı</h2>${[
      ["Bursu olmayan", 2661],
      ["Burslu", 969],
    ]
      .map(([n, v]) =>
        barRow(
          n,
          v,
          "var(--accent)",
          3630,
          fmt(v) + " öğrenci · " + pct(v / 3630),
        ),
      )
      .join(
        "",
      )}<h2 class="section">Cinsiyet dağılımı (denetim değişkeni)</h2>${[
      ["Kadın", 2381],
      ["Erkek", 1249],
    ]
      .map(([n, v]) =>
        barRow(n, v, "#648ca5", 3630, fmt(v) + " öğrenci · " + pct(v / 3630)),
      )
      .join(
        "",
      )}<p class="note">Cinsiyet model girdisi değildir.</p></div></div>${section("Veri kaynağı ve kapsam", '<p>UCI Predict Students’ Dropout and Academic Success, Portekiz’de bir yükseköğretim kurumu. Tablolar gerçek model kartındaki analiz örneklemine aittir. Ham veri bu sunumda yeniden işlenmediğinden bölüm bazlı gerçek dağılım uydurulmamıştır.</p><a href="https://doi.org/10.24432/C5MC89" target="_blank" rel="noopener">UCI veri seti ↗</a> · ' + sourceLink)}`
  );
}
function thresholdChart(data) {
  const x = (i) => 55 + i * 100,
    y = (v) => 215 - v * 180;
  return `<svg viewBox="0 0 500 250" width="100%" role="img" aria-label="Risk eşiklerine göre performans"><g font-size="10" fill="currentColor" opacity=".7">${[0, 0.25, 0.5, 0.75, 1].map((v) => `<line x1="55" y1="${y(v)}" x2="455" y2="${y(v)}" stroke="currentColor" opacity=".17"/><text x="43" y="${y(v) + 3}" text-anchor="end">${Math.round(v * 100)}%</text>`).join("")}${data.map((r, i) => `<text x="${x(i)}" y="234" text-anchor="middle">${pct(r[0])}</text>`).join("")}</g>${[
    [1, "#287e9b"],
    [2, "#31826a"],
    [3, "#bd4e49"],
  ]
    .map(
      ([col, color]) =>
        `<polyline fill="none" stroke="${color}" stroke-width="3" points="${data.map((r, i) => x(i) + "," + y(r[col])).join(" ")}"/>${data.map((r, i) => `<circle cx="${x(i)}" cy="${y(r[col])}" r="4" fill="${color}"><title>${pct(r[0])}: ${pct(r[col])}</title></circle>`).join("")}`,
    )
    .join(
      "",
    )}</svg><div class="legend"><span style="color:#287e9b">● Duyarlılık</span><span class="dusuk">● Kesinlik</span><span class="yuksek">● Yanlış alarm</span></div>`;
}
function performance() {
  const s = stage(),
    m = perfData[s],
    t = thresholdData[s],
    a = m[2];
  return `<p class="note">3 tekrarlı, 5 katlı tabakalı çapraz doğrulama.</p>${metricCards(
    [
      ["ROC-AUC", num(a[0]), "Ayırt etme gücü"],
      ["PR-AUC", num(a[1]), "Pozitif sınıf performansı"],
      ["Brier skoru", num(a[2]), "Düşük daha iyi"],
      [
        "%50 eşikte duyarlılık",
        pct(t[3][1]),
        "Gerçek bırakma vakalarının oranı",
      ],
    ],
  )}<div class="grid"><div class="panel"><h2>İki aşamanın karşılaştırması</h2>${barRow("Dönem başı", 0.8, "#648ca5", 1, "0,800 ± 0,016")}${barRow("1. dönem sonu", 0.925, "var(--accent)", 1, "0,925 ± 0,011")}<p>ROC-AUC farkı 0,125; doğruluk farkı olarak yorumlanamaz.</p></div><div class="panel"><h2>Algoritma karşılaştırması</h2>${m.map((r, i) => barRow(["Taban çizgisi", "Lojistik regresyon", "CatBoost"][i], r[0], ["#9aabb9", "#648ca5", "var(--accent)"][i])).join("")}<p>CatBoost ve lojistik regresyon istatistiksel olarak ayırt edilemiyor; CatBoost açıklanabilirlik yaklaşımı nedeniyle seçildi.</p></div></div>${section("Tüm metrikler", `<div class="tablewrap"><table><thead><tr><th>Model</th><th>ROC-AUC ↑</th><th>PR-AUC ↑</th><th>Brier ↓</th></tr></thead><tbody>${m.map((r, i) => `<tr><td>${["Taban çizgisi", "Lojistik regresyon", "CatBoost"][i]}</td>${r.map((v) => `<td>${num(v)}</td>`).join("")}</tr>`).join("")}</tbody></table></div><p class="note">Bootstrap %95 güven aralığı (out-of-fold ROC-AUC): kayıt 0,784–0,812; dönem sonu 0,913–0,932.</p>`)}<div class="grid"><div class="panel"><h2>Eşik analizi</h2>${thresholdChart(t)}<p>Eşik yükseldikçe duyarlılık ve yanlış alarm azalır; kesinlik artar.</p></div><div class="panel"><h2>Eşik tablosu</h2><div class="tablewrap"><table><thead><tr><th>Eşik</th><th>Duyarlılık</th><th>Kesinlik</th><th>Yanlış alarm</th><th>İşaretlenen</th></tr></thead><tbody>${t.map((r) => `<tr>${r.map((v) => `<td>${pct(v)}</td>`).join("")}</tr>`).join("")}</tbody></table></div><p class="note">%30 ve %50 eşikleri araştırmada kullanılan gösterim kademeleridir.</p></div></div><div class="grid"><div class="panel"><h2>Kalibrasyon ve Brier</h2>${barRow("Dönem başı", 0.176, "#648ca5", 0.25)}${barRow("1. dönem sonu", 0.097, "var(--accent)", 0.25)}<p>Brier olasılık tahminindeki ortalama karesel hatayı ölçer. Dönem başı yüksek risk diliminde tahmin yaklaşık %88, gerçekleşen yaklaşık %82 olarak raporlanmıştır.</p></div><div class="panel"><h2>Alt grup duyarlılığı · %50 eşik</h2>${subgroupData[s].map((v, i) => barRow(["20 yaş ve altı", "21–25 yaş", "25 yaş üzeri", "Bursu olmayan", "Burslu"][i], v, i === 4 ? "var(--amber)" : "var(--accent)", 1, pct(v))).join("")}<p>Genç ve burslu gruplarda yakalama oranı daha düşüktür.</p></div></div>${section("Bilimsel yorum", "<p>İlk dönem sonuçları ayrıştırma gücünü artırmaktadır. Tek bir Portekiz kurumunun verileriyle elde edilen sonuçlar başka bir kurum için doğrulanmış değildir.</p>" + sourceLink)}`;
}

const registrationShap = [
  ["Course", 0.569881995535065],
  ["Scholarship holder", 0.5437671636643305],
  ["Age at enrollment", 0.3280532434923712],
  ["Application mode", 0.25149948479855383],
  ["Admission grade", 0.15270683066774277],
  ["Previous qualification (grade)", 0.12614313718051856],
  ["Mother's occupation", 0.1075770486268128],
  ["Father's qualification", 0.0708690591971628],
  ["Father's occupation", 0.0686413815512177],
  ["Mother's qualification", 0.06473012877848262],
  ["Application order", 0.06370885780004001],
  ["Daytime/evening attendance", 0.05501233546613663],
  ["Marital status", 0.04746284152913572],
  ["Previous qualification", 0.03188073980188431],
  ["Displaced", 0.02386622013620173],
];
function xai() {
  const common = registrationShap.map(([f, v]) => [
    f,
    v,
    globalShap.find(([n]) => n === f)[1],
  ]);
  const name = (f) => labels[fields.indexOf(f)] || f;
  return `<div class="grid"><div class="panel"><h2>Global SHAP · Dönem başı</h2><p class="note">15 değişken · Ortalama |SHAP| (log-odds)</p>${registrationShap.map(([f, v]) => barRow(name(f), v, "#648ca5", 1.8)).join("")}<p><a href="/shap_kayit_ortalama.csv" download>CSV dosyasını indir ↓</a></p></div><div class="panel"><h2>Global SHAP · 1. dönem sonu</h2><p class="note">21 değişken · Ortalama |SHAP| (log-odds)</p>${globalShap.map(([f, v]) => barRow(name(f), v, "var(--accent)", 1.8)).join("")}<p>${shapLink}</p></div></div><div class="panel section"><h2>Ortak 15 değişkenin karşılaştırılması</h2><div class="legend"><span style="color:#648ca5">● Dönem başı</span><span style="color:var(--accent)">● 1. dönem sonu</span></div>${common.map(([f, a, b]) => `<div style="padding:9px 0;border-bottom:1px solid var(--line)"><strong>${esc(name(f))}</strong><div style="display:grid;grid-template-columns:minmax(90px,1fr) 50px;gap:5px;align-items:center;margin-top:5px"><div class="bar" style="height:10px"><i style="width:${(a / 0.6) * 100}%;background:#648ca5"></i></div><small>${num(a)}</small><div class="bar" style="height:10px"><i style="width:${(b / 0.6) * 100}%;background:var(--accent)"></i></div><small>${num(b)}</small></div></div>`).join("")}<p class="note">Ortak değişkenler için 0–0,6 ölçeği.</p></div><div class="grid"><div class="panel"><h2>Akademik ve kayıt bilgilerinin katkısı</h2>${barRow("1. dönem akademik göstergeleri (6)", 2.007, "var(--accent)", 2.2)}${barRow("Kayıt bilgileri (15)", 0.912, "#648ca5", 2.2)}<p>Birinci dönem modelinde akademik grubun ortalama mutlak toplam katkısı yaklaşık 2,2 kat büyüktür.</p></div><div class="panel"><h2>Bulgular</h2><p><strong>Dönem başı:</strong> Bölüm, burs durumu ve kayıt yaşı en önemli değişkenlerdir.</p><p><strong>1. dönem sonu:</strong> Geçilen ders sayısı ve dönem not ortalaması öne çıkar.</p><p class="note">Global SHAP katkı büyüklüğünü gösterir; yönünü veya nedenselliği göstermez.</p></div></div>`;
}
function method() {
  return (
    section(
      "Araştırmanın amacı",
      "<p>Okulu bırakma riskini iki farklı zaman noktasında tahmin etmek; ilk dönem akademik göstergelerinin tahmin performansına katkısını ve modelin değişkenlere bağımlılığını incelemek.</p>",
    ) +
    `<div class="panel section"><h2>Araştırma akışı</h2><div class="pipeline">${[
      ["01", "Veri hazırlama", "4.424 → 3.630 kayıt"],
      ["02", "Değişken seçimi", "15 kayıt + 6 akademik özellik"],
      ["03", "Model eğitimi", "CatBoost ve lojistik regresyon"],
      ["04", "Değerlendirme", "3 × 5 tabakalı CV"],
      ["05", "Açıklama", "TreeSHAP ve alt grup analizi"],
    ]
      .map(
        ([i, t, d]) =>
          `<div><span class="stepnum">${i}</span><strong>${t}</strong><small>${d}</small></div>`,
      )
      .join(
        "",
      )}</div></div><div class="grid"><div class="panel"><h2>Dönem başı · 15 değişken</h2><div class="featurelist">${labels
      .slice(0, 15)
      .map((l) => `<span>${esc(l)}</span>`)
      .join(
        "",
      )}</div></div><div class="panel"><h2>1. dönem sonu · 21 değişken</h2><p>15 kayıt bilgisine ek olarak:</p><div class="featurelist">${labels
      .slice(15)
      .map((l) => `<span>${esc(l)}</span>`)
      .join(
        "",
      )}</div><p>CatBoost: 500 iterasyon, öğrenme oranı 0,05, derinlik 6. İç içe CV ile hiperparametre ayarı denendi.</p></div></div>${section("Veri sızıntısı ve deney tasarımı", "<p>İkinci dönem göstergeleri, borç ve harç bilgileri, makroekonomik değişkenler, uyruk, uluslararası statü, özel eğitim ihtiyacı ve cinsiyet model girdilerinden çıkarıldı. Ön işleme CV katlarının içinde yapılır. Nihai model tüm analiz verisiyle eğitilir; performans kanıtı CV sonuçlarıdır; bağımsız test yapılmamıştır.</p>")}${section("Sınırlılıklar", "<p>Tek kurum ve ülke; Enrolled öğrencilerin çıkarılması; burs bilgisinin ölçüm zamanının belirsizliği; alt grup duyarlılık farkları; SHAP’ın nedensellik göstermemesi. Burs çıkarıldığında kayıt ROC-AUC 0,800’den 0,776’ya düşer. Gerçek dünya etkisi ölçülmemiştir. Bu site yalnızca akademik analiz sunumudur; gerçek kişisel veriler yüklenmemelidir.</p>")}${section("Tekrarlanabilirlik ve kaynaklar", '<p>Rastgelelik tohumu 42. Raporlar <code>python -m src.report</code> komutuyla üretilebilir. Hedef: Dropout=1, Graduate=0.</p><p><a href="https://doi.org/10.24432/C5MC89" target="_blank" rel="noopener">UCI veri seti ↗</a> · <a href="https://doi.org/10.3390/data7110146" target="_blank" rel="noopener">Kaynak makale ↗</a> · ' + sourceLink + "</p>")}`
  );
}
function render() {
  buttonNav();
  $("title").textContent = names[page];
  $("crumb").textContent = names[page];
  $("subtitle").textContent = subs[page];
  document
    .querySelector(".analysis-tools")
    .classList.toggle("hide", ![1, 2, 3].includes(page));
  $("privacy").hidden = ![1, 2, 3, 5].includes(page);
  $("content").innerHTML = [
    overview,
    analysis,
    form,
    performance,
    method,
    detailPage,
    dataset,
    xai,
  ][page]();
  if ($("backDetail"))
    $("backDetail").onclick = () => go(selected?.source === "manual" ? 2 : 1);
  document.querySelectorAll("[data-id]").forEach((button) => {
    button.onclick = () =>
      showDetail(
        lists[stage()].rows.find((row) => row.id === button.dataset.id),
      );
  });
  if ($("filter"))
    $("filter").onchange = (e) => {
      filter = e.target.value;
      render();
      $("filter").focus();
    };
  if ($("search"))
    $("search").oninput = (e) => {
      query = e.target.value;
      render();
      $("search").focus();
    };
  if ($("resetFilters"))
    $("resetFilters").onclick = () => {
      emptyFilters();
      render();
      $("search").focus();
    };
  if ($("prediction")) {
    $("prediction").oninput = (e) => {
      if (e.target.dataset.field)
        (drafts[stage()] ??= {})[e.target.dataset.field] = e.target.value;
    };
    $("prediction").onsubmit = (e) => {
      e.preventDefault();
      const record = Object.fromEntries(
        Array.from(
          e.currentTarget.querySelectorAll("[data-field]"),
          (input) => [input.dataset.field, Number(input.value)],
        ),
      );
      runPrediction({ source: "manual", record });
    };
  }
  $("example").disabled = working || (!schema && !unavailableService);
  $("upload").disabled = working || !schema;
  $("template").disabled = !schema;
  $("stage").disabled = working;
}

async function request(path, payload) {
  let response;
  try {
    response = await fetch(path, {
      signal: AbortSignal.timeout(35000),
      ...(payload
        ? {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          }
        : {}),
    });
  } catch {
    throw Error(unavailable);
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || !data) {
    throw Error(
      response.status >= 500 || !data
        ? unavailable
        : data.detail || unavailable,
    );
  }
  return data;
}

async function loadSchema() {
  schema = await request("/api/schema");
  unavailableService = false;
}

async function runPrediction(payload) {
  if (working) return;
  working = true;
  $("error").textContent = "";
  const modelStage = stage();
  const navigation = routeVersion;
  status("CatBoost analizi sürüyor…");
  render();
  try {
    if (!schema) await loadSchema();
    const data = await request("/api/predict", {
      ...payload,
      stage: modelStage,
    });
    if (payload.source !== "manual")
      lists[modelStage] = { source: payload.source, rows: data.rows };
    if (navigation !== routeVersion) return;
    if (payload.source === "manual") showDetail(data.rows[0]);
    else {
      emptyFilters();
      go(1);
    }
  } catch (error) {
    if (!schema) unavailableService = true;
    if (navigation === routeVersion) $("error").textContent = error.message;
  } finally {
    working = false;
    status(!schema && unavailableService ? unavailable : "");
    render();
  }
}

async function restoreRoute() {
  const url = new URL(location.href);
  const requestedStage = url.searchParams.get("asama");
  const [route, token] = url.hash.slice(1).split("/");
  if (stage() !== requestedStage && Object.hasOwn(stageNames, requestedStage)) {
    $("stage").value = requestedStage;
    emptyFilters();
  }
  page = Math.max(0, routes.indexOf(route));
  selected = null;
  currentReceipt = page === 5 ? token || "" : "";
  $("error").textContent = "";
  writeRoute(true);
  const navigation = ++routeVersion;
  const savedReceipt = currentReceipt;
  if (savedReceipt) {
    try {
      const saved = JSON.parse(
        sessionStorage.getItem("akademik-detay-" + savedReceipt),
      );
      if (saved?.stage === stage()) selected = saved;
    } catch {}
  }
  render();
  if (savedReceipt && !selected) {
    try {
      const result = await request("/api/predict", {
        source: "restore",
        stage: stage(),
        receipt: savedReceipt,
      });
      if (routeVersion !== navigation) return;
      selected = result.row;
      try {
        sessionStorage.setItem(
          "akademik-detay-" + savedReceipt,
          JSON.stringify(selected),
        );
      } catch {}
    } catch (error) {
      if (routeVersion !== navigation) return;
      $("error").textContent = error.message;
    }
    render();
  }
}

$("stage").onchange = () => {
  emptyFilters();
  go(page);
};
$("theme").onclick = () => document.body.classList.toggle("dark");
$("example").onclick = () => runPrediction({ source: "example" });
$("upload").onclick = () => $("file").click();
$("file").onchange = async (event) => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file || working) return;
  $("error").textContent = "";
  if (!/\.csv$/i.test(file.name)) {
    $("error").textContent =
      "Yalnızca CSV yükleyin. PDF, PNG ve diğer dosya türleri desteklenmiyor.";
    return;
  }
  if (file.size === 0) {
    $("error").textContent = "CSV dosyası boş.";
    return;
  }
  if (file.size > schema.csv_limits.bytes) {
    $("error").textContent = "CSV dosyası çok büyük. En fazla 256 KB yükleyin.";
    return;
  }
  const modelStage = stage();
  try {
    const bytes = new Uint8Array(await file.arrayBuffer());
    if (
      (bytes[0] === 0x89 &&
        bytes[1] === 0x50 &&
        bytes[2] === 0x4e &&
        bytes[3] === 0x47) ||
      new TextDecoder().decode(bytes.subarray(0, 5)) === "%PDF-"
    ) {
      $("error").textContent =
        "PDF ve PNG desteklenmiyor. Bir CSV dosyası yükleyin.";
      return;
    }
    const csv = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
    if (stage() === modelStage) await runPrediction({ source: "csv", csv });
  } catch {
    $("error").textContent =
      "CSV dosyası okunamadı. Dosyayı UTF-8 biçiminde kaydedin.";
  }
};

$("template").onclick = () => {
  const keys = stageFields();
  const text =
    keys.join(",") +
    "\r\n" +
    keys.map((key) => schema.example[key]).join(",") +
    "\r\n";
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([text], { type: "text/csv;charset=utf-8" }),
  );
  link.download = stage() + "-sablon.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};

window.addEventListener("popstate", restoreRoute);
restoreRoute();
(async () => {
  status("Model servisi kontrol ediliyor…");
  try {
    await loadSchema();
    status("");
  } catch {
    unavailableService = true;
    status(unavailable);
  }
  render();
})();
