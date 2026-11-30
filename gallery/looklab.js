// Forge gallery: the look lab. #/looks[/<round>]
//
// How the game should look is chosen here, a round at a time. A round (looks/round-<n>/round.json, read by
// scripts/looks/looklab.py) is a few sections of options: materials the toons could be made of, frames of the
// finished game in the strongest of them, a real toy render beside the "dream" drawn from it, where the game
// is today, and the draft rules of the material. Every picture keeps the words that made it.
//
// The director answers each option: keep, maybe or drop, "more like this", and a note; and the round as a whole.
// Each tap is saved at once (POST /api/looks/<round>/<option>/feedback and /api/looks/<round>/note, which
// looklab.py checks) into looks/feedback.json, which the next round is made from. Nothing else is written, and
// nothing here draws a picture or costs anything.
//
// Not to be confused with gallery/looks.js, which is the looks the renderer can draw a toon in today.

const VERDICT_WORDS = { keep: "Keep", maybe: "Maybe", drop: "Drop" };

async function post(url, body) {
  const answer = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const said = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(said.error || `the gallery said ${answer.status}`);
  return said.result;
}

// The front page's card.
export function lookLabCard(lab, h) {
  const round = lab?.rounds?.[lab.rounds.length - 1];
  if (!round) return null;
  const said = Object.values(lab.feedback?.[round.round]?.options || {}).filter((o) => o.verdict || o.more || o.note).length;
  const all = round.sections.flatMap((s) => s.options).length;
  return h("section", { class: "looklab-shelf" },
    h("h2", { class: "shelf-heading" }, "Look lab"),
    h("a", { class: "card clay-surface world-card looklab-front", href: "#/looks" },
      h("div", { class: "peek" }, round.cover ? h("img", { src: `looks/round-${round.round}/${round.cover}`, alt: "", loading: "lazy" }) : null),
      h("div", { class: "label" },
        h("h2", {}, `Round ${round.round}: ${round.title}`),
        h("p", {}, `${all} options to look over · ${said ? `you have answered ${said}` : "nothing answered yet"}`),
        h("span", { class: "go" }, "Open the look lab →"))));
}

export function lookLabPage({ lab, wanted, h }) {
  const rounds = lab?.rounds || [];
  const round = rounds.find((r) => String(r.round) === String(wanted)) || rounds[rounds.length - 1];
  if (!round) {
    return h("article", { class: "object looklab" }, h("a", { class: "back", href: "#/" }, "← Everything"), h("h1", {}, "Look lab"),
      h("p", { class: "empty" }, "No round yet. A round is a folder in looks/ with a round.json."));
  }
  const base = `looks/round-${round.round}/`;
  const api = `api/looks/${round.round}`;
  const mine = lab.feedback?.[round.round] || {};
  const state = new Map(round.sections.flatMap((s) => s.options).map((o) => [o.id, { ...(mine.options?.[o.id] || {}) }]));
  const judged = round.sections.flatMap((s) => s.options).filter((o) => o.verdict !== false);

  // the bar that follows you down the page: how far through you are, and the sections
  const tally = h("span", { class: "looklab-tally", "aria-live": "polite" });
  const count = () => {
    const n = (v) => judged.filter((o) => state.get(o.id).verdict === v).length;
    const left = judged.length - n("keep") - n("maybe") - n("drop");
    tally.textContent = `${n("keep")} keep · ${n("maybe")} maybe · ${n("drop")} drop · ${left ? `${left} to go` : "all answered"}`;
  };
  count();

  const picture = (p, extra = "") => {
    const words = h("p", { class: "looklab-words" }, "…");
    const shown = p.shown ? h("p", { class: "looklab-shown" }, `Codex was shown: ${p.shown}`) : null;
    const prompt = p.prompt ? h("details", { class: "looklab-prompt", ontoggle: async (e) => {
      if (!e.target.open || words.dataset.read) return;
      words.dataset.read = "1";
      words.textContent = await fetch(base + p.prompt).then((r) => (r.ok ? r.text() : "The words were not kept.")).catch(() => "The words could not be read.");
    } }, h("summary", {}, "The words that made it"), shown, words) : null;
    return h("figure", { class: `looklab-picture ${extra} ${p.kind ? `looklab-${p.kind}` : ""}` },
      h("a", { href: base + p.file, target: "_blank", rel: "noopener", "aria-label": `${p.caption || "Picture"}, full size` },
        h("img", { src: base + p.file, alt: p.caption || "", loading: "lazy", class: p.pixel ? "pixel" : "" })),
      h("figcaption", {}, p.kind ? h("b", {}, p.kind === "toy" ? "The toy" : "The dream") : null, p.kind && p.caption ? " · " : null, p.caption || null, prompt));
  };

  const rules = (list, label = "Its rules, and why") => (list?.length ? h("details", { class: "looklab-rules" },
    h("summary", {}, `${label} (${list.length})`),
    h("dl", {}, list.flatMap((r) => [h("dt", {}, r.rule), h("dd", {}, r.why)]))) : null);

  // An experience vignette's caption: what the player does and feels, why they come back, and what it would take.
  // (a golf hole of round 3 has the moment, its plaque, how the history becomes the hole, and the check that the swing is unchanged)
  const PLAY_WORDS = [["moment", "The moment"], ["hole", "How it becomes the hole"], ["swing", "The swing"],
    ["does", "What you do"], ["feels", "How it feels"], ["back", "Why you come back"], ["tech", "What it runs on"],
    ["made", "When things get made"], ["cost", "Cost and how hard"], ["canon", "A story decision?"]];
  const experience = (play) => (play ? h("div", { class: "looklab-caption" },
    play.plaque ? h("blockquote", { class: "looklab-plaque" }, h("span", {}, "On the plaque"), play.plaque) : null,
    h("dl", { class: "looklab-play" },
      PLAY_WORDS.filter(([key]) => play[key]).flatMap(([key, word]) => [h("dt", {}, word), h("dd", {}, play[key])]))) : null);

  const answerBox = (option) => {
    const s = state.get(option.id);
    const said = h("span", { class: "looklab-said", "aria-live": "polite" }, s.at ? `Saved ${s.at}` : "");
    const save = async (change) => {
      said.textContent = "Saving…";
      said.classList.remove("failed");
      try {
        Object.assign(s, await post(`${api}/${option.id}/feedback`, change));
        said.textContent = `Saved ${s.at}`;
        return true;
      } catch (err) {
        said.textContent = `Not saved: ${err.message || err}`;
        said.classList.add("failed");
        return false;
      }
    };
    const card = { el: null };
    const paint = () => {
      verdicts.forEach(([key, chip]) => chip.setAttribute("aria-pressed", String(s.verdict === key)));
      more.setAttribute("aria-pressed", String(Boolean(s.more)));
      card.el?.setAttribute("data-verdict", s.verdict || "");
      count();
    };
    const verdicts = option.verdict === false ? [] : Object.entries(VERDICT_WORDS).map(([key, word]) => [key, h("button", {
      class: `chip clay-chip looklab-verdict looklab-${key}`, type: "button", "aria-pressed": "false",
      onclick: async () => { const was = s.verdict; s.verdict = was === key ? null : key; paint(); if (!(await save({ verdict: s.verdict }))) { s.verdict = was; paint(); } },
    }, word)]);
    const more = h("button", { class: "chip clay-chip looklab-more", type: "button", "aria-pressed": "false", hidden: option.verdict === false,
      onclick: async () => { const was = s.more; s.more = !was; paint(); if (!(await save({ more: s.more }))) { s.more = was; paint(); } } }, "More like this");
    const text = h("textarea", { class: "casting-note-text", rows: "2", maxlength: String(lab.note_chars || 2000), "aria-label": `A note on ${option.name}`,
      placeholder: option.ask || "What works, what doesn't, what to try next." });
    text.value = s.note || "";
    const keep = h("button", { class: "clay-button looklab-save", type: "button", onclick: async () => {
      if (text.value.trim() === (s.note || "")) return;
      keep.disabled = true;
      await save({ note: text.value });
      keep.disabled = false;
    } }, "Save note");
    text.addEventListener("blur", () => keep.click());  // a note is kept when you move on, too
    const box = h("div", { class: "looklab-answer" },
      verdicts.length ? h("div", { class: "looklab-chips", role: "group", "aria-label": `Your answer on ${option.name}` }, verdicts.map(([, chip]) => chip), more) : null,
      text, h("div", { class: "looklab-save-row" }, keep, said));
    return { box, bind: (el) => { card.el = el; paint(); } };
  };

  const optionCard = (option, section) => {
    const answer = answerBox(option);
    const pictures = option.pictures || [];
    const pair = pictures.some((p) => p.kind === "toy");
    const el = h("section", { class: "clay-surface looklab-option", id: `look-${option.id}` },
      h("header", {},
        h("h3", {}, option.name),
        h("code", { class: "looklab-id" }, option.id)),
      h("p", { class: "looklab-line" }, option.line),
      option.came ? h("p", { class: "looklab-came" }, h("b", {}, "What came back: "), option.came) : null,
      pictures.length ? h("div", { class: `looklab-pictures ${pair ? "pair" : ""} ${section.layout || ""} n${Math.min(pictures.length, 4)}` }, pictures.map((p) => picture(p))) : null,
      rules(option.rules),
      experience(option.play),
      option.spec && lab.spec ? specSheet(lab.spec) : null,
      answer.box);
    answer.bind(el);
    return el;
  };

  const specSheet = (spec) => h("div", { class: "looklab-spec" },
    h("p", { class: "looklab-spec-what" }, spec.what),
    h("ol", { class: "looklab-spec-rules" }, spec.rules.map((r) => h("li", {}, h("b", {}, r.rule), h("span", {}, r.why)))),
    h("h4", {}, "The test"),
    h("p", {}, spec.test),
    h("h4", {}, "Where it comes from"),
    h("ul", { class: "looklab-heritage" }, spec.heritage.map((x) => h("li", {}, h("b", {}, `${x.name}. `), x.what))),
    h("h4", {}, "Not this"),
    h("ul", { class: "looklab-heritage" }, spec.not.map((x) => h("li", {}, h("b", {}, `${x.name}. `), x.what))),
    h("h4", {}, "Still open"),
    h("ul", { class: "looklab-heritage" }, spec.open.map((x) => h("li", {}, x))));

  // the round's own note
  const roundSaid = h("span", { class: "looklab-said", "aria-live": "polite" }, mine.note?.at ? `Saved ${mine.note.at}` : "");
  const roundText = h("textarea", { class: "casting-note-text", rows: "4", maxlength: String(lab.note_chars || 2000), "aria-label": "A note on the whole round",
    placeholder: "Anything about the round as a whole: the direction, what's missing, what you'd like to see next." });
  roundText.value = mine.note?.text || "";
  let roundKept = roundText.value;
  const roundKeep = h("button", { class: "clay-button looklab-save", type: "button", onclick: async () => {
    if (roundText.value.trim() === roundKept) return;
    roundKeep.disabled = true;
    roundSaid.classList.remove("failed");
    try {
      const note = await post(`${api}/note`, { text: roundText.value });
      roundKept = note.text;
      roundSaid.textContent = `Saved ${note.at}`;
    } catch (err) {
      roundSaid.textContent = `Not saved: ${err.message || err}`;
      roundSaid.classList.add("failed");
    }
    roundKeep.disabled = false;
  } }, "Save note");
  roundText.addEventListener("blur", () => roundKeep.click());

  return h("article", { class: "object looklab" },
    h("a", { class: "back", href: "#/" }, "← Everything"),
    h("p", { class: "kicker looklab-kicker" }, `Look lab · round ${round.round} · ${round.made}`),
    h("h1", {}, round.title),
    h("p", { class: "lede" }, round.intro),
    rounds.length > 1 ? h("div", { class: "versions" }, rounds.map((r) => h("a", { class: "chip clay-chip", href: `#/looks/${r.round}`, "aria-pressed": String(r.round === round.round) }, `Round ${r.round}: ${r.short || r.title}`))) : null,
    h("p", { class: "looklab-how" }, h("b", {}, "How to answer. "), "Under each option: Keep, Maybe or Drop; “More like this” if the next round should grow from it; and a note if you have one. Every tap is saved straight away, so you can stop and come back. Tap a picture to see it full size."),
    h("nav", { class: "looklab-bar clay-surface", "aria-label": "This round" },
      h("div", { class: "looklab-jump" }, round.sections.map((s) => h("button", { class: "chip clay-chip", type: "button",
        onclick: () => document.getElementById(`looks-${s.id}`)?.scrollIntoView({ behavior: "smooth", block: "start" }) }, s.short || s.title))),
      tally),
    round.sections.map((s) => h("section", { class: "looklab-section", id: `looks-${s.id}` },
      h("h2", {}, s.title),
      h("p", { class: "lede" }, s.lede),
      s.options.map((o) => optionCard(o, s)))),
    h("section", { class: "looklab-section", id: "looks-round-note" },
      h("h2", {}, "The round as a whole"),
      h("div", { class: "clay-surface looklab-option" },
        h("p", { class: "looklab-line" }, round.next || "The next round starts from what you kept, grows from “more like this”, leaves out what you dropped, and answers your notes."),
        roundText, h("div", { class: "looklab-save-row" }, roundKeep, roundSaid))));
}
