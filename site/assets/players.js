/* Finding and sorting players. Without scripts the whole table is still there, in order of rating. */
(function () {
  "use strict";
  var table = document.getElementById("rated");
  if (!table) return;
  var body = table.tBodies[0], rows = Array.prototype.slice.call(body.rows), find = document.getElementById("find"), team = document.getElementById("team"), order = document.getElementById("order"), none = document.getElementById("none");
  var plain = function (s) { return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); };
  rows.forEach(function (r) { r.plain = plain(r.dataset.name); });

  function update() {
    var words = plain(find.value.trim()), left = 0, by = order.value;
    rows.sort(function (a, b) { return b.dataset[by] - a.dataset[by] || a.rowIndex - b.rowIndex; }).forEach(function (r) {
      r.hidden = !(r.plain.indexOf(words) >= 0 && (!team.value || r.dataset.team === team.value));
      if (!r.hidden) left++;
      body.appendChild(r);
    });
    none.hidden = left > 0;
  }
  document.getElementById("pick").hidden = false;
  [find, team, order].forEach(function (el) { el.addEventListener("input", update); });
})();
