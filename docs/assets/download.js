// Download page: show only the card of the visitor's platform, with a link to every platform.
// <div class="grid" data-platforms>          → the cards; each card has data-platform="macos|windows|linux|android|ios"
// <p data-platform-note hidden>              → filled with "Download for NAME" + a link that shows all the platforms
// Without JavaScript, with an unknown platform, or with #all in the address, every card stays visible (as before).
// Static text only (no data from outside): the note is built with text nodes, never as HTML.
(function () {
  var grid = document.querySelector("[data-platforms]");
  var note = document.querySelector("[data-platform-note]");
  if (!grid || !note) return;
  var it = (document.documentElement.lang || "").indexOf("it") === 0;
  var NAMES = { macos: "Mac", windows: "Windows", linux: "Linux", android: "Android", ios: "iPad / iPhone" };

  function detect() {
    var ua = navigator.userAgent || "";
    var hint = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "";
    // iPadOS asks for desktop pages and calls itself a Mac: a touch screen gives it away
    if (/iPad|iPhone|iPod/.test(ua) || (/Mac/.test(hint) && navigator.maxTouchPoints > 1)) return "ios";
    if (/Android/i.test(ua) || /Android/i.test(hint)) return "android";
    if (/CrOS/.test(ua) || /Chrome OS/i.test(hint)) return null;       // Chromebooks: no app of their own
    if (/Win/i.test(hint) || /Windows/.test(ua)) return "windows";
    if (/Mac/i.test(hint) || /Macintosh|Mac OS X/.test(ua)) return "macos";
    if (/Linux/i.test(hint) || /Linux|X11/.test(ua)) return "linux";
    return null;
  }

  var mine = detect();
  var card = mine && grid.querySelector('[data-platform="' + mine + '"]');
  if (!card) return;                                                    // unknown: all the cards, as without JS
  card.classList.add("mine");

  function link(text, href, onclick) {
    var a = document.createElement("a");
    a.textContent = text;
    a.href = href;
    a.addEventListener("click", onclick);
    return a;
  }
  function render() {
    var all = location.hash === "#all";
    grid.classList.toggle("picked", !all);
    note.textContent = "";
    if (all) {
      note.appendChild(document.createTextNode(it ? "Tutte le piattaforme · " : "Every platform · "));
      note.appendChild(link(it ? "solo " + NAMES[mine] : "only " + NAMES[mine], location.pathname, function (e) {
        e.preventDefault();
        history.pushState(null, "", location.pathname);
        render();
      }));
    } else {
      note.appendChild(document.createTextNode((it ? "Download per " : "Download for ") + NAMES[mine] + " · "));
      note.appendChild(link(it ? "tutte le piattaforme" : "every platform", "#all", function (e) {
        e.preventDefault();
        history.pushState(null, "", "#all");
        render();
      }));
    }
    note.hidden = false;
  }
  window.addEventListener("popstate", render);
  window.addEventListener("hashchange", render);
  render();
})();
