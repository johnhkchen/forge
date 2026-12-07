// What the variants sidebar (gallery/variants.js) lists on each page that is the same page for different entries,
// worked out from the address and from what the gallery already loads: app.js's runs, sets, takes, comics, dioramas,
// videos and world, and the few lists a page module fetches for itself (casting, the look lab's rounds, the rooms'
// guests and rooms, the catalogue's groups, the cottage's levels). Nothing here is a hard-coded list of entries: a
// new level file in cottage/levels/, a new run or a new round shows up by itself.
//
// variantsFor(hash, data) gives { title, groups } (see variants.js) or null for a page with no variants.

const memo = new Map();
const get = (url) => {
  if (!memo.has(url)) memo.set(url, fetch(url).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  return memo.get(url);
};
// a new page asks again (a candidate's notes may have changed); a page moving within itself does not
export function forgetVariants() { memo.clear(); }

const dec = (s) => (s === undefined || s === null ? s : decodeURIComponent(s));
const enc = encodeURIComponent;
const title = (s) => s.charAt(0).toUpperCase() + s.slice(1);

// ---------- the cottage ----------

// a level file's family, by its id: a detail retry's A/B is compared against its fellows, a line-up of pieces against
// the other line-ups, and every other level is a level. (cottage/levels/<id>.json; a new one lands in its family.)
const levelFamily = (id) => (/^detail-ab-/.test(id) ? "compare" : /-pieces$/.test(id) || id === "lineup" ? "pieces" : "level");
// a short name: "The showroom: an inn room and a bungalow" is "The showroom"; "The detail retry: round oak, v1, …" is "round oak"
function levelLabel(level) {
  const name = level.name || level.id;
  if (levelFamily(level.id) === "compare") return (name.split(":")[1] || level.id.replace(/^detail-ab-/, "")).split(",")[0].trim();
  return name.split(":")[0].replace(/, front to the south$/, "").trim();
}
const SEASON_SWATCH = { spring: "#b5d67e", summer: "#5e9b48", autumn: "#d4812f", winter: "#dce7f1" };
const FAMILY_LABEL = { level: "Level", pieces: "Pieces", compare: "Compare" };

async function cottage(wanted) {
  const levels = await get("api/cottage-levels");
  if (!Array.isArray(levels) || !levels.length) return null;
  const drawn = ((wanted || "").match(/~(\w+)/) || [])[1] || null;   // how it is drawn (round five's impostors), kept across seasons
  const [id, seasonWanted] = (wanted || "santa").replace(/~\w+/, "").split("@");
  const here = levels.find((l) => l.id === id);
  const seasonNow = here?.seasons?.includes(seasonWanted) ? seasonWanted : here?.season;
  // the season goes along to a level that has it (oak in winter against boulder in winter)
  const at = (level, season = seasonNow, mode = null) => {
    const home = level.home_season || "summer";
    return `#/cottage/${enc(level.id)}${mode ? `~${mode}` : ""}${level.seasons?.includes(season) && season !== home ? `@${season}` : ""}`;
  };
  const families = ["level", "compare", "pieces"].map((family) => ({
    label: FAMILY_LABEL[family],
    main: here ? levelFamily(here.id) === family : family === "level",
    entries: levels.filter((l) => levelFamily(l.id) === family).map((l) => ({ label: levelLabel(l), title: l.name, hash: at(l), current: l.id === id })),
  }));
  const seasons = here?.seasons ? [{ label: "Season", entries: here.seasons.map((s) => ({ label: title(s), swatch: SEASON_SWATCH[s], hash: at(here, s, drawn), current: s === seasonNow })) }] : [];
  // a level with impostors baked (carpentry round five) can be drawn each way, to flip between
  const DRAWN = [[null, "Meshes", "as before: the baseline"], ["compact", "Meshes, small toon sheets", "C: the toons' sheets compact, only the sizes near the zoom"],
    ["pieces", "Pieces as pictures", "A: every still piece a picture, one atlas, one draw"], ["backdrop", "One picture", "B: the whole still level one picture a view, zoom and cutaway"],
    ["hybrid", "Picture far, meshes near", "B out to Room, the meshes from Close in"]];
  const ways = here?.impostors ? [{ label: "Drawn as", entries: DRAWN.map(([mode, label, note]) => ({ label, note, hash: at(here, seasonNow, mode), current: mode === drawn })) }] : [];
  // the level's own family first, then its seasons, then the rest
  const main = families.filter((g) => g.main);
  return { title: "Cottage", groups: [...main, ...ways, ...seasons, ...families.filter((g) => !g.main)] };
}

// ---------- the gallery's own pages ----------

const runThumb = (run) => (run.card ? `runs/${enc(run.id)}/${run.card}` : null);
const setThumb = (set) => (set?.picture ? `sets/${enc(set.id)}/${set.picture}` : null);

function runPage(m, { runs, versionsOf, VERSION_NAMES }) {
  const run = runs.find((r) => r.id === dec(m[1]));
  if (!run) return null;
  const versions = versionsOf(run);
  const start = versions.find((v) => v.name === m[2]) || versions.find((v) => v.name === "web") || versions[versions.length - 1];
  return { title: run.name || "Object", groups: [
    { label: "Object", main: true, entries: runs.filter((r) => r.name || r === run).map((r) => ({ label: r.name || r.id, note: (r.made || "").slice(0, 10), thumb: runThumb(r), hash: `#/run/${enc(r.id)}`, current: r === run })) },
    { label: "Version", entries: versions.map((v) => ({ label: VERSION_NAMES[v.name] || v.name, hash: `#/run/${enc(run.id)}/${v.name}`, current: v === start })) },
  ] };
}

function setPage(m, { sets, takes }) {
  const set = sets.find((s) => s.id === dec(m[1]));
  if (!set) return null;
  const filmed = takes.filter((t) => t.set === set.id);
  const take = filmed.find((t) => t.id === dec(m[2])) || null;
  const cameras = Object.keys(set.cameras || {});
  const camera = cameras.includes(m[3]) ? m[3] : take && cameras.length ? cameras[0] : null;
  const base = `#/set/${enc(set.id)}`;
  return { title: set.title || set.name, groups: [
    { label: "Place", main: true, entries: sets.map((s) => ({ label: s.title || s.name, thumb: setThumb(s), hash: `#/set/${enc(s.id)}`, current: s === set })) },
    { label: "Shot", entries: [{ label: "No shot playing", hash: base, current: !take }, ...filmed.map((t) => ({ label: t.title || t.id, hash: `${base}/${enc(t.id)}`, current: t === take }))] },
    take ? { label: "Camera", entries: cameras.map((c) => ({ label: title(c.replace(/_/g, " ")), hash: `${base}/${enc(take.id)}/${c}`, current: c === camera })) } : null,
  ].filter(Boolean) };
}

function worldPage(m, { world, sets, withPlanned, words }) {
  if (!world?.epochs?.length) return null;
  const saved = world.epochs.find((e) => e.name === dec(m[1])) || world.epochs.find((e) => e.name === world.now) || world.epochs[world.epochs.length - 1];
  const epoch = withPlanned(saved);
  const place = epoch.places[dec(m[2])] ? dec(m[2]) : null;
  const base = `#/world/${saved.name}`;
  return { title: world.title || "The world", groups: [
    { label: "Place", main: true, entries: [{ label: "The whole world", hash: base, current: !place },
      ...Object.entries(epoch.places).map(([name, p]) => ({ label: p.label || words(name), note: p.planned ? "planned" : null, thumb: setThumb(sets.find((s) => s.id === p.set)), hash: `${base}/${enc(name)}`, current: name === place }))] },
    { label: "Epoch", entries: world.epochs.map((e) => ({ label: `Epoch ${e.number} · ${e.title}`, hash: `#/world/${e.name}`, current: e === saved })) },
  ] };
}

function marblePage(m, { sets }) {
  const grown = sets.filter((s) => s.marble);
  const set = grown.find((s) => s.id === dec(m[1]));
  if (!set) return null;
  const cameras = Object.keys(set.cameras || {});
  const camera = cameras.includes(m[2]) ? m[2] : cameras[0];
  return { title: set.title || set.name, groups: [
    { label: "Place", main: true, entries: grown.map((s) => ({ label: s.title || s.name, thumb: setThumb(s), hash: `#/marble/${enc(s.id)}`, current: s === set })) },
    { label: "Camera", entries: cameras.map((c) => ({ label: `From the ${c.replace(/_/g, " ")}`, hash: `#/marble/${enc(set.id)}/${c}`, current: c === camera })) },
  ] };
}

function cardsPage(m, { runs }) {
  const carded = runs.filter((r) => r.cards?.length);
  const run = carded.find((r) => r.id === dec(m[2]));
  if (!run) return null;
  return { title: "Flat cards", groups: [{ label: "Toon", main: true, entries: carded.map((r) => ({ label: r.name || r.id, thumb: runThumb(r), hash: `#/${m[1]}/${enc(r.id)}`, current: r === run })) }] };
}

function tagPage(m, { runs }) {
  const carded = runs.filter((r) => r.cards?.length);
  if (!carded.length) return null;
  const mixed = m[1] === "mixed", spec = mixed ? dec(m[2] || "") : null;
  const run = !mixed && carded.find((r) => r.id === dec(m[1]));
  if (!mixed && !run) return null;
  return { title: "Tag", groups: [{ label: "Field", main: true, entries: [
    { label: "The usual mix", hash: "#/tag/mixed", current: mixed && !spec },
    { label: "Everyone at once", hash: "#/tag/mixed/all", current: mixed && spec === "all" },
    ...carded.map((r) => ({ label: r.name || r.id, thumb: runThumb(r), hash: `#/tag/${enc(r.id)}`, current: r === run })),
  ] }] };
}

function watchPage(m, { takes }) {
  const id = dec(m[1]), clip = m[2] === undefined ? null : dec(m[2]);
  const watched = takes.find((t) => t.id === id && (!clip || t.clip === clip)) || takes.find((t) => t.id === id);
  if (!watched) return null;
  return { title: "Watch", groups: [{ label: "Take", main: true, entries: takes.map((t) => ({ label: t.title || t.id, note: [t.set, t.clip].filter(Boolean).join(" · "), hash: `#/watch/${enc(t.id)}/${enc(t.clip || "")}`, current: t === watched })) }] };
}

const simple = (label, title, list, key, hashOf, labelOf, thumbOf = () => null) => (m) => {
  const wanted = dec(m[1]);
  if (!list?.some((x) => x[key] === wanted)) return null;
  return { title, groups: [{ label, main: true, entries: list.map((x) => ({ label: labelOf(x), thumb: thumbOf(x), hash: hashOf(x), current: x[key] === wanted })) }] };
};

async function castingPage(m) {
  const roles = await get("api/casting");
  const role = Array.isArray(roles) && roles.find((r) => r.id === dec(m[1]));
  if (!role) return null;
  const candidate = m[2] && role.candidates.find((c) => c.id === dec(m[2]));
  const roleGroup = { label: "Role", entries: roles.map((r) => ({ label: r.title || r.id, hash: `#/casting/${enc(r.id)}`, current: r === role })) };
  if (!candidate) return { title: "Casting", groups: [{ ...roleGroup, main: true }] };
  const take = candidate.takes.find((t) => String(t.n) === String(m[3])) || candidate.takes[candidate.takes.length - 1];
  const base = `#/casting/${enc(role.id)}`;
  return { title: role.title || "Casting", groups: [
    { label: "Candidate", main: true, entries: role.candidates.map((c) => ({ label: c.name || c.id, note: c.status, thumb: c.picture || null, hash: `${base}/${enc(c.id)}`, current: c === candidate })) },
    { label: "Take", entries: candidate.takes.map((t) => ({ label: `Take ${t.n}`, note: t.run_name || t.made || null, hash: `${base}/${enc(candidate.id)}/${t.n}`, current: t === take })) },
    roleGroup,
  ] };
}

async function looksPage(m) {
  const lab = await get("api/looks");
  const rounds = lab?.rounds || [];
  if (!rounds.length) return null;
  const round = rounds.find((r) => String(r.round) === String(m[1])) || rounds[rounds.length - 1];
  return { title: "Look lab", groups: [{ label: "Round", main: true, entries: rounds.map((r) => ({
    label: `Round ${r.round}${r.short ? ` · ${r.short}` : ""}`, note: r.title, thumb: r.cover ? `looks/round-${r.round}/${r.cover}` : null, hash: `#/looks/${r.round}`, current: r === round })) }] };
}

async function roomsPage(m) {
  const { GUESTS, ROOMS } = await import("./rooms-data.js");
  const guest = GUESTS.find((g) => g.id === dec(m[1])) || GUESTS[0];
  const room = ROOMS.find((r) => r.id === dec(m[2])) || ROOMS[3] || ROOMS[0];
  return { title: "Rooms", groups: [
    { label: "Guest", main: true, entries: GUESTS.map((g) => ({ label: g.name, swatch: g.colour, hash: `#/rooms/${g.id}/${room.id}`, current: g === guest })) },
    { label: "Room", entries: ROOMS.map((r) => ({ label: r.name, note: r.where || null, hash: `#/rooms/${guest.id}/${r.id}`, current: r === room })) },
  ] };
}

async function cataloguePage(m) {
  const { loadCatalogue } = await import("./catalogue.js");
  const doc = await loadCatalogue().catch(() => null);
  if (!doc?.groups?.length) return null;
  const slug = (g) => g.toLowerCase().replaceAll(" ", "-");
  const wanted = dec(m[1]);
  const here = doc.groups.find((g) => slug(g) === wanted);
  return { title: "Catalogue", groups: [{ label: "Pieces", main: true, entries: [
    { label: "Everything", hash: "#/catalogue", current: !here },
    ...doc.groups.map((g) => ({ label: g, hash: `#/catalogue/${slug(g)}`, current: g === here })),
  ] }] };
}

// ---------- the resort ----------
// One place, walked through in parts: where to start, and the walk done for you.
function resort(wanted) {
  const parts = [["", "At the pavilion"], ["tour", "The whole way, walked for you"], ["ride", "On the tram"], ["district", "The Forge District"], ["forge", "Inside the Forge building"]];
  return { title: "Resort", groups: [{ label: "Start", main: true, entries: parts.map(([id, label]) => ({ label, hash: id ? `#/resort/${id}` : "#/resort", current: (wanted || "") === id })) }] };
}

// ---------- the address to its family ----------

export async function variantsFor(hash, data) {
  const { comics, dioramas, videos } = data;
  const families = [
    [/^#\/cottage(?:\/([^/]+))?$/, (m) => cottage(dec(m[1]))],
    [/^#\/resort(?:\/([^/]+))?$/, (m) => resort(dec(m[1]))],
    [/^#\/run\/([^/]+)(?:\/([a-z]+))?$/, (m) => runPage(m, data)],
    [/^#\/set\/([^/]+)(?:\/([^/]+))?(?:\/([a-z_]+))?$/, (m) => setPage(m, data)],
    [/^#\/world(?:\/([^/]+))?(?:\/([^/]+))?(?:\/([^/]+))?$/, (m) => worldPage(m, data)],
    [/^#\/marble\/([^/?]+)(?:\/([^/?]+))?(?:\?(.*))?$/, (m) => marblePage(m, data)],
    [/^#\/(cards|impostor)\/([^/]+)$/, (m) => cardsPage(m, data)],
    [/^#\/tag\/mixed(?:\/([^/]+))?$/, (m) => tagPage(["", "mixed", m[1]], data)],
    [/^#\/tag\/([^/]+)$/, (m) => tagPage(m, data)],
    [/^#\/watch\/([^/]+)(?:\/([^/]*))?$/, (m) => watchPage(m, data)],
    [/^#\/diorama\/([^/]+)$/, simple("Diorama", "Dioramas", dioramas?.filter((d) => d.glb), "name", (d) => `#/diorama/${enc(d.name)}`, (d) => d.title || d.name, (d) => (d.card ? `dioramas/${enc(d.name)}/${d.card}` : null))],
    [/^#\/comic\/([^/]+)$/, simple("Comic", "Comics", comics, "name", (c) => `#/comic/${enc(c.name)}`, (c) => c.title || c.name)],
    [/^#\/video\/([^/]+)$/, simple("Clip", "Your clips", videos, "id", (v) => `#/video/${enc(v.id)}`, (v) => v.title || v.id)],
    [/^#\/restyle\/([^/]+)$/, async (m) => simple("Restyle", "Restyles", await get("api/restyles"), "id", (r) => `#/restyle/${enc(r.id)}`, (r) => r.title || r.id)(m)],
    [/^#\/casting\/([^/]+)(?:\/([^/]+))?(?:\/(\d+))?$/, castingPage],
    [/^#\/looks(?:\/(\d+))?$/, looksPage],
    [/^#\/rooms(?:\/([^/]+))?(?:\/([^/]+))?$/, roomsPage],
    [/^#\/catalogue(?:\/([^/]+))?$/, cataloguePage],
  ];
  for (const [pattern, family] of families) {
    const m = hash.match(pattern);
    if (m) return family(m);
  }
  return null;
}
