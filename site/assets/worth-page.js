/* The player page: pick a game, sit a player or bring one back, and watch the forecast move. worth.js does the arithmetic. */
(function () {
  "use strict";
  var room = document.getElementById("tool"), names = JSON.parse(document.getElementById("teams").textContent), data, game, moves = {}, gone = false;
  var $ = function (id) { return document.getElementById(id); };
  var team = function (abbr) { return names[abbr] || abbr; };

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function round(x, d) { return (Math.sign(x) * Math.round(Math.abs(x) * Math.pow(10, d) + 1e-9) / Math.pow(10, d) + 0).toFixed(d); }
  function lead(margin) { return Math.abs(margin) < 0.05 ? "Even" : team(margin > 0 ? game.home : game.away) + " by " + round(Math.abs(margin), 1); }
  function signed(x) { var t = round(x, 1); return x > 0 && t !== "0.0" ? "+" + t : t === "-0.0" ? "0.0" : t; }

  function saved() {
    var q = new URLSearchParams(location.hash.slice(1)), out = {};
    (q.get("out") || "").split(",").filter(Boolean).forEach(function (p) { out[p] = "out"; });
    (q.get("in") || "").split(",").filter(Boolean).forEach(function (p) { out[p] = "in"; });
    return { game: q.get("game"), moves: out };
  }
  function save() {
    var of = function (kind) { return Object.keys(moves).filter(function (p) { return moves[p] === kind; }).join(","); }, q = "game=" + game.game_id;
    if (of("out")) q += "&out=" + of("out");
    if (of("in")) q += "&in=" + of("in");
    history.replaceState(null, "", "#" + q);
  }

  function list(words) { return words.length < 2 ? words.join("") : words.slice(0, -1).join(", ") + " and " + words[words.length - 1]; }

  function sides(result) {
    ["home", "away"].forEach(function (where, s) {
      var side = game.sides[s], now = result.now[s], was = result.before[s], box = $(where + "-players"), rows = [];
      side.players.forEach(function (p, i) {
        if (p.in || moves[p.id] === "in" || p.base[0] >= 10) rows.push({ p: p, now: now.minutes[i], was: was.minutes[i], on: moves[p.id] === "in" || (p.in && moves[p.id] !== "out") });
      });
      rows.sort(function (a, b) { return b.was - a.was || b.p.base[0] - a.p.base[0]; });
      var focus = document.activeElement && document.activeElement.dataset.id;
      box.textContent = "";
      rows.filter(function (r) { return r.was >= 3 || r.now >= 3 || moves[r.p.id] || !r.p.in; }).forEach(function (r) {
        var tr = el("tr", r.on ? {} : { "class": "sits" }), who = el("th", { scope: "row" }, r.p.name), change = r.now - r.was, cell = el("td", { "class": "num" });
        if (!r.p.in && moves[r.p.id] !== "in") who.appendChild(el("span", { "class": "why" }, r.p.out === "Not in the lineup" ? "not expected" : "out, " + r.p.out.toLowerCase()));
        var doubt = r.p.in && r.p.times < 1 && moves[r.p.id] === undefined;
        if (doubt) who.appendChild(el("span", { "class": "why" }, "doubtful"));
        tr.appendChild(who);
        tr.appendChild(el("td", { "class": "num" }, round(r.now, 0)));
        cell.textContent = Math.abs(change) < 0.05 ? "" : signed(change);
        tr.appendChild(cell);
        var act = el("td", { "class": "act" });
        (moves[r.p.id] ? ["undo"] : doubt ? ["out", "in"] : r.p.in ? ["out"] : ["in"]).forEach(function (move) {
          var word = { undo: "Undo", out: "Sit", "in": "Play" }[move];
          act.appendChild(el("button", { type: "button", "data-id": r.p.id, "data-move": move, "aria-label": word + " " + r.p.name }, word));
        });
        tr.appendChild(act);
        box.appendChild(tr);
      });
      if (focus) { var again = box.querySelector('[data-id="' + focus + '"]'); if (again) again.focus(); }
    });
  }

  function draw() {
    var r = Worth.again(data.model, game, moves), p = Math.round(r.p * 100), was = Math.round(game.p_home * 100), moved = Object.keys(moves).length > 0, d = r.margin - game.margin;
    $("home-name").textContent = team(game.home);
    $("away-name").textContent = team(game.away);
    $("home-title").textContent = team(game.home);
    $("away-title").textContent = team(game.away);
    $("home-p").textContent = p + "%";
    $("away-p").textContent = 100 - p + "%";
    $("home-p").classList.toggle("up", p > 50);
    $("away-p").classList.toggle("up", p < 50);
    $("ball").style.transform = "translate(" + (5.25 + 83.5 * r.p) + "px, 8px)";
    $("was").setAttribute("transform", "translate(" + (5.25 + 83.5 * game.p_home) + " 8)");
    $("was").style.opacity = moved ? 1 : 0;
    $("margin").textContent = lead(r.margin);
    var out = [], back = [];
    game.sides.forEach(function (s) { s.players.forEach(function (x) { if (moves[x.id] === "out") out.push(x.name); if (moves[x.id] === "in") back.push(x.name); }); });
    var first = out.length ? "Without " + list(out) + (back.length ? " and with " + list(back) : "") : "With " + list(back), up = d > 0 ? game.home : game.away;
    $("says").textContent = !moved ? (gone ? "The game in that link isn't on this page any more, so here's another one. " : "") + "This is the posted forecast. Sit somebody to see what changes."
      : first + ", " + (Math.abs(d) < 0.05 ? "the forecast barely moves." : p === was ? "the margin moves " + round(Math.abs(d), 1) + " points toward the " + team(up) + ", too little to change the percentages." : "the margin moves " + round(Math.abs(d), 1) + " points toward the " + team(up) + ", whose chance goes from " + (d > 0 ? was : 100 - was) + "% to " + (d > 0 ? p : 100 - p) + "%.");
    $("reset").hidden = !moved;
    sides(r);
  }

  function pick(id, keep) {
    game = data.games.filter(function (g) { return String(g.game_id) === String(id); })[0];
    gone = Boolean(id) && !game;
    game = game || data.games[0];
    moves = {};
    if (keep) game.sides.forEach(function (s) { s.players.forEach(function (p) { if (keep[p.id]) moves[p.id] = keep[p.id]; }); });
    $("game").value = game.game_id;
    draw();
  }

  room.addEventListener("click", function (e) {
    var b = e.target.closest("button[data-id]");
    if (!b) return;
    gone = false;
    if (b.dataset.move === "undo") delete moves[b.dataset.id]; else moves[b.dataset.id] = b.dataset.move;
    draw();
    save();
  });
  $("reset").addEventListener("click", function () { moves = {}; gone = false; draw(); save(); $("game").focus(); });
  $("game").addEventListener("input", function () { pick(this.value); save(); });
  window.addEventListener("hashchange", function () { var s = saved(); pick(s.game, s.moves); });

  fetch("data/tonight.json").then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) {
    data = d;
    if (!d.games.length) return;
    d.games.forEach(function (g) { $("game").appendChild(el("option", { value: g.game_id }, team(g.away) + " at " + team(g.home))); });
    var s = saved();
    pick(s.game, s.moves);
    room.hidden = false;
    $("no-games").hidden = true;
  }).catch(function () { $("no-games").textContent = "The game file didn't load. Try the page again in a minute."; });
})();
