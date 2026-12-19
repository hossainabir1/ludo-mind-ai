/* Ludo Mind - game loop for "You vs AI".
 *
 * The browser keeps the game state and sends it to the server with every
 * request; the server rolls, checks and applies moves and runs the AI.
 * API (see API_CONTRACT.md):
 *   GET  /api/config                      -> {agents}
 *   POST /api/new_game {seats}            -> {state}
 *   POST /api/roll     {state}            -> {dice, moves}
 *   POST /api/move     {state, dice, token} -> {state, events}
 *   POST /api/ai_turn  {state, agent}     -> {dice, token, state, events, explanation}
 */
(() => {
  const HUMAN = 0;
  const $ = (id) => document.getElementById(id);
  const svg = $("board");

  const game = {
    state: null,
    agents: {},       // seat -> agent id for AI seats
    labels: {},       // agent id -> label
    speed: 600,
    busy: false,
    dice: null,
    moves: [],
    id: 0,            // increases on every new game, stops old AI loops
  };

  // ---------- helpers ----------
  async function api(path, body) {
    const res = await fetch(path, body === undefined ? {} : {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || `Server error ${res.status}`);
    return data;
  }

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  function toast(msg) {
    const t = $("toast");
    t.textContent = msg;
    t.classList.remove("hidden");
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => t.classList.add("hidden"), 3500);
  }

  function playerName(seat) {
    return seat === HUMAN ? "You" : `${Board.NAMES[seat]} (${game.labels[game.agents[seat]]})`;
  }

  function log(text) {
    const li = document.createElement("li");
    li.textContent = text;
    $("log").prepend(li);
  }

  function describe(seat, dice, token, events) {
    let text = `${playerName(seat)} rolled ${dice}`;
    if (events.forfeit) return `${text}: third six, turn lost`;
    if (token === null) return `${text}: no move`;
    text += ` → token ${token + 1}`;
    if (events.entered) text += " left the yard";
    if (events.captured.length) text += `, captured ${events.captured.map(([s]) => Board.NAMES[s]).join(", ")}`;
    if (events.finished) text += ", reached home";
    if (events.won) text += " — WINS!";
    return text;
  }

  function setDice(value) {
    const d = $("dice");
    d.textContent = value ?? "–";
    d.classList.remove("rolling");
    void d.offsetWidth;            // restart the animation
    if (value) d.classList.add("rolling");
  }

  function draw() {
    const humanTurn = game.state && game.state.current === HUMAN && game.dice !== null;
    Board.render(svg, game.state, {
      movable: humanTurn ? game.moves : [],
      onToken: (seat, token) => humanMove(token),
    });
    if (!game.state) return;
    const seat = game.state.current;
    $("turn-dot").style.background = Board.COLOURS[seat];
    $("turn-text").textContent = seat === HUMAN ? "Your turn" : `${playerName(seat)} is thinking…`;
    $("btn-roll").disabled = !(seat === HUMAN && game.dice === null && !game.busy && game.state.winner === null);
  }

  function showReason(seat, exp) {
    const body = $("reason-table").querySelector("tbody");
    body.innerHTML = "";
    if (!exp) {
      $("reason-head").textContent = `${playerName(seat)} had no move.`;
      $("reason-table").classList.add("hidden");
      $("reason-stats").textContent = "";
      return;
    }
    $("reason-head").textContent = `${playerName(seat)} chose token ${exp.chosen + 1}:`;
    exp.candidates
      .slice()
      .sort((a, b) => b.score - a.score)
      .forEach((c) => {
        const tr = document.createElement("tr");
        if (c.token === exp.chosen) tr.className = "chosen";
        tr.innerHTML = `<td>${c.token + 1}</td><td>${c.score}</td><td></td>`;
        tr.lastChild.textContent = c.reason;
        body.appendChild(tr);
      });
    $("reason-table").classList.remove("hidden");
    const s = exp.stats || {};
    $("reason-stats").textContent = s.nodes
      ? `Search depth ${s.depth} · ${s.nodes} nodes · ${s.time_ms} ms`
      : "";
  }

  function finish() {
    const w = game.state.winner;
    const box = $("winner");
    box.textContent = w === HUMAN ? "🎉 You win!" : `${Board.NAMES[w]} wins`;
    box.classList.remove("hidden");
    $("turn-text").textContent = "Game over";
    $("hint").textContent = "Press New game to play again.";
    $("btn-roll").disabled = true;
  }

  // ---------- game flow ----------
  async function loop() {
    const myId = game.id;
    while (game.state && game.state.winner === null && game.state.current !== HUMAN) {
      game.busy = true;
      draw();
      await sleep(game.speed);
      if (myId !== game.id) return;        // a new game started meanwhile
      const seat = game.state.current;
      try {
        const r = await api("/api/ai_turn", { state: game.state, agent: game.agents[seat] });
        if (myId !== game.id) return;
        game.state = r.state;
        setDice(r.dice);
        log(describe(seat, r.dice, r.token, r.events));
        showReason(seat, r.explanation);
      } catch (e) {
        toast(e.message);
        game.busy = false;
        draw();
        return;
      }
    }
    game.busy = false;
    if (myId !== game.id) return;
    if (game.state.winner !== null) { draw(); finish(); return; }
    $("hint").textContent = "Roll the dice.";
    draw();
  }

  async function roll() {
    if (game.busy || game.dice !== null) return;
    game.busy = true;
    try {
      const r = await api("/api/roll", { state: game.state });
      game.dice = r.dice;
      game.moves = r.moves;
      setDice(r.dice);
      if (r.moves.length === 0) {
        $("hint").textContent = r.forfeit ? "Third six in a row — turn lost." : "No move possible.";
        draw();
        await sleep(Math.max(game.speed, 500));
        game.busy = false;
        await applyMove(null);
        return;
      }
      $("hint").textContent = "Click a glowing token to move it.";
    } catch (e) {
      toast(e.message);
    }
    game.busy = false;
    draw();
  }

  async function humanMove(token) {
    if (game.busy || game.dice === null || !game.moves.includes(token)) return;
    await applyMove(token);
  }

  async function applyMove(token) {
    game.busy = true;
    try {
      const dice = game.dice;
      const r = await api("/api/move", { state: game.state, dice, token });
      game.state = r.state;
      log(describe(HUMAN, dice, token, r.events));
      game.dice = null;
      game.moves = [];
      $("hint").textContent = r.events.extra_turn && !r.events.won ? "Extra turn! Roll again." : "";
    } catch (e) {
      toast(e.message);
    }
    game.busy = false;
    loop();
  }

  async function startGame(form) {
    game.id += 1;
    game.agents = { 1: form.seat1.value, 2: form.seat2.value, 3: form.seat3.value };
    game.speed = Number(form.speed.value);
    game.dice = null;
    game.moves = [];
    game.busy = false;
    $("log").innerHTML = "";
    $("winner").classList.add("hidden");
    setDice(null);
    showReason(0, null);
    $("reason-head").textContent = "The last AI move will be explained here.";
    try {
      const r = await api("/api/new_game", { seats: [0, 1, 2, 3] });
      game.state = r.state;
      log("New game started. You are Red.");
      $("hint").textContent = "Roll the dice. You need a 6 to leave the yard.";
      draw();
      loop();
    } catch (e) {
      toast(e.message);
    }
  }

  // ---------- setup ----------
  async function init() {
    Board.render(svg, null);
    try {
      const cfg = await api("/api/config");
      const form = $("setup").querySelector("form");
      ["seat1", "seat2", "seat3"].forEach((name) => {
        const sel = form[name];
        cfg.agents.forEach((a) => {
          game.labels[a.id] = a.label;
          sel.add(new Option(a.label, a.id, a.id === "rulebased", a.id === "rulebased"));
        });
      });
    } catch (e) {
      toast("Cannot reach the server: " + e.message);
    }
    $("btn-new").addEventListener("click", () => $("setup").showModal());
    $("btn-roll").addEventListener("click", roll);
    $("setup").addEventListener("close", () => {
      if ($("setup").returnValue === "start") startGame($("setup").querySelector("form"));
    });
    $("setup").showModal();
  }

  init();
})();
