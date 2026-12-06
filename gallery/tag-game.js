// Forge gallery: the game of tag itself, apart from how it is drawn (tag.js draws it). Plain numbers and no
// three.js, so node can play it too: scripts/tag/measure_game.mjs counts tags, chases and time spent on the edges.
//
// Everything is worked out from a seed in fixed steps, so every way of drawing sees exactly the same field.
// A runner is a place, a heading, a state (which move he is in) and how far through that move he is.
//
// How they play:
//   "it"      counts, then picks someone he can get to: near, winded, short of room, or slower than he is; he
//             sticks with his choice for a while, aims at where the runner will be, and gives a chase up when it
//             is going nowhere. Flat out he tires and has to jog until his breath is back.
//   runners   stroll about the whole field. When "it" comes near (each has his own idea of near, and one being
//             chased knows it) they run to wherever leaves them furthest from him with room still to run: along a
//             wall, out of a corner, not into it. With him on their heels they cut to the side that has more
//             room, and a fast "it" may run straight on past. They tire, stop for breath when it is safe to, and
//             are stuck where they stand when it isn't.
//   speeds    each character keeps his own (the field can be several characters): a slow one starts sooner,
//             turns tighter, fools a fast "it" more often and tires more slowly; a fast one is harder to catch in
//             the open and spent sooner.
export const RUN = 0, WANDER = 1, DODGE = 2, BREATH = 3, TAGGING = 4, TAGGED = 5, LAUGH = 6;
export const MOVE_OF = ["run", "walk", "dodge", "breath", "tag", "tagged", "laugh"];
export const STEP = 1 / 60; // the game's own clock

const REACH = 0.95;       // "it" tags whoever he gets this near
const COUNT = 1.2;        // seconds the new "it" counts before he comes after anyone
const COMMIT = 1.6;       // "it" stays with a new choice at least this long
const KEEP = 0.5;         // ... and after that another must look this much quicker to catch before he changes
const WEIGH = 0.25;       // how often he weighs his choice up
const WAYS_OUT = [0, 0.5, -0.5, 1.0, -1.0, 1.6, -1.6, 2.3, -2.3]; // the headings a runner weighs, off straight away from "it"

export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// What the game needs to know of one character: how fast each of his moves goes and how long it lasts.
function kindOf(speeds, lengths) {
  const run = speeds.run || speeds.plain_run || 3, walk = speeds.walk || run * 0.4;
  return {
    speeds, lengths, walk, run,
    jog: run * 0.85,                                         // "it", out of breath
    flat: run * 1.12,                                        // a runner flat out
    top: Math.max(speeds.sprint || 0, run * 1.12) * 1.08,    // "it" flat out: a little faster than his own kind
    tire: Math.max(0.5, Math.min(1.6, (run / 3.4) ** 1.5)),  // the fast are spent sooner
    // a move with no clip of its own is one held pose: held long enough to be seen
    tag: Math.max(lengths.tag || 0, 0.5), tagged: Math.max(lengths.tagged || 0, 0.9), laugh: Math.max(lengths.laugh || 0, 0.6),
    dodge: Math.min(0.6, Math.max(lengths.dodge || 0, 0.4)), breath: lengths.breath || 0,
  };
}

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

export class Game {
  // speeds, lengths: one character's (every move's metres a second, and seconds), or a list of them with `who`
  // saying which of the list each runner is.
  constructor(count, seed, speeds, lengths, who = null) {
    const several = Array.isArray(speeds);
    this.kinds = (several ? speeds : [speeds]).map((s, k) => kindOf(s, several ? lengths[k] : lengths));
    this.who = who || new Uint8Array(count);
    this.count = count;
    this.half = Math.min(30, Math.max(8, 3 + 0.9 * Math.sqrt(count))); // the field: a square this far each way
    this.rand = rng(seed);
    const n = count, half = this.half;
    this.x = new Float32Array(n); this.z = new Float32Array(n); this.heading = new Float32Array(n);
    this.vx = new Float32Array(n); this.vz = new Float32Array(n); // how he really moved last step, for "it" to aim ahead of
    this.state = new Uint8Array(n); this.left = new Float32Array(n); this.breath = new Float32Array(n).fill(1);
    this.safe = new Float32Array(n); this.clock = new Float32Array(n); this.sprinting = new Uint8Array(n);
    this.side = new Int8Array(n); this.lean = new Float32Array(n); this.bold = new Float32Array(n);
    this.aim = new Float32Array(n);    // where a runner in flight last decided to head
    this.hold = new Float32Array(n);   // a runner who has bolted keeps running at least this long
    this.cool = new Float32Array(n);   // no second dodge until this runs out
    this.react = new Float32Array(n);  // he has seen "it" coming and is this long from doing anything about it
    this.rest = new Uint8Array(n);     // stopped for breath by choice (so he can break off), not because he was spent
    this.tired = new Uint8Array(n);    // "it" out of breath: jogging until it is back
    this.shun = new Float32Array(n);   // "it" gave this one up: not chosen again before this time
    this.goalX = new Float32Array(n); this.goalZ = new Float32Array(n); this.stroll = new Float32Array(n);
    // how near "it" may come before a runner bolts: about two seconds of his sprint, more for one slower than
    // he is (and no more than the field has room for), much less for one who can outrun him and knows it.
    // [it's kind][the runner's kind]
    const most = Math.min(10, half * 0.55);
    this.fear = this.kinds.map((it) => this.kinds.map((k) => Math.max(1.8, Math.min(most * Math.max(1, Math.min(1.5, it.top / k.flat / 1.1)), 1.9 * it.top * (it.top / k.flat) ** 1.2))));
    for (let i = 0; i < n; i++) {
      this.x[i] = (this.rand() * 2 - 1) * half * 0.9;
      this.z[i] = (this.rand() * 2 - 1) * half * 0.9;
      this.heading[i] = this.rand() * Math.PI * 2;
      this.state[i] = WANDER;
      this.clock[i] = this.rand() * 2;
      this.breath[i] = 0.4 + this.rand() * 0.6;
      this.lean[i] = (this.rand() * 2 - 1) * 0.7; // the side he likes to break to
      this.bold[i] = this.rand();                  // 0: off at the first sign of "it";  1: lets him come close, and strolls nearer him
      this.goalX[i] = (this.rand() * 2 - 1) * (half - 2);
      this.goalZ[i] = (this.rand() * 2 - 1) * (half - 2);
      this.stroll[i] = 2 + this.rand() * 6;
    }
    this.it = 0;
    this.prey = -1;      // who "it" is after
    this.chased = 0;     // ... and for how long
    this.hunted = 0;     // how long he has been "it" and at large
    this.weigh = 0;      // until he weighs his choice up again
    this.fooled = 0;     // a dodge has wrong-footed him: he runs straight on this long
    this.tags = 0;
    this.switches = 0;   // times "it" left one runner for another
    this.time = 0;
    this.frame = 0;
    // who is near whom: a grid of 2 m squares, each a chain of runners
    this.cols = Math.ceil(half) + 3;
    this.head = new Int32Array(this.cols * this.cols);
    this.next = new Int32Array(n);
  }

  move(i) { return this.state[i] === RUN && this.sprinting[i] ? "sprint" : MOVE_OF[this.state[i]]; }

  // May "it" go for this one?
  fair(j) { return j !== this.it && this.safe[j] <= 0 && this.state[j] !== TAGGED && this.shun[j] <= this.time; }

  // "it" chooses: whoever he would reach soonest, as far as he can tell.
  pick() {
    const { x, z, state, breath, half, kinds, who, it } = this;
    const was = this.prey, held = was >= 0 && this.fair(was);
    if (held && this.chased < COMMIT) return;
    const mine = kinds[who[it]], pace = this.tired[it] ? mine.jog : mine.top;
    if (held) {
      // a chase that is going nowhere is given up, and that runner left alone for a bit
      const d = Math.hypot(x[was] - x[it], z[was] - z[it]);
      if (this.chased > 6 + 5 * this.bold[it] && d > 3) { this.shun[was] = this.time + 6; }
    }
    let best = -1, least = 1e9;
    for (let j = 0; j < this.count; j++) {
      if (!this.fair(j)) continue;
      const d = Math.hypot(x[j] - x[it], z[j] - z[it]);
      const his = kinds[who[j]];
      // how fast he is getting away: not at all while he has no breath, hardly while he strolls and has not seen
      // him, less with a wall or a corner at his back
      const ax = Math.abs(x[j]), az = Math.abs(z[j]);
      const room = Math.min(1, (half - Math.max(ax, az)) / 6) * 0.6 + Math.min(1, (half - Math.min(ax, az)) / 6) * 0.4;
      const away = state[j] === BREATH ? 0 : state[j] === WANDER ? his.walk * 0.5 : (breath[j] < 0.15 ? his.run * 0.5 : his.flat) * (0.4 + 0.4 * room);
      let t = Math.min(d / Math.max(0.5, pace - away), 12 + d) + (d / pace) * 0.5;
      if (j === was) t *= KEEP;
      if (t < least) { least = t; best = j; }
    }
    if (best !== was) {
      if (held && best >= 0) this.switches += 1;
      this.prey = best;
      this.chased = 0;
    }
  }

  // Where a runner in flight heads: of a few ways out, the one that leaves him furthest from "it" a second from
  // now with room still to run (not out of the field, not along into a corner), without throwing his run away.
  escape(i, it, pace) {
    const { x, z, half } = this;
    const reach = pace * 0.9;
    const ix = x[it] + this.vx[it] * 0.35, iz = z[it] + this.vz[it] * 0.35; // where "it" is about to be
    const base = Math.atan2(x[i] - x[it], z[i] - z[it]);
    const edge = half - 0.5, margin = Math.min(3, half * 0.3);
    let best = base, top = -1e9;
    for (let k = 0; k < WAYS_OUT.length; k++) {
      const a = base + WAYS_OUT[k];
      let px = x[i] + Math.sin(a) * reach, pz = z[i] + Math.cos(a) * reach;
      const over = Math.max(0, Math.abs(px) - edge) + Math.max(0, Math.abs(pz) - edge);
      px = Math.max(-edge, Math.min(edge, px));
      pz = Math.max(-edge, Math.min(edge, pz));
      // (half way there counts too: a way out that brushes past him is no way out)
      const far = Math.min(Math.hypot(px - ix, pz - iz), 1.4 * Math.hypot((x[i] + px) / 2 - ix, (z[i] + pz) / 2 - iz));
      const ax = Math.abs(px), az = Math.abs(pz);
      const wall = Math.max(0, margin - (half - Math.max(ax, az))) / margin;
      const corner = wall * Math.max(0, margin - (half - Math.min(ax, az))) / margin;
      const score = far - 3 * over - 0.5 * wall - 3 * corner - 0.35 * Math.abs(wrap(a - this.heading[i])) - 0.3 * Math.abs(WAYS_OUT[k] - this.lean[i]);
      if (score > top) { top = score; best = a; }
    }
    return best;
  }

  // Has a strolling runner seen "it" coming, and got round to running? He sees him later with his back turned,
  // sooner when it is him "it" is after; and the bolder he is the longer he leaves it.
  sees(i, it, dx, dz, d, scare, dt) {
    const behind = Math.sin(this.heading[i]) * dx + Math.cos(this.heading[i]) * dz > 0.3 * d; // walking away from him
    const near = behind ? scare * 0.6 : this.prey === i ? scare * 1.6 : scare;
    if (d >= near) { if (d > near * 1.3) this.react[i] = 0; return false; }
    if (this.react[i] === 0) this.react[i] = 0.1 + 0.35 * this.bold[i] * this.rand();
    this.react[i] -= dt;
    if (this.react[i] > 0) return false;
    this.react[i] = 0;
    return true;
  }

  // Somewhere new to stroll to: anywhere on the field that is not under the nose of "it" (the bold mind less).
  wanderTo(i, it, scare) {
    const { rand, half } = this;
    const clear = scare * (1.2 + 1.2 * (1 - this.bold[i]));
    let most = -1e9;
    for (let tries = 0; tries < 4; tries++) {
      const gx = (rand() * 2 - 1) * (half - 0.8), gz = (rand() * 2 - 1) * (half - 0.8);
      const d = i === it ? clear : Math.hypot(gx - this.x[it], gz - this.z[it]);
      // ... and of those, the one with the fewest people standing about: they spread over the whole field
      let crowd = 0;
      for (let j = this.head[(Math.floor((gx + half) / 2) + 1) * this.cols + Math.floor((gz + half) / 2) + 1]; j >= 0; j = this.next[j]) crowd += 1;
      const good = Math.min(d, clear) - crowd * 1.5 + 2 * Math.max(Math.abs(gx), Math.abs(gz)) / half; // (and the edges are part of the field)
      if (good > most) { most = good; this.goalX[i] = gx; this.goalZ[i] = gz; }
    }
    this.stroll[i] = 20 + rand() * 20;
  }

  step(dt) {
    const { x, z, heading, state, left, breath, safe, clock, count, half, who, kinds, rand, head, next, cols } = this;
    this.time += dt;
    this.frame += 1;
    head.fill(-1);
    for (let i = 0; i < count; i++) {
      const cell = (Math.floor((x[i] + half) / 2) + 1) * cols + Math.floor((z[i] + half) / 2) + 1;
      next[i] = head[cell];
      head[cell] = i;
    }
    const it = this.it, itKind = kinds[who[it]];
    const hunting = state[it] === RUN || state[it] === WANDER;
    if (hunting) {
      this.chased += dt;
      this.hunted += dt;
      this.weigh -= dt;
      if (this.prey < 0 || !this.fair(this.prey) || this.weigh <= 0) { this.pick(); this.weigh = WEIGH; }
    } else this.prey = -1;
    const prey = this.prey;
    const fear = this.fear[who[it]];
    const cheek = Math.max(0.5, Math.min(1, 1 - (this.hunted - 10) / 30)); // the longer he goes without a tag, the nearer they let him come
    for (let i = 0; i < count; i++) {
      const kind = kinds[who[i]];
      if (safe[i] > 0) safe[i] -= dt;
      if (this.cool[i] > 0) this.cool[i] -= dt;
      let want = heading[i], speed = 0, turn = 6;
      this.sprinting[i] = 0;
      const s = state[i];
      if (s === BREATH || s === TAGGING || s === TAGGED || s === LAUGH) {
        left[i] -= dt;
        if (s === BREATH) {
          breath[i] = Math.min(1, breath[i] + dt * 0.3);
          // one who stopped by choice is off again when "it" comes his way
          if (this.rest[i] && i !== it && breath[i] > 0.25 && Math.hypot(x[i] - x[it], z[i] - z[it]) < fear[who[i]] * 0.9) left[i] = 0;
        }
        if (left[i] <= 0) {
          if (s === TAGGING) { state[i] = LAUGH; left[i] = kind.laugh; } // the tagger has his laugh, then is off
          else if (s === TAGGED && i === this.it) { state[i] = BREATH; left[i] = COUNT; this.rest[i] = 0; } // the new "it" counts
          else state[i] = i === this.it ? RUN : WANDER;
          clock[i] = 0;
        }
      } else if (i === it) {
        if (prey < 0) {
          // nobody to chase: he strolls
          if (s !== WANDER) { state[i] = WANDER; clock[i] = 0; }
          this.stroll[i] -= dt;
          if (this.stroll[i] <= 0 || Math.hypot(this.goalX[i] - x[i], this.goalZ[i] - z[i]) < 1) this.wanderTo(i, it, 0);
          want = Math.atan2(this.goalX[i] - x[i], this.goalZ[i] - z[i]);
          speed = kind.walk;
          turn = 3.5;
        } else {
          const dx = x[prey] - x[i], dz = z[prey] - z[i], d = Math.hypot(dx, dz);
          if (s !== RUN) { state[i] = RUN; clock[i] = 0; }
          if (d < REACH) { // tag!
            const his = kinds[who[prey]];
            state[i] = TAGGING; left[i] = kind.tag; clock[i] = 0;
            state[prey] = TAGGED; left[prey] = his.tagged; clock[prey] = 0;
            heading[prey] = Math.atan2(-dx, -dz);
            safe[i] = 5; // no tagging straight back
            this.it = prey;
            this.prey = -1;
            this.chased = 0;
            this.hunted = 0;
            this.fooled = 0;
            this.tired[prey] = 0;
            breath[prey] = Math.max(breath[prey], 0.7); // he has his count to get it back
            this.shun.fill(0);
            this.tags += 1;
          } else {
            // flat out while his breath lasts, then a jog until half of it is back
            if (this.tired[i]) { breath[i] += dt * 0.12; if (breath[i] >= 0.5) this.tired[i] = 0; }
            else { breath[i] -= dt * 0.1 * kind.tire; if (breath[i] <= 0) this.tired[i] = 1; }
            speed = this.tired[i] ? kind.jog : kind.top;
            if (d < 1.9) speed = Math.max(speed, kind.top) * 1.2; // the last stride is a lunge
            this.sprinting[i] = this.tired[i] ? 0 : 1;
            turn = Math.max(3, Math.min(9, 13 / speed)); // the faster he goes the wider he turns
            if (this.fooled > 0) this.fooled -= dt; // wrong-footed: straight on
            else if (d < 1.6) want = Math.atan2(dx, dz);
            else {
              // at where the runner will be when he gets there
              const ahead = Math.min(1.2, d / speed);
              const ax = Math.max(-half, Math.min(half, x[prey] + this.vx[prey] * ahead)), az = Math.max(-half, Math.min(half, z[prey] + this.vz[prey] * ahead));
              want = Math.atan2(ax - x[i], az - z[i]);
            }
          }
        }
      } else {
        const dx = x[i] - x[it], dz = z[i] - z[it], d = Math.hypot(dx, dz);
        const scare = fear[who[i]] * (1.15 - 0.45 * this.bold[i]) * cheek;
        if (s === DODGE) {
          left[i] -= dt;
          want = Math.atan2(dx, dz) + this.side[i] * 1.45;
          speed = kind.flat * 1.03;
          turn = 14;
          if (left[i] <= 0) { state[i] = RUN; clock[i] = 0; this.hold[i] = 0.5; this.aim[i] = want; }
        } else if (s === RUN ? d < scare * 1.3 || this.hold[i] > 0 : this.sees(i, it, dx, dz, d, scare, dt)) {
          // in flight (and once off, he keeps going until "it" is well away)
          const fresh = s !== RUN;
          if (fresh) { state[i] = RUN; clock[i] = 0; this.hold[i] = 0.8; }
          this.hold[i] -= dt;
          const hard = prey === i || d < scare * 0.5; // flat out when it is him "it" wants, or "it" is close
          speed = hard ? kind.flat : kind.run * 0.95;
          breath[i] -= dt * (hard ? 0.15 : 0.07) * kind.tire;
          if (fresh || ((this.frame + i) & 3) === 0) this.aim[i] = this.escape(i, it, speed);
          want = this.aim[i];
          turn = Math.max(3, Math.min(9, 15 / speed));
          // "it" on his heels and coming straight for him: a cut to the side with more room
          if (hunting && this.cool[i] <= 0 && d < (1.2 + 0.3 * itKind.top) * (1.15 - 0.3 * this.bold[i])
            && Math.sin(heading[it]) * dx + Math.cos(heading[it]) * dz > 0.75 * d && rand() < dt * 8) {
            const away = Math.atan2(dx, dz);
            const roomAt = (a) => half - Math.max(Math.abs(x[i] + Math.sin(a) * 2.5), Math.abs(z[i] + Math.cos(a) * 2.5));
            const more = roomAt(away + 1.45) - roomAt(away - 1.45);
            this.side[i] = Math.abs(more) > 0.5 ? Math.sign(more) : this.lean[i] > 0 ? 1 : -1;
            state[i] = DODGE; left[i] = kind.dodge; clock[i] = 0;
            this.cool[i] = (1.2 + rand() * 1.2) * Math.max(0.45, Math.min(1, kind.flat / itKind.top)); // one much slower than "it" has to keep at it
            breath[i] -= 0.05;
            // a fast "it" after a slow runner is carried past more often than not
            if (prey === i && rand() < Math.max(0.15, Math.min(0.85, 0.25 + 0.5 * (itKind.top / kind.flat - 0.8)))) {
              this.fooled = 0.4;
              if (rand() < 0.5) { this.shun[i] = this.time + 3; this.chased = COMMIT; } // and as often as not that is enough of him
            }
          }
          if (breath[i] <= 0) { state[i] = BREATH; left[i] = Math.max(2.5 + rand() * 2, kind.breath); this.rest[i] = 0; clock[i] = 0; speed = 0; } // spent
        } else {
          if (s !== WANDER) { state[i] = WANDER; clock[i] = 0; }
          breath[i] = Math.min(1, breath[i] + dt * 0.08);
          if (breath[i] < 0.4 && d > scare * 1.6 && rand() < dt * 0.6) {
            // short of breath and "it" far off: a good moment to get it back
            state[i] = BREATH; left[i] = 2 + rand() * 1.5; this.rest[i] = 1; clock[i] = 0;
          } else {
            this.stroll[i] -= dt;
            const gx = this.goalX[i], gz = this.goalZ[i];
            const there = Math.hypot(gx - x[i], gz - z[i]) < 1;
            if (there || this.stroll[i] <= 0 || Math.hypot(gx - x[it], gz - z[it]) < scare) this.wanderTo(i, it, scare);
            if (there && rand() < 0.4) { state[i] = BREATH; left[i] = 1 + rand() * 2; this.rest[i] = 1; clock[i] = 0; } // he stands about a moment where he was going
            want = Math.atan2(this.goalX[i] - x[i], this.goalZ[i] - z[i]);
            speed = kind.walk;
            turn = 3.5;
          }
        }
      }
      let went = 0;
      if (speed > 0) {
        // stay on the field, and keep an arm's length from the others
        let px = Math.sin(want), pz = Math.cos(want);
        const edge = half - 1.0;
        if (Math.abs(x[i]) > edge) px -= Math.sign(x[i]) * (Math.abs(x[i]) - edge) * 1.5;
        if (Math.abs(z[i]) > edge) pz -= Math.sign(z[i]) * (Math.abs(z[i]) - edge) * 1.5;
        const cx = Math.floor((x[i] + half) / 2) + 1, cz = Math.floor((z[i] + half) / 2) + 1;
        for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) {
          for (let j = head[(cx + a) * cols + cz + b]; j >= 0; j = next[j]) {
            if (j === i || (i === it && j === prey)) continue;
            const ox = x[i] - x[j], oz = z[i] - z[j], d = Math.hypot(ox, oz);
            if (d < 1.5 && d > 1e-4) { px += (ox / d) * (1.5 - d) * 2.5; pz += (oz / d) * (1.5 - d) * 2.5; }
          }
        }
        want = Math.atan2(px, pz);
        const off = wrap(want - heading[i]);
        heading[i] += Math.max(-turn * dt, Math.min(turn * dt, off));
        went = Math.abs(off) > 1.2 ? speed * 0.7 : speed; // he slows to turn round
        const nx = Math.max(-half, Math.min(half, x[i] + Math.sin(heading[i]) * went * dt));
        const nz = Math.max(-half, Math.min(half, z[i] + Math.cos(heading[i]) * went * dt));
        this.vx[i] = (nx - x[i]) / dt;
        this.vz[i] = (nz - z[i]) / dt;
        x[i] = nx;
        z[i] = nz;
      } else { this.vx[i] = 0; this.vz[i] = 0; }
      // the move's own clock: feet that go over the ground keep step with it
      const pace = kind.speeds[this.move(i)];
      clock[i] += dt * (pace > 0 && went > 0 ? went / pace : 1);
    }
  }
}
