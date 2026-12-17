// Плеєр (State + Observer): Idle / Loading / Paused / Playing. Режим: frame (кадри лекції) або detail.
const STATES = {
  Idle:    {name: "Idle", nav: false},
  Loading: {name: "Loading", nav: false},
  Paused:  {name: "Paused", nav: true},
  Playing: {name: "Playing", nav: true},
};

export class Player {
  constructor(store) {
    this.store = store; this.timer = null;
    store.set({playerState: "Idle", stepIndex: 0, mode: "frame"});
  }
  get state() { return STATES[this.store.get("playerState")]; }
  // індекси кроків, видимі в поточному режимі
  visible() {
    const t = this.store.get("trace"); if (!t) return [];
    return this.store.get("mode") === "frame" ? t.steps.filter(s => s.level === "frame").map(s => s.i) : t.steps.map(s => s.i);
  }
  loading() { this.stop(); this.store.set({playerState: "Loading"}); }
  failed() { this.stop(); this.store.set({playerState: this.store.get("trace") ? "Paused" : "Idle"}); }
  load(trace) { this.stop(); this.store.set({trace, stepIndex: 0, playerState: "Paused"}); }
  setMode(mode) {
    this.store.set({mode});
    const vis = this.visible(), i = this.store.get("stepIndex");
    if (vis.length && !vis.includes(i)) this.goto(vis.find(x => x >= i) ?? vis[vis.length - 1]);
  }
  pos() { const v = this.visible(), i = this.store.get("stepIndex"); let k = v.indexOf(i); if (k < 0) k = v.filter(x => x < i).length - 1; return {v, k}; }
  goto(i) { if (this.state.nav) this.store.set({stepIndex: i}); }
  next() { const {v, k} = this.pos(); if (k < v.length - 1) { this.goto(v[k + 1]); return true; } this.pause(); return false; }
  prev() { const {v, k} = this.pos(); if (k > 0) this.goto(v[k - 1]); }
  first() { const v = this.visible(); if (v.length) this.goto(v[0]); }
  last() { const v = this.visible(); if (v.length) this.goto(v[v.length - 1]); }
  toggle() { this.state.name === "Playing" ? this.pause() : this.play(); }
  play() {
    if (!this.state.nav) return;
    const {v, k} = this.pos(); if (k >= v.length - 1) this.first();
    this.store.set({playerState: "Playing"});
    this.timer = setInterval(() => this.next(), this.store.get("mode") === "frame" ? 1400 : 800);
  }
  pause() { this.stop(); if (this.state.name === "Playing") this.store.set({playerState: "Paused"}); }
  stop() { if (this.timer) { clearInterval(this.timer); this.timer = null; } }
}
