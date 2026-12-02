// The variants sidebar: on a page that is the same page for different entries (a cottage level, a run, a set, a
// round of the look lab), a bar on the right lists the other entries, so one is picked here rather than by editing
// the address. It collapses to a slim tab, and remembers that per viewer; at phone width it is a drawer, shut to begin with.
//
//   import { variants } from "./variants.js";
//   variants.set({ title: "Cottage", groups: [
//     { label: "Level", main: true, entries: [{ label: "Santa's vacation cottage", hash: "#/cottage/santa", current: true }, …] },
//     { label: "Season", entries: [{ label: "Winter", hash: "#/cottage/landscape-kit@winter", swatch: "#cfe0ee" }, …] },
//   ] });
//   variants.set(null);   // a page with no variants: no sidebar at all
//
// An entry: label, hash (where picking it goes), and optionally current, thumb (a small picture's URL), swatch (a CSS
// colour), note (a second, smaller line) and title (the tooltip). A group of fewer than two entries is not shown.
// Keys: [ and ] step through the main group (the one marked main, else the first); up and down do it too while the
// bar has the focus; \ shows or hides the bar; Escape shuts the drawer on a phone.

const KEY = "forge.variants.open";
const PHONE = "(max-width: 699px), (orientation: landscape) and (max-height: 500px)";   // a phone on its side is a phone too

const remembered = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
const remember = (open) => { try { localStorage.setItem(KEY, open ? "1" : "0"); } catch { /* no storage: it is only forgotten */ } };

function el(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined && v !== false) node.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) if (kid !== null && kid !== undefined && kid !== false) node.append(kid);
  return node;
}

class Variants {
  constructor() {
    this.groups = [];
    this.phone = matchMedia(PHONE);
    const kept = remembered();
    this.desktopOpen = kept === null ? true : kept === "1";
    this.drawerOpen = false;   // at phone width the bar is a drawer, shut on every page until asked for
    this.built = false;
  }

  build() {
    if (this.built) return;
    this.built = true;
    this.title = el("h2", { class: "variants-title", id: "variants-title" }, "Variants");
    this.list = el("div", { class: "variants-groups" });
    this.close = el("button", { class: "variants-close clay-chip", type: "button", "aria-label": "Hide the variants", title: "Hide (\\)", onclick: () => this.toggle(false) }, "›");
    this.bar = el("aside", { class: "variants", "aria-labelledby": "variants-title", tabindex: "-1" },
      el("div", { class: "variants-head" }, this.title, this.close),
      this.list,
      el("p", { class: "variants-keys" }, el("kbd", {}, "["), " ", el("kbd", {}, "]"), " step · ", el("kbd", {}, "\\"), " hide"));
    this.tab = el("button", { class: "variants-tab clay-chip", type: "button", "aria-label": "Show the variants", title: "Show the variants (\\)", "aria-expanded": "false", onclick: () => this.toggle(true) },
      el("span", { class: "variants-tab-arrow", "aria-hidden": "true" }, "‹"), el("span", { class: "variants-tab-word" }, "Variants"));
    this.scrim = el("div", { class: "variants-scrim", onclick: () => this.toggle(false) });
    document.body.append(this.scrim, this.bar, this.tab);
    document.addEventListener("keydown", (e) => this.key(e));
    this.phone.addEventListener?.("change", () => this.layout());
  }

  get open() { return this.phone.matches ? this.drawerOpen : this.desktopOpen; }

  // groups: as above; null or [] for none.
  set(spec) {
    const groups = (spec?.groups || []).filter((g) => g && g.entries?.length > 1);
    this.groups = groups;
    if (!groups.length) {
      document.body.classList.remove("has-variants", "variants-open");
      if (this.built) { this.bar.hidden = true; this.tab.hidden = true; this.scrim.hidden = true; }
      return;
    }
    this.build();
    const hadFocus = this.bar.contains(document.activeElement) ? document.activeElement.dataset.group : null;
    this.title.textContent = spec.title || "Variants";
    this.list.replaceChildren(...groups.map((group, gi) => el("section", { class: "variants-group", role: "group", "aria-label": group.label },
      el("h3", { class: "variants-label" }, group.label),
      el("ul", { class: "variants-entries" }, group.entries.map((entry) => el("li", {},
        el("a", { class: `variants-entry clay-chip${entry.thumb ? " has-thumb" : ""}`, href: entry.hash, "aria-current": entry.current ? "page" : null, title: entry.title || null, "data-group": String(gi),
          onclick: () => { if (this.phone.matches) this.toggle(false, { focus: false }); } },
          entry.thumb ? el("img", { class: "variants-thumb", src: entry.thumb, alt: "", loading: "lazy", decoding: "async", onerror: (e) => e.target.remove() }) : null,
          !entry.thumb && entry.swatch ? el("span", { class: "variants-swatch", style: `background:${entry.swatch}`, "aria-hidden": "true" }) : null,
          el("span", { class: "variants-words" }, el("span", { class: "variants-name" }, entry.label), entry.note ? el("small", {}, entry.note) : null))))))));
    this.layout();
    // the current entry in view; and if the focus was in the bar (stepping with the keys), it stays there
    const current = [...this.list.querySelectorAll('[aria-current="page"]')];
    current.forEach((a) => a.scrollIntoView?.({ block: "nearest" }));
    if (hadFocus !== null) (current.find((a) => a.dataset.group === hadFocus) || current[0] || this.bar).focus({ preventScroll: true });
  }

  layout() {
    if (!this.built || !this.groups.length) return;
    const open = this.open, phone = this.phone.matches;
    document.body.classList.add("has-variants");
    document.body.classList.toggle("variants-open", open && !phone);
    document.body.classList.toggle("variants-drawer", open && phone);
    this.bar.hidden = false;
    this.bar.classList.toggle("is-open", open);
    this.bar.inert = !open;
    this.bar.setAttribute("aria-hidden", String(!open));
    this.tab.hidden = false;
    this.tab.classList.toggle("is-hidden", open);
    this.tab.setAttribute("aria-expanded", String(open));
    this.scrim.hidden = !(open && phone);
  }

  toggle(open = !this.open, { focus = true } = {}) {
    if (this.phone.matches) this.drawerOpen = open;
    else { this.desktopOpen = open; remember(open); }
    this.layout();
    if (!focus || !this.groups.length) return;
    if (open) (this.list.querySelector('[aria-current="page"]') || this.bar).focus({ preventScroll: true });
    else if (this.bar.contains(document.activeElement) || document.activeElement === document.body) this.tab.focus({ preventScroll: true });
  }

  // one step along a group (the main one unless the focus is in another), round from the end to the start
  step(by, groupIndex = null) {
    const gi = groupIndex ?? Math.max(0, this.groups.findIndex((g) => g.main));
    const entries = this.groups[gi]?.entries;
    if (!entries?.length) return;
    const at = entries.findIndex((e) => e.current);
    const next = entries[((at < 0 ? (by > 0 ? -1 : 0) : at) + by + entries.length) % entries.length];
    if (next && next.hash !== location.hash) location.hash = next.hash;
  }

  key(e) {
    if (!this.groups.length || e.metaKey || e.ctrlKey || e.altKey) return;
    const t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    if (e.key === "\\") { e.preventDefault(); this.toggle(); return; }
    if (e.key === "Escape" && this.phone.matches && this.drawerOpen) { e.preventDefault(); this.toggle(false); return; }
    if (e.key === "[" || e.key === "]") { e.preventDefault(); this.step(e.key === "]" ? 1 : -1); return; }
    if ((e.key === "ArrowDown" || e.key === "ArrowUp") && this.open && this.bar.contains(t)) {
      e.preventDefault();
      const gi = t.dataset?.group !== undefined ? Number(t.dataset.group) : null;
      this.step(e.key === "ArrowDown" ? 1 : -1, gi);
    }
  }
}

export const variants = new Variants();

// Pages that move within themselves (a run's version, a set's shot) change the address with history.replaceState,
// which says nothing; this says so, so the bar can follow.
export function onAddressChange(callback) {
  for (const name of ["replaceState", "pushState"]) {
    const original = history[name];
    if (original.forgeVariants) continue;
    const wrapped = function (...args) { const out = original.apply(this, args); window.dispatchEvent(new Event("forge:address")); return out; };
    wrapped.forgeVariants = true;
    history[name] = wrapped;
  }
  window.addEventListener("forge:address", callback);
}
