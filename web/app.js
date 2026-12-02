const I18N = {
  ar: {
    nav_home: "المساعد", nav_sources: "المصادر", other: "English",
    n911: "الرقم الموحد · الرياض، مكة، المدينة، الشرقية", n997: "الإسعاف — الهلال الأحمر",
    n998: "الدفاع المدني", n999: "الشرطة",
    title: "صف الحالة أو اسأل عن رقم طوارئ",
    lead: "بالعربية أو الإنجليزية. يخبرك سند بالرقم المناسب لمنطقتك، ويعرض الإرشادات الرسمية مع مصادرها.",
    placeholder: "مثال: في تسرب غاز في المطبخ", send: "إرسال", sending: "جارٍ…",
    status_h: "متابعة بلاغ تجريبي", check: "تحقق",
    call: "اتصل", sources: "المصادر", extracted: "ما فهمه سند من رسالتك", flags: "تنبيهات",
    abstained: "لا توجد إجابة موثقة", kinds: {emergency_report: "بلاغ طارئ", info_question: "سؤال", off_topic: "خارج النطاق", needs_human: "يحتاج مراجعة بشرية"},
    error: "تعذر الاتصال بالخادم. في الطوارئ اتصل بـ 911 أو 999.",
    examples: ["في تسرب غاز في المطبخ", "في شخص طاح وما يتنفس", "كيف أطلب الإسعاف؟", "وش أسوي إذا وصلتني رسالة إنذار؟"],
  },
  en: {
    nav_home: "Assistant", nav_sources: "Sources", other: "العربية",
    n911: "Unified · Riyadh, Makkah, Madinah, Eastern Province", n997: "Ambulance — Red Crescent",
    n998: "Civil Defense", n999: "Police",
    title: "Describe the emergency or ask about a number",
    lead: "In Arabic or English. Sanad tells you the right number for your region and shows official guidance with its sources.",
    placeholder: "Example: a car crash on King Fahd Road, Riyadh, someone is bleeding", send: "Send", sending: "Working…",
    status_h: "Check a simulated report", check: "Check",
    call: "Call", sources: "Sources", extracted: "What Sanad understood", flags: "Flags",
    abstained: "No verified answer", kinds: {emergency_report: "Emergency report", info_question: "Question", off_topic: "Out of scope", needs_human: "Needs a person"},
    error: "Could not reach the server. In an emergency call 911 or 999.",
    examples: ["A car crashed on King Fahd Road, Riyadh and someone is bleeding", "I smell gas in my kitchen in Abha", "How do I request an ambulance?", "Does 911 work in my city?"],
  },
};

let lang = "ar";
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));

function setLang(l) {
  lang = l;
  const t = I18N[l];
  document.documentElement.lang = l;
  document.documentElement.dir = l === "ar" ? "rtl" : "ltr";
  document.querySelectorAll("[data-t]").forEach((el) => { if (t[el.dataset.t]) el.textContent = t[el.dataset.t]; });
  $("text").placeholder = t.placeholder;
  $("lang").textContent = t.other;
  $("examples").innerHTML = t.examples.map((e) => `<button type="button" class="chip">${esc(e)}</button>`).join("");
  document.querySelectorAll(".chip").forEach((b) => b.onclick = () => { $("text").value = b.textContent; $("text").focus(); });
}

function linkify(text) {
  return esc(text)
    .replace(/\b(911|997|998|999|993|996|994|937|1919|116111|920000560)\b/g, '<a class="num" href="tel:$1">$1</a>')
    .replace(/\[(S\d{2}\.\d)\]/g, '<sup class="ref">$1</sup>')
    .replace(/\n/g, "<br>");
}

function render(r) {
  const t = I18N[lang];
  const dir = r.language === "ar" ? "rtl" : "ltr";
  const calls = r.call_now.map((n) => `<a class="pill" href="tel:${n.number}"><b>${n.number}</b> ${esc(n.label)}</a>`).join("");
  const cites = r.citations.map((c) => `<li><code>${c.ref}</code> ${esc(c.title)} — ${c.sources.map((s) =>
    `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.publisher)}</a>`).join("، ")}</li>`).join("");
  const ex = r.extraction ? `<details><summary>${t.extracted}</summary><pre dir="ltr">${esc(JSON.stringify(r.extraction, null, 2))}</pre></details>` : "";
  const flags = r.flags.length ? `<p class="flags">${t.flags}: ${r.flags.map((f) => `<code>${esc(f)}</code>`).join(" ")}</p>` : "";
  const urgent = r.extraction && ["critical", "high"].includes(r.extraction.severity);
  return `<article class="card ${urgent ? "urgent" : ""}" dir="${dir}">
    <div class="meta"><span class="tag">${t.kinds[r.kind] || r.kind}</span>${r.abstained ? `<span class="tag warn">${t.abstained}</span>` : ""}<span class="mode">${esc(r.mode)}</span></div>
    ${calls ? `<div class="pills">${calls}</div>` : ""}
    <p class="answer">${linkify(r.answer)}</p>
    ${cites ? `<h3>${t.sources}</h3><ul class="cites">${cites}</ul>` : ""}
    ${ex}${flags}
    </article>`;
}

$("form").onsubmit = async (e) => {
  e.preventDefault();
  const t = I18N[lang], btn = $("send");
  btn.disabled = true; btn.textContent = t.sending;
  try {
    const res = await fetch("/ask", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({text: $("text").value.trim()})});
    if (!res.ok) throw new Error(res.status);
    $("out").innerHTML = render(await res.json());
  } catch {
    $("out").innerHTML = `<article class="card urgent"><p>${t.error}</p></article>`;
  } finally { btn.disabled = false; btn.textContent = t.send; }
};

$("sform").onsubmit = async (e) => {
  e.preventDefault();
  const res = await fetch(`/status/${encodeURIComponent($("sid").value.trim())}`);
  const body = await res.json();
  $("sout").innerHTML = `<pre dir="ltr">${esc(JSON.stringify(res.ok ? body : body.detail, null, 2))}</pre>`;
};

$("lang").onclick = () => setLang(lang === "ar" ? "en" : "ar");
setLang("ar");
