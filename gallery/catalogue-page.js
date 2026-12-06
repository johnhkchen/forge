// #/catalogue[/<group>]: the resort's shared furnishings (catalogue/resort.json), every piece in every colourway,
// set out on a floor the cottage page draws (so it turns, and says what it costs), with what the needs engine reads
// of each piece under it. The showroom, the same pieces in an inn room and a bungalow, is the level #/cottage/showroom.
import { drawnKinds, lineupLevel, loadCatalogue } from "./catalogue.js";
import { cottagePage } from "./cottage.js";

// what the engine scores of a piece, said plainly
function effects(k) {
  const out = [];
  if (k.bed) out.push(`sleeps ${k.bed.sleeps}, ${k.bed.len} m long, comfort ${k.bed.comfort}`);
  if (k.seat) out.push(`a seat${k.seat.arms ? " with arms" : ""}, comfort ${k.seat.comfort}`);
  if (k.lamp) out.push(`light: ${k.lamp.lux} lux to ${k.lamp.range} m`);
  if (k.storage) out.push("storage");
  if (k.luggage) out.push(`takes ${k.luggage.cases} case${k.luggage.cases === 1 ? "" : "s"}`);
  if (k.surface) out.push("a surface to put things on");
  if (k.curtain) out.push(`${k.curtain} curtains, hung on a window`);
  if (k.mirror) out.push("a mirror");
  if (k.fan) out.push("moves air");
  if (k.kettle) out.push("makes tea");
  if (k.clock) out.push("tells the time");
  if (k.blanket) out.push("an extra blanket");
  if (k.seal) out.push("seals the door against noise");
  if (k.covers) out.push("covers the outlets");
  if (k.tall) out.push("tall: screens a view");
  if (k.flat) out.push("lies flat: walked over");
  if (k.mount) out.push({ wall: "hangs on a wall", top: "stands on a piece", window: "hangs on a window", fitted: "fitted to the room" }[k.mount] || k.mount);
  if (k.power) out.push("needs a socket");
  if (k.outdoor) out.push(k.outdoor === "only" ? "out of doors only" : "indoors or out");
  if (k.motifable) out.push("can carry the house motif");
  return out;
}

export function cataloguePage({ h, wanted }) {
  const chip = (label, pressed, onclick) => h("button", { class: "chip clay-chip", type: "button", "aria-pressed": String(pressed), onclick }, label);
  const stage = h("div", { class: "catalogue-stage" }, h("div", { class: "status" }, "Setting the catalogue out…"));
  const cards = h("div", { class: "catalogue-cards" });
  const head = h("div", {});
  const rows = h("div", { class: "cottage-controls" });
  let inner = null;
  const page = h("section", { class: "catalogue-page" }, h("a", { href: "#/", class: "back" }, "← Everything"), h("h1", {}, "Resort furnishings"), head, rows, stage, h("h2", {}, "Every piece, and what the needs engine reads of it"), cards);
  page.dispose = () => inner?.dispose();

  (async () => {
    try {
      const [doc, manifest] = await Promise.all([loadCatalogue(), fetch("cottage/meshes/manifest.json").then((r) => r.json()).catch(() => ({ meshes: {} }))]);
      const ways = Object.entries(doc.colourways);
      const swatch = (hex) => h("span", { class: "catalogue-swatch", style: `background:${hex}` });
      head.replaceChildren(
        h("p", { class: "cottage-lede" }, `One catalogue for the inn rooms, the bungalows and the cottages: ${Object.keys(doc.kinds).length} kinds, ${doc.engine.kinds} of them the needs engine's own (read from its branch word for word), ${Object.keys(doc.kinds).length - doc.engine.kinds} new here in the same shape. The house motif is the ${doc.motif.name}: ${doc.motif.about}.`),
        h("div", { class: "catalogue-ways" }, ...ways.map(([, way]) => h("div", { class: "catalogue-way clay-surface" }, swatch(way.accent), swatch(way.wood), h("strong", {}, way.name), h("small", {}, way.house ? " (the house's) " : " "), h("span", {}, way.about)))),
        h("p", { class: "cottage-lede" }, "A colourway is the same mesh with the few colours of its small picture moved: the stripe's colours to the colourway's stripe, the wood's to its wood. ",
          h("a", { href: "#/cottage/showroom" }, "See them in a room: the showroom →")));

      const groups = [["all", "Everything"], ...doc.groups.map((g) => [g, g])];
      const start = Math.max(0, groups.findIndex(([g]) => g.toLowerCase().replaceAll(" ", "-") === wanted));
      const groupChips = groups.map(([g, label], i) => chip(label, i === start, () => {
        groupChips.forEach((c, k) => c.setAttribute("aria-pressed", String(k === i)));
        history.replaceState(null, "", g === "all" ? "#/catalogue" : `#/catalogue/${g.toLowerCase().replaceAll(" ", "-")}`);   // (a link to it, and the variants bar follows)
        show(g);
      }));
      rows.replaceChildren(h("div", { class: "versions cottage-row", role: "group", "aria-label": "Which pieces" }, h("span", { class: "row-label" }, "Pieces"), ...groupChips));

      const show = (group) => {
        inner?.dispose();
        const ids = drawnKinds(doc, group === "all" ? null : group);
        const level = lineupLevel(doc, ids, ways.map(([id]) => id), { across: group === "all" ? 4 : 1 });
        inner = cottagePage({ h, made: { level, catalogue: doc, title: group === "all" ? "All of it, set out" : group,
          lede: `Each row is one piece; across the row, its colourways (${ways.map(([, w]) => w.name).join(", ")}). Turn it to see every side.` } });
        stage.replaceChildren(inner);
        page.cottagePage = inner;
        const listed = Object.entries(doc.kinds).filter(([, k]) => group === "all" || k.group === group);
        cards.replaceChildren(...listed.map(([id, k]) => {
          const mesh = k.mesh && manifest.meshes[k.mesh];
          const art = k.art === "mesh" ? (mesh ? `one mesh, ${mesh.triangles} triangles, a ${mesh.picture ? `${mesh.picture[0]}×${mesh.picture[1]} picture` : "picture"} of ${mesh.colours || "few"} colours` : "mesh still to be made: a grey box stands in")
            : k.art === "authored" ? "made of simple shapes by the page" : "nothing to draw: a fitting";
          return h("div", { class: "catalogue-card clay-surface" },
            k.mesh ? h("img", { src: `cottage/pictures/small/${k.mesh}.jpg`, alt: "", loading: "lazy", onerror: (e) => e.target.remove() }) : null,
            h("div", {},
              h("h3", {}, k.name, h("small", {}, ` ${id}${k.from === "resort" ? " · new" : ""}`)),
              h("p", {}, k.w ? `${k.w} × ${k.d} m on the floor${k.h ? `, ${k.h} m high` : ""} · ` : "", `${k.price} credits · ${k.group}`),
              h("p", {}, effects(k).join(" · ") || "no effect of its own"),
              h("p", { class: "catalogue-art" }, art, k.colourways ? ` · ${k.colourways.length} colourways` : "")));
        }));
      };
      show(groups[start][0]);
    } catch (error) {
      stage.replaceChildren(h("div", { class: "status" }, `The catalogue could not be set out: ${error.message}`));
    }
  })();
  return page;
}
