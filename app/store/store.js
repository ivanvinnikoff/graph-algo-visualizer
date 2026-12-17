// Спостережуваний стан застосунку (Observer). Підписка на конкретні ключі.
export class Store {
  constructor(init) { this.s = {...init}; this.subs = []; }
  get(k) { return this.s[k]; }
  set(patch) {
    const changed = Object.keys(patch).filter(k => this.s[k] !== patch[k]);
    if (!changed.length) return;
    Object.assign(this.s, patch);
    for (const {keys, fn} of this.subs)
      if (!keys || keys.some(k => changed.includes(k))) fn(this.s, changed);
  }
  on(keys, fn) { const sub = {keys, fn}; this.subs.push(sub); return () => { this.subs = this.subs.filter(x => x !== sub); }; }
}
