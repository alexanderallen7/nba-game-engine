/* Works a game out again when somebody sits or comes back. The arithmetic is the same as minutes.py, v3.py and worth.py in
   src/nbaengine, and a test holds the two together. */
(function (root) {
  "use strict";

  var TEAM_MINUTES = 240, LEAST = 0.5, MOST = 46, BOX = 14, WIDE = 16;
  var USUAL = 0, FAST = 1, LAST = 2, RECENT = 3, PLAYED5 = 4, STARTED = 5, START_RATE = 6, MISSED = 7, SAT_RATE = 8, HURT = 9, DAYS = 10, SEEN = 11, POSITION = 12;

  function sum(v) { return v.reduce(function (a, b) { return a + b; }, 0); }
  function logistic(x) { return 1 / (1 + Math.exp(-x)); }

  /* What the minutes model reads: one row a player. `about` is the team's row: tired, how lopsided, playoffs, home, and its usual
     minutes at guard, forward and center. */
  function inputs(base, about) {
    var total = sum(base.map(function (b) { return b[USUAL]; })), slack = (TEAM_MINUTES - total) / 100, spots = [0, 0, 0];
    base.forEach(function (b) { spots[b[POSITION]] += b[USUAL]; });
    var order = base.map(function (_, i) { return i; }).sort(function (i, j) { return base[j][FAST] - base[i][FAST] || i - j; }), rank = [];
    order.forEach(function (i, k) { rank[i] = k; });
    return base.map(function (b, i) {
      var pos = b[POSITION], here = b[MISSED] === 0 ? 1 : 0, open = (about[4 + pos] - spots[pos]) / 50, c = (b[USUAL] - 20) / 10, r = rank[i];
      return [b[USUAL], b[FAST], b[LAST], b[RECENT], b[PLAYED5], b[STARTED], b[START_RATE], here, Math.log1p(b[MISSED]), b[SAT_RATE], b[HURT], Math.log1p(b[DAYS]), b[SEEN],
        slack, open, slack * c, open * c, slack * b[START_RATE], base.length - 12, Math.min(r, 15), +(r < 5), +(r < 8), +(r < 10),
        about[0], about[0] * c, about[1] * c, about[2], about[2] * c, about[3],
        Math.max(b[USUAL] - 32, 0), Math.max(12 - b[USUAL], 0), +(pos === 0), +(pos === 2), here * b[LAST], Math.min(b[MISSED], 1) * c];
    });
  }

  function score(x, m, part) {
    var y = part.intercept;
    for (var i = 0; i < x.length; i++) y += (x[i] - m.mean[i]) / m.sd[i] * part.coef[i];
    return y;
  }

  /* Each player's chance of getting in and his expected minutes. */
  function expect(fit, x, times, most) {
    var chance = x.map(function (row, i) { return fit.chance ? Math.min(times[i] * logistic(score(row, fit, fit.chance)), most) : 1; });
    var minutes = x.map(function (row, i) { return chance[i] * Math.min(Math.max(score(row, fit, fit.minutes), LEAST), MOST); });
    var scale = TEAM_MINUTES / sum(minutes);
    return { chance: chance, minutes: minutes.map(function (m) { return m * scale; }) };
  }

  /* The value with a given share of the normal curve below it (Wichura's method, the one Python's standard library uses). */
  function ratio(r, top, bottom) {
    var a = 0, b = 0;
    top.forEach(function (c) { a = a * r + c; });
    bottom.forEach(function (c) { b = b * r + c; });
    return a / b;
  }
  function normal(p) {
    var q = p - 0.5;
    if (Math.abs(q) <= 0.425) {
      return q * ratio(0.180625 - q * q,
        [2.5090809287301226727e3, 3.3430575583588128105e4, 6.7265770927008700853e4, 4.5921953931549871457e4, 1.3731693765509461125e4, 1.9715909503065514427e3, 1.3314166789178437745e2, 3.3871328727963666080e0],
        [5.2264952788528545610e3, 2.8729085735721942674e4, 3.9307895800092710610e4, 2.1213794301586595867e4, 5.3941960214247511077e3, 6.8718700749205790830e2, 4.2313330701600911252e1, 1.0]);
    }
    var r = Math.sqrt(-Math.log(q <= 0 ? p : 1 - p));
    var x = r <= 5 ? ratio(r - 1.6,
      [7.74545014278341407640e-4, 2.27238449892691845833e-2, 2.41780725177450611770e-1, 1.27045825245236838258e0, 3.64784832476320460504e0, 5.76949722146069140550e0, 4.63033784615654529590e0, 1.42343711074968357734e0],
      [1.05075007164441684324e-9, 5.47593808499534494600e-4, 1.51986665636164571966e-2, 1.48103976427480074590e-1, 6.89767334985100004550e-1, 1.67638483018380384940e0, 2.05319162663775882187e0, 1.0])
      : ratio(r - 5,
        [2.01033439929228813265e-7, 2.71155556874348757815e-5, 1.24266094738807843860e-3, 2.65321895265761230930e-2, 2.96560571828504891230e-1, 1.78482653991729133580e0, 5.46378491116411436990e0, 6.65790464350110377720e0],
        [2.04426310338993978564e-15, 1.42151175831644588870e-7, 1.84631831751005468180e-5, 7.86869131145613259100e-4, 1.48753612908506148525e-2, 1.36929880922735805310e-1, 5.99832206555887937690e-1, 1.0]);
    return q < 0 ? -x : x;
  }

  /* The simulated win probability between the points of its grid. */
  function lookUp(table, grid, at) {
    var i = [], f = [], out = 0;
    at.forEach(function (v, k) {
      var g = grid[k], j = 0;
      v = Math.min(Math.max(v, g[0]), g[g.length - 1]);
      while (j < g.length - 2 && v >= g[j + 1]) j++;
      i.push(j);
      f.push((v - g[j]) / (g[j + 1] - g[j]));
    });
    for (var n = 0; n < 8; n++) {
      var a = n & 1, b = n >> 1 & 1, c = n >> 2;
      out += (a ? f[0] : 1 - f[0]) * (b ? f[1] : 1 - f[1]) * (c ? f[2] : 1 - f[2]) * table[i[0] + a][i[1] + b][i[2] + c];
    }
    return out;
  }

  /* The margin and win probability for one pair of lineups. `h` and `a` are each side's 16 summed numbers. */
  function means(model, game, h, a) {
    var part = model[game.kind], t = game.team, x = t.slice(), y = [], i;
    for (i = 0; i < WIDE; i++) { x.push(h[i] - a[i]); y.push(h[i] + a[i] - (i < BOX ? game.level[i + 1] : 0)); }
    y.push(t[1] + t[2], t[3] + t[4], game.pace[1], game.pace[2]);
    var p = Math.min(Math.max(logistic(score(x, part.win, part.win)), 1e-6), 1 - 1e-6);
    var margin = (score(x, part.margin, part.margin) + part.sd * normal(p)) / 2 + part.lean;
    var total = game.level[0] + score(y, part.total, part.total), possessions = (game.pace[0] + score(y, part.pace, part.pace)) * part.by_two;
    return { margin: margin, total: total, p: lookUp(part.curve, model.grid, [margin, total, possessions]) };
  }

  /* One side with some players sitting ("out") and some back in ("in"), by id. */
  function side(model, team, moves) {
    var on = [], times = [];
    team.players.forEach(function (p, i) {
      var move = moves[p.id];
      if (move === "in" || (p.in && move !== "out")) { on.push(i); times.push(move === "in" ? 1 : p.times); }
    });
    var told = team.fit === "told", minutes = team.players.map(function () { return 0; }), chance = minutes.slice(), sums = [];
    var got = expect(model.minutes[team.fit], inputs(on.map(function (i) { return team.players[i].base; }), team.about), told ? times : times.map(function () { return 1; }), told ? model.most : 1);
    on.forEach(function (i, k) { minutes[i] = got.minutes[k]; chance[i] = got.chance[k]; });
    for (var j = 0; j < WIDE; j++) sums.push(sum(team.players.map(function (p, i) { return minutes[i] * p.rates[j]; })));
    return { minutes: minutes, chance: chance, sums: sums };
  }

  /* The whole game again. The posted win probability comes from 20,000 simulated games, so the change is added to it. */
  function again(model, game, moves) {
    var before = game.sides.map(function (s) { return side(model, s, {}); }), now = game.sides.map(function (s) { return side(model, s, moves || {}); });
    var a = means(model, game, before[0].sums, before[1].sums), b = means(model, game, now[0].sums, now[1].sums);
    return { margin: game.margin + b.margin - a.margin, p: Math.min(Math.max(game.p_home + b.p - a.p, 0.001), 0.999), before: before, now: now, check: a };
  }

  var api = { again: again, inputs: inputs, normal: normal, side: side };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Worth = api;
})(this);
