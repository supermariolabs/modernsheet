// Google Analytics only with consent (GDPR): until the visitor chooses, a banner with Accept and Reject (same
// weight); nothing from Google is loaded before Accept. The choice is kept in localStorage; the "Cookie" link
// in the footer opens the banner again. The measurement ID comes from the script tag (data-ga), written by
// tools/build_site.py; without it this file is not included at all.
(function () {
  var me = document.currentScript, id = me && me.getAttribute("data-ga");
  if (!id) return;
  var KEY = "ms-analytics-consent";
  var it = (document.documentElement.lang || "").indexOf("it") === 0;
  var T = it ? {
    text: "Usiamo Google Analytics, con cookie, per contare le visite al sito in forma aggregata. Lo attiviamo solo se accetti; l'app non raccoglie dati.",
    more: "Privacy", yes: "Accetta", no: "Rifiuta", url: "/it/privacy/#statistiche-del-sito"
  } : {
    text: "We use Google Analytics, with cookies, to count visits to the site in aggregate. It is on only if you accept; the app collects no data.",
    more: "Privacy", yes: "Accept", no: "Reject", url: "/en/privacy/#site-statistics"
  };

  function load() {
    if (window.__msGa) return;
    window.__msGa = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    gtag("consent", "default", { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied",
                                  analytics_storage: "granted" });
    gtag("js", new Date());
    gtag("config", id, { anonymize_ip: true, allow_google_signals: false, allow_ad_personalization_signals: false });
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(id);
    document.head.appendChild(s);
  }

  function forget() {        // after a "Reject" that changes an earlier "Accept": remove Google's cookies
    document.cookie.split(";").forEach(function (c) {
      var name = c.split("=")[0].trim();
      if (name.indexOf("_ga") === 0) {
        document.cookie = name + "=; Max-Age=0; path=/; domain=." + location.hostname.replace(/^www\./, "");
        document.cookie = name + "=; Max-Age=0; path=/";
      }
    });
  }

  function choose(value) {
    var before = localStorage.getItem(KEY);
    try { localStorage.setItem(KEY, value); } catch (e) {}
    hide();
    if (value === "granted") load();
    else if (before === "granted") { forget(); location.reload(); }
  }

  var box;
  function hide() { if (box) { box.remove(); box = null; } }
  function show() {
    if (box) return;
    box = document.createElement("div");
    box.className = "consent";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", "Cookie");
    var p = document.createElement("p");
    p.textContent = T.text + " ";
    var a = document.createElement("a");
    a.href = T.url;
    a.textContent = T.more;
    p.appendChild(a);
    var row = document.createElement("div");
    row.className = "consent-buttons";
    [[T.no, "denied"], [T.yes, "granted"]].forEach(function (b) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = b[0];
      btn.addEventListener("click", function () { choose(b[1]); });
      row.appendChild(btn);
    });
    box.appendChild(p);
    box.appendChild(row);
    document.body.appendChild(box);
  }

  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  if (saved === "granted") load();
  document.addEventListener("DOMContentLoaded", function () {
    if (!saved) show();
    document.querySelectorAll("[data-cookie-settings]").forEach(function (link) {
      link.addEventListener("click", function (e) { e.preventDefault(); show(); });
    });
  });
})();
