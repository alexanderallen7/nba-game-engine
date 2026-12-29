/* The note that shows when you point at a mark on a chart, or reach it with the keyboard. */
(function () {
  "use strict";
  var note = document.createElement("div");
  note.className = "note";
  note.setAttribute("role", "status");
  note.hidden = true;
  document.body.appendChild(note);

  function show(el) {
    note.textContent = el.dataset.tip;
    note.hidden = false;
    var dot = el.querySelector(".dot, .mark, .column") || el, r = dot.getBoundingClientRect(), n = note.getBoundingClientRect();
    var left = Math.min(Math.max(r.left + r.width / 2 - n.width / 2, 8), document.documentElement.clientWidth - n.width - 8);
    var top = r.top - n.height - 10;
    note.style.left = left + "px";
    note.style.top = (top < 8 ? r.bottom + 10 : top) + "px";
  }
  function hide() { note.hidden = true; }
  function on(e) { var el = e.target.closest && e.target.closest("[data-tip]"); if (el) show(el); else hide(); }

  document.addEventListener("pointerover", on);
  document.addEventListener("pointerdown", on);
  document.addEventListener("focusin", on);
  document.addEventListener("focusout", hide);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") hide(); });
  window.addEventListener("scroll", hide, { passive: true });
})();
