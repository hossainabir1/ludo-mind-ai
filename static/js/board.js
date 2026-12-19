/* Ludo Mind - board drawing.
 *
 * The board is a 15 x 15 grid drawn as SVG. A token's position comes from the
 * engine as "progress" (-1 yard, 0-50 main track, 51-55 home column, 56 home),
 * and this file turns it into a grid cell.
 *
 * Seats: 0 red (top-left), 1 green (top-right), 2 yellow (bottom-right),
 * 3 blue (bottom-left). Play goes clockwise.
 */
const Board = (() => {
  const CELL = 40;
  const SIZE = 15 * CELL;
  const COLOURS = ["#D62828", "#2A9D4B", "#E9B308", "#1F5FAD"];
  const LIGHT = ["#F8D7D7", "#D5EFDD", "#FBF0C4", "#D6E3F5"];
  const NAMES = ["Red", "Green", "Yellow", "Blue"];
  const START = [0, 13, 26, 39];
  const STARS = [8, 21, 34, 47];

  // The 52 main-track squares as [row, col], clockwise from red's start square.
  const PATH = [
    [6, 1], [6, 2], [6, 3], [6, 4], [6, 5],
    [5, 6], [4, 6], [3, 6], [2, 6], [1, 6], [0, 6],
    [0, 7],
    [0, 8], [1, 8], [2, 8], [3, 8], [4, 8], [5, 8],
    [6, 9], [6, 10], [6, 11], [6, 12], [6, 13], [6, 14],
    [7, 14],
    [8, 14], [8, 13], [8, 12], [8, 11], [8, 10], [8, 9],
    [9, 8], [10, 8], [11, 8], [12, 8], [13, 8], [14, 8],
    [14, 7],
    [14, 6], [13, 6], [12, 6], [11, 6], [10, 6], [9, 6],
    [8, 5], [8, 4], [8, 3], [8, 2], [8, 1], [8, 0],
    [7, 0],
    [6, 0],
  ];

  // Home column cells for progress 51-55, per seat.
  const HOME_COL = [
    [[7, 1], [7, 2], [7, 3], [7, 4], [7, 5]],
    [[1, 7], [2, 7], [3, 7], [4, 7], [5, 7]],
    [[7, 13], [7, 12], [7, 11], [7, 10], [7, 9]],
    [[13, 7], [12, 7], [11, 7], [10, 7], [9, 7]],
  ];

  // Where finished tokens sit in the centre (fractional cells).
  const HOME_SPOT = [[7, 6.25], [6.25, 7], [7, 7.75], [7.75, 7]];

  // Top-left corner of each yard.
  const YARD_ORIGIN = [[0, 0], [0, 9], [9, 9], [9, 0]];

  function yardSlot(seat, i) {
    const [r0, c0] = YARD_ORIGIN[seat];
    return [r0 + 1.5 + 2 * Math.floor(i / 2), c0 + 1.5 + 2 * (i % 2)];
  }

  /** Grid cell [row, col] of a token. */
  function cellFor(seat, progress, i) {
    if (progress === -1) return yardSlot(seat, i);
    if (progress <= 50) return PATH[(START[seat] + progress) % 52];
    if (progress <= 55) return HOME_COL[seat][progress - 51];
    return HOME_SPOT[seat];
  }

  const NS = "http://www.w3.org/2000/svg";
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  function drawStatic(svg) {
    el("rect", { x: 0, y: 0, width: SIZE, height: SIZE, rx: 14, class: "board-bg" }, svg);

    // yards
    YARD_ORIGIN.forEach(([r, c], seat) => {
      el("rect", { x: c * CELL, y: r * CELL, width: 6 * CELL, height: 6 * CELL,
                   fill: COLOURS[seat] }, svg);
      el("rect", { x: (c + 1) * CELL, y: (r + 1) * CELL, width: 4 * CELL, height: 4 * CELL,
                   rx: 10, fill: "#fff" }, svg);
      for (let i = 0; i < 4; i++) {
        const [yr, yc] = yardSlot(seat, i);
        el("circle", { cx: (yc + 0.5) * CELL, cy: (yr + 0.5) * CELL, r: CELL * 0.42,
                       fill: LIGHT[seat], stroke: COLOURS[seat], "stroke-width": 2 }, svg);
      }
    });

    // main track
    PATH.forEach(([r, c], sq) => {
      const startSeat = START.indexOf(sq);
      const fill = startSeat >= 0 ? COLOURS[startSeat] : "#fff";
      el("rect", { x: c * CELL, y: r * CELL, width: CELL, height: CELL,
                   fill, class: "cell" }, svg);
      if (STARS.includes(sq)) {
        const t = el("text", { x: (c + 0.5) * CELL, y: (r + 0.5) * CELL, class: "star" }, svg);
        t.textContent = "★";
      }
    });

    // home columns
    HOME_COL.forEach((cells, seat) => cells.forEach(([r, c]) =>
      el("rect", { x: c * CELL, y: r * CELL, width: CELL, height: CELL,
                   fill: COLOURS[seat], class: "cell" }, svg)));

    // centre triangles
    const a = 6 * CELL, b = 9 * CELL, m = 7.5 * CELL;
    const tri = [
      `${a},${a} ${a},${b} ${m},${m}`,   // red, left
      `${a},${a} ${b},${a} ${m},${m}`,   // green, top
      `${b},${a} ${b},${b} ${m},${m}`,   // yellow, right
      `${a},${b} ${b},${b} ${m},${m}`,   // blue, bottom
    ];
    tri.forEach((pts, seat) => el("polygon", { points: pts, fill: COLOURS[seat] }, svg));
    el("rect", { x: 0, y: 0, width: SIZE, height: SIZE, rx: 14, class: "board-frame" }, svg);
  }

  /**
   * Draw the board and tokens.
   * opts.movable: token indices of the current seat that may be clicked.
   * opts.onToken(seat, index): click handler for movable tokens.
   */
  function render(svg, state, opts = {}) {
    svg.innerHTML = "";
    svg.setAttribute("viewBox", `0 0 ${SIZE} ${SIZE}`);
    drawStatic(svg);
    if (!state) return;

    // group tokens by cell so stacked tokens can be offset
    const groups = {};
    state.seats.forEach((seat) => state.tokens[seat].forEach((p, i) => {
      const [r, c] = cellFor(seat, p, i);
      const key = `${r},${c}`;
      (groups[key] = groups[key] || []).push({ seat, i, r, c });
    }));

    const movable = opts.movable || [];
    const drawn = [];
    Object.values(groups).forEach((list) => {
      list.forEach((t, k) => {
        const shift = list.length > 1 ? (k - (list.length - 1) / 2) * 10 : 0;
        const canMove = t.seat === state.current && movable.includes(t.i);
        drawn.push({ ...t, canMove,
                     cx: (t.c + 0.5) * CELL + shift,
                     cy: (t.r + 0.5) * CELL + shift * 0.4 });
      });
    });
    // movable tokens are drawn last so no other token covers them
    drawn.sort((a, b) => a.canMove - b.canMove);
    drawn.forEach((t) => {
      const g = el("g", { class: "token" + (t.canMove ? " movable" : ""),
                          "data-seat": t.seat, "data-token": t.i }, svg);
      el("circle", { cx: t.cx, cy: t.cy, r: CELL * 0.34, fill: COLOURS[t.seat],
                     class: "token-body" }, g);
      const label = el("text", { x: t.cx, y: t.cy, class: "token-label" }, g);
      label.textContent = t.i + 1;
      if (t.canMove && opts.onToken) g.addEventListener("click", () => opts.onToken(t.seat, t.i));
    });
  }

  return { render, cellFor, COLOURS, NAMES, PATH, HOME_COL };
})();
