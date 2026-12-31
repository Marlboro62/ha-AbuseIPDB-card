/* Carte AbuseIPDB Radar : carte du monde autonome, sans tuiles ni CDN. */
(() => {
  const CARD_VERSION = "1.2.1";
  const CATS = {
    malveillante: ["Malveillantes", "var(--c-malveillante)"],
    suspecte: ["Suspectes", "var(--c-suspecte)"],
    signalee: ["Signalées", "var(--c-signalee)"],
    aucun: ["Non signalées", "var(--c-aucun)"],
    non_verifiee: ["Non vérifiées", "var(--c-non_verifiee)"],
  };
  // Contours simplifiés [lon, lat…], affichés en trame de points.
  const LAND = [
    [-168,66,-156,71,-141,70,-128,70,-115,68,-108,68,-95,69,-94,72,-85,69,-82,67,-87,64,-94,61,-93,58,-85,55,-82,53,-79,51,-79,55,-77,57,-78,62,-72,61,-65,58,-60,55,-56,52,-60,50,-66,50,-65,48,-61,46,-66,44,-70,43,-70,41,-74,40,-76,37,-76,35,-81,31,-80,26,-82,28,-84,30,-90,29,-94,29,-97,27,-98,22,-95,18,-91,19,-90,21,-87,21,-88,16,-83,15,-83,10,-79,9,-77,8,-80,7,-83,8,-87,12,-92,14,-96,16,-102,18,-106,21,-109,25,-113,31,-114,30,-110,23,-113,26,-117,33,-121,35,-124,40,-124,47,-128,51,-132,56,-139,60,-146,61,-152,59,-158,56,-164,54,-158,58,-162,60,-166,62,-161,64],
    [-125,72,-115,73,-105,73,-95,73,-82,73,-72,70,-62,66,-66,62,-74,65,-78,70,-90,70,-105,70,-117,70],
    [-95,77,-85,77,-76,79,-62,82,-75,83,-90,82,-100,79],
    [-55,60,-50,61,-43,60,-40,65,-32,68,-22,70,-19,75,-18,80,-30,83,-45,82,-60,82,-72,78,-60,76,-54,70,-53,66],
    [-85,22,-80,23,-75,20,-70,20,-68,18,-74,18,-78,20],
    [-77,8,-72,12,-62,11,-52,5,-50,0,-44,-3,-35,-6,-35,-9,-39,-13,-39,-18,-42,-23,-48,-26,-49,-29,-54,-34,-58,-35,-57,-38,-62,-39,-65,-43,-66,-47,-69,-51,-68,-55,-74,-53,-75,-47,-73,-40,-73,-34,-71,-28,-70,-19,-76,-14,-80,-6,-81,-3,-80,1],
    [-24,65,-18,66,-14,65,-19,63],
    [-10,52,-6,55,-6,52],
    [-6,50,-4,53,-5,56,-5,58,-2,58,-2,55,1,53,1,51],
    [-9,37,-9,43,-2,43,-1,46,-5,48,-1,49,2,51,5,53,8,54,8,57,11,57,12,54,18,55,21,57,24,59,30,60,23,60,21,62,25,65,22,66,17,62,18,60,16,56,13,56,11,59,7,58,5,60,6,63,13,67,20,70,28,71,40,67,34,66,41,64,44,68,54,68,62,69,69,73,75,72,82,73,90,75,104,78,113,74,127,73,140,72,155,71,170,70,180,69,180,65,177,62,170,60,163,58,162,55,157,51,156,57,163,61,155,59,143,59,136,55,141,52,140,48,135,43,130,42,127,39,129,36,126,34,125,38,121,39,118,39,122,37,119,35,122,31,120,26,115,23,110,21,107,20,109,15,109,11,105,9,101,13,99,10,103,5,104,1,101,3,98,8,98,14,97,17,94,16,91,22,87,21,82,16,80,13,78,8,74,14,72,20,69,22,66,25,57,27,51,30,48,30,52,24,56,25,59,22,55,17,45,13,42,17,39,21,35,28,36,36,30,36,27,38,28,41,35,42,41,41,37,45,39,47,34,45,31,46,28,43,26,40,23,36,20,40,19,42,14,45,13,44,18,40,16,38,12,42,9,44,4,43,0,40,-2,37,-6,36],
    [-6,35,10,37,11,34,20,31,25,32,33,31,37,22,39,16,43,12,51,12,48,5,41,-2,39,-7,41,-15,35,-21,35,-25,32,-29,26,-34,19,-34,15,-27,12,-18,14,-11,9,-1,9,4,4,6,-4,5,-8,4,-13,9,-17,14,-16,20,-13,27],
    [44,-16,50,-14,48,-24,44,-25],
    [130,31,132,34,136,34,141,36,142,40,145,43,142,45,140,42,137,37,132,35],
    [80,9,82,7,80,6],
    [120,18,122,18,124,13,126,8,125,6,122,8,120,14],
    [95,5,99,3,104,-3,106,-6,102,-4],
    [105,-7,114,-8,114,-9,107,-8],
    [109,1,113,3,117,7,119,5,116,-3,111,-3],
    [119,0,123,1,122,-5,120,-5],
    [131,-1,138,-2,145,-5,150,-10,144,-8,138,-8],
    [114,-22,122,-18,129,-15,132,-11,136,-12,136,-15,140,-17,142,-11,146,-19,150,-23,153,-28,150,-37,146,-39,140,-38,137,-34,131,-32,124,-33,118,-35,115,-34],
    [145,-41,148,-41,147,-43],
    [173,-35,178,-38,175,-41,173,-39],
    [173,-41,174,-42,170,-46,167,-46],
  ];
  const W = 720, H = 330, TOP = 80, BOT = -57;
  const X = (lon) => ((lon + 180) / 360) * W;
  const Y = (lat) => ((TOP - Math.max(BOT, Math.min(TOP, lat))) / (TOP - BOT)) * H;
  const inside = (x, y, p) => {
    let r = false;
    for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) {
      if (p[i + 1] > y !== p[j + 1] > y &&
          x < ((p[j] - p[i]) * (y - p[i + 1])) / (p[j + 1] - p[i + 1]) + p[i]) r = !r;
    }
    return r;
  };
  let dots = "";
  for (let lat = 79; lat > BOT; lat -= 2) {
    for (let lon = -179; lon < 180; lon += 2) {
      if (LAND.some((p) => inside(lon, lat, p))) {
        dots += `M${X(lon).toFixed(1)} ${Y(lat).toFixed(1)}h0`;
      }
    }
  }

  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, attrs = {}, text) => {
    const n = document.createElement(tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    return n;
  };
  const svg = (tag, attrs) => {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    return n;
  };
  // Home Assistant remplace Intl.DisplayNames et charge ses données françaises après
  // coup : on ne garde l'objet qu'une fois capable de traduire.
  let names = null;
  const namesReady = () => {
    if (names) return true;
    try {
      const n = new Intl.DisplayNames(["fr"], { type: "region" });
      if (n.of("US") !== "US") names = n;
    } catch (e) { /* pas encore prêt ou ancien navigateur */ }
    return !!names;
  };
  const country = (c) => {
    if (!c) return "Pays inconnu";
    try { return (namesReady() && names.of(c)) || c; } catch (e) { return c; }
  };
  const ago = (iso) => {
    const m = Math.max(0, Math.round((Date.now() - new Date(iso)) / 60000));
    return m < 1 ? "à l'instant" : m < 60 ? `${m} min` : m < 1440 ? `${Math.floor(m / 60)} h` : `${Math.floor(m / 1440)} j`;
  };

  // Centre approximatif des pays (AbuseIPDB ne fournit pas de position).
  const CENTER = {};
  ("AD42.5,1.5 AE24,54 AF33,65 AG17,-62 AL41,20 AM40,45 AO-12,18 AR-34,-64 AT47,14 AU-27,133 AZ40,47 " +
   "BA44,18 BB13,-59 BD24,90 BE51,4 BF13,-2 BG43,25 BH26,50 BI-3,30 BJ9,2 BN4,115 BO-17,-65 BR-10,-55 " +
   "BS24,-76 BT27,90 BW-22,24 BY53,28 BZ17,-88 CA56,-106 CD-3,23 CF7,21 CG-1,15 CH47,8 CI8,-5 CL-30,-71 " +
   "CM6,12 CN35,105 CO4,-72 CR10,-84 CU22,-80 CV16,-24 CY35,33 CZ50,15 DE51,9 DJ11,43 DK56,10 DM15,-61 " +
   "DO19,-70 DZ28,3 EC-2,-78 EE59,26 EG27,30 ER15,39 ES40,-4 ET8,38 FI64,26 FJ-18,178 FR46,2 GA-1,11 " +
   "GB54,-2 GE42,43 GF4,-53 GH8,-2 GI36,-5 GL72,-40 GM13,-16 GN11,-10 GP16,-61 GQ2,10 GR39,22 GT15,-90 " +
   "GW12,-15 GY5,-59 HK22,114 HN15,-86 HR45,15 HT19,-72 HU47,20 ID-5,120 IE53,-8 IL31,35 IN20,77 IQ33,44 " +
   "IR32,53 IS65,-18 IT43,12 JM18,-77 JO31,36 JP36,138 KE1,38 KG41,75 KH13,105 KM-12,44 KP40,127 KR37,127 " +
   "KW29,47 KZ48,68 LA18,105 LB34,36 LC14,-61 LI47,9.5 LK7,81 LR6,-9 LS-29,28 LT56,24 LU49.7,6 LV57,25 " +
   "LY25,17 MA32,-5 MC43.7,7.4 MD47,29 ME42,19 MG-20,47 MK41,22 ML17,-4 MM22,98 MN46,105 MO22,113 MQ14.6,-61 " +
   "MR20,-12 MT36,14 MU-20,57 MV3,73 MW-13,34 MX23,-102 MY2,112 MZ-18,35 NA-22,17 NC-21,165 NE16,8 NG10,8 " +
   "NI13,-85 NL52,5 NO62,10 NP28,84 NZ-41,174 OM21,57 PA9,-80 PE-10,-76 PF-17,-149 PG-6,147 PH13,122 PK30,70 " +
   "PL52,20 PR18,-66 PS32,35 PT39,-8 PY-23,-58 QA25,51 RE-21,55 RO46,25 RS44,21 RU56,60 RW-2,30 SA25,45 " +
   "SC-4,55 SD15,30 SE62,15 SG1.4,104 SI46,15 SK48,19 SL8,-11 SM44,12 SN14,-14 SO6,48 SR4,-56 SS7,30 SV14,-89 " +
   "SY35,38 SZ-26,31 TD15,19 TG8,1 TH15,100 TJ39,71 TL-9,126 TM40,60 TN34,9 TR39,35 TT11,-61 TW24,121 TZ-6,35 " +
   "UA49,32 UG1,32 US38,-97 UY-33,-56 UZ41,64 VE8,-66 VN16,108 YE15,48 YT-13,45 ZA-29,24 ZM-15,30 ZW-20,30")
    .split(" ").forEach((e) => { CENTER[e.slice(0, 2)] = e.slice(2).split(",").map(Number); });
  // Plusieurs adresses d'un même pays : petit décalage stable pour rester visibles.
  const place = (i) => {
    const c = CENTER[i.pays];
    if (!c) return null;
    let h = 0;
    for (const ch of i.ip) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
    const a = (h % 360) * Math.PI / 180, d = 4 + (h >>> 9) % 5;
    return [X(c[1]) + d * Math.cos(a), Y(c[0]) + d * Math.sin(a)];
  };

  const CSS = `
    :host{display:block}
    ha-card{display:block;padding:12px 14px;overflow:hidden;container-type:inline-size;background:var(--med-bg);color:var(--med-text);border:1px solid var(--med-line);border-radius:18px}
    ha-card.th-v2{--med-bg:#1a2434;--med-surface:#212d40;--med-line:#2f3d55;--med-text:#e7edf5;--med-muted:#8fa0b8;--med-blue:#1d93e3;--c-malveillante:#ee4a4a;--c-suspecte:#f5923e;--c-signalee:#f5c92e;--c-aucun:#5fcf8a;--c-non_verifiee:#8fa0b8}
    ha-card.th-v2.light{--med-bg:#ffffff;--med-surface:#f2f5f9;--med-line:#dbe2ec;--med-text:#1a2434;--med-muted:#5b6b82;--med-blue:#1673b8;--c-malveillante:#c62828;--c-suspecte:#b85c00;--c-signalee:#8a6d00;--c-aucun:#1d8a4b;--c-non_verifiee:#5b6b82;box-shadow:0 1px 3px rgba(26,36,52,.08)}
    ha-card.th-ha{--med-bg:var(--ha-card-background,var(--card-background-color,#fff));--med-surface:color-mix(in srgb,var(--primary-text-color,#000) 5%,transparent);--med-line:var(--divider-color,rgba(127,127,127,.25));--med-text:var(--primary-text-color,#1f2937);--med-muted:var(--secondary-text-color,#6b7280);--med-blue:var(--primary-color,#1d93e3);--c-malveillante:#ee4a4a;--c-suspecte:#f5923e;--c-signalee:#f5c92e;--c-aucun:#5fcf8a;--c-non_verifiee:#8b8d98;border-radius:var(--ha-card-border-radius,12px);border:var(--ha-card-border-width,1px) solid var(--ha-card-border-color,var(--divider-color,#e0e0e0))}
    ha-card.th-ha.light{--c-malveillante:#c62828;--c-suspecte:#b85c00;--c-signalee:#8a6d00;--c-aucun:#1d8a4b;--c-non_verifiee:#5b6b82}
    .head{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin-bottom:6px}
    .title{font-size:calc(16px * var(--fs,1));font-weight:600;flex:1;min-width:120px}
    .sum{font-size:calc(12px * var(--fs,1));color:var(--med-muted);font-variant-numeric:tabular-nums}
    svg{display:block;width:100%;height:auto;max-height:170px}
    .land{fill:none;stroke:var(--med-muted);stroke-opacity:.35;stroke-width:2.3;stroke-linecap:round}
    .arc{fill:none;stroke:var(--c);stroke-width:1.1;stroke-opacity:.45}
    .pt{cursor:pointer;fill:var(--c);stroke:var(--med-bg);stroke-width:1}
    .ring{fill:none;stroke:var(--c);stroke-width:1.5;animation:p 2.4s ease-out infinite;pointer-events:none}
    .home{fill:var(--med-blue);stroke:var(--med-bg);stroke-width:1.5}
    @keyframes p{from{r:3;opacity:.9}to{r:16;opacity:0}}
    @media(prefers-reduced-motion:reduce){.ring{animation:none;opacity:0}}
    form{font-size:calc(13px * var(--fs,1));display:flex;gap:6px;margin:8px 0}
    input{flex:1;min-width:0;font:inherit;color:inherit;background:var(--med-surface);border:1px solid var(--med-line);border-radius:8px;padding:5px 9px}
    .cats{display:grid;grid-template-columns:repeat(5,1fr);gap:5px;margin:8px 0}
    button{font:inherit;color:inherit;background:var(--med-surface);border:1px solid var(--med-line);border-radius:8px;padding:4px 7px;text-align:left;cursor:pointer;min-width:0}
    form button{padding:5px 12px;border-color:var(--med-blue)}
    button:disabled{opacity:.5;cursor:default}
    button[aria-pressed=true]{border-color:var(--c);background:color-mix(in srgb,var(--c) 16%,transparent)}
    button:focus-visible,input:focus-visible{outline:2px solid var(--med-blue)}
    .n{font-size:calc(16px * var(--fs,1));font-weight:600;font-variant-numeric:tabular-nums;display:flex;align-items:center;gap:6px}
    .l{font-size:calc(11px * var(--fs,1));color:var(--med-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
    .d{width:8px;height:8px;border-radius:50%;background:var(--c);flex:none}
    .row{display:grid;grid-template-columns:8px minmax(0,1fr) auto;gap:8px;align-items:center;padding:4px;border-top:1px solid var(--med-line);font-size:calc(12px * var(--fs,1))}
    .row.sel{background:color-mix(in srgb,var(--c) 14%,transparent)}
    .ip{font-family:ui-monospace,monospace;font-weight:600;overflow-wrap:anywhere}
    .s{color:var(--med-muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
    .r{text-align:right;color:var(--med-muted);white-space:nowrap}
    .sc{font-weight:600;color:var(--c)}
    .tog{display:flex;align-items:center;gap:8px;width:100%;font-size:calc(13px * var(--fs,1));margin:8px 0}
    .tog span:first-child{flex:1}
    .tog .act{color:var(--med-blue)}
    .tog svg{width:16px;height:16px;flex:none;fill:none;stroke:var(--med-blue);stroke-width:2}
    .tog[aria-expanded=true] svg{transform:rotate(180deg)}
    .msg{padding:10px 4px;text-align:center;color:var(--med-muted)}
    .err{font-size:calc(13px * var(--fs,1));color:var(--c-malveillante);min-height:0}
    .src{font-size:calc(11px * var(--fs,1));color:var(--med-muted);padding-top:6px;border-top:1px solid var(--med-line)}
    @container(max-width:400px){.cats{grid-template-columns:repeat(3,1fr)}}`;

  const DEFAULT = "sensor.abuseipdb_radar_adresses";
  const DEFAUTS = {
    entity: DEFAULT, title: "Réputation IP", theme: "v2", font_size: 100, max: 8,
    show_map: true, show_form: true, show_cats: true, show_list: true, list_open: false, show_footer: true,
  };
  const LABELS = {
    entity: "Capteur « Adresses » d'AbuseIPDB Radar",
    title: "Titre (par défaut : Réputation IP)",
    theme: "Couleurs de la carte",
    font_size: "Taille de la police (100 % = taille d'origine)",
    max: "Nombre d'adresses dans la liste",
    show_map: "Afficher la carte du monde",
    show_form: "Afficher le champ « Vérifier une adresse IP »",
    show_cats: "Afficher les tuiles des verdicts",
    show_list: "Afficher la liste des adresses",
    list_open: "Déplier la liste à l'ouverture (sinon, un bouton l'affiche)",
    show_footer: "Afficher le pied de carte (source des données)",
  };
  const themeClass = (theme, hass) => {
    const clair = hass && hass.themes && hass.themes.darkMode === false;
    return (theme === "ha" ? "th-ha" : "th-v2") + (clair && theme !== "v2" ? " light" : "");
  };

  class AbuseipdbRadarCard extends HTMLElement {
    setConfig(config) {
      this._c = { ...DEFAUTS, ...config };
      if (!["v2", "auto", "ha"].includes(this._c.theme)) this._c.theme = "v2";
      this._last = undefined;
      if (this._openCfg !== this._c.list_open) this._open = this._openCfg = this._c.list_open;
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
      if (this._hass) this._render();
    }
    set hass(hass) {
      this._hass = hass;
      const st = hass.states[this._c.entity];
      const look = themeClass(this._c.theme, hass);
      if (st === this._last && look === this._look && this._drawn) return;
      const changed = st !== this._last || !this._drawn;
      this._last = st;
      this._look = look;
      this._render();
      if (changed && st && this._admin()) this._load();
    }
    // Les adresses ne sont données qu'aux administrateurs ; les autres comptes voient les nombres.
    _admin() { return !!(this._hass.user && this._hass.user.is_admin); }
    async _load() {
      const n = this._asked = (this._asked || 0) + 1;
      try {
        const res = await this._hass.callWS({ type: "abuseipdb_radar/ips" });
        if (n !== this._asked) return;
        this._ips = res.ips;
        this._ipsErr = null;
      } catch (x) {
        if (n !== this._asked) return;
        this._ipsErr = (x && x.message) || "Liste des adresses indisponible.";
      }
      this._render();
    }
    getCardSize() { return this._open && this._c.show_list ? 9 : 6; }
    getGridOptions() { return { columns: 12, min_columns: 6 }; }
    static getStubConfig() { return { entity: DEFAULT }; }
    static getConfigForm() {
      return {
        schema: [
          { name: "entity", required: true, selector: { entity: { domain: "sensor", integration: "abuseipdb_radar" } } },
          { name: "title", selector: { text: {} } },
          { name: "theme", selector: { select: { mode: "dropdown", options: [
            { value: "v2", label: "Style MyElectricalData (bleu nuit)" },
            { value: "auto", label: "Style MyElectricalData, clair ou sombre selon Home Assistant" },
            { value: "ha", label: "Thème Home Assistant (clair ou sombre)" },
          ] } } },
          { name: "font_size", selector: { number: { min: 70, max: 150, step: 5, mode: "slider", unit_of_measurement: "%" } } },
          { name: "max", selector: { number: { min: 1, max: 30, step: 1, mode: "slider" } } },
          ...["show_map", "show_form", "show_cats", "show_list", "list_open", "show_footer"].map((name) => ({ name, selector: { boolean: {} } })),
        ],
        computeLabel: (x) => LABELS[x.name],
      };
    }

    _render() {
      this._drawn = true;
      if (!namesReady() && !this._wait && (this._tries = (this._tries || 0) + 1) <= 10) {
        this._wait = setTimeout(() => { this._wait = null; this._render(); }, 1000);
      }
      const st = this._last || this._hass.states[this._c.entity];
      // Le champ de saisie survit aux rafraîchissements, curseur compris.
      const typing = this._input && this.shadowRoot.activeElement === this._input;
      const fs = Math.min(150, Math.max(70, Number(this._c.font_size) || 100)) / 100;
      const card = el("ha-card", { class: themeClass(this._c.theme, this._hass), style: `--fs:${fs}` });
      const head = el("div", { class: "head" });
      head.append(el("div", { class: "title" }, this._c.title));
      card.append(head);
      if (!st || st.state === "unavailable" || st.state === "unknown") {
        card.append(el("div", { class: "msg" }, st ? "AbuseIPDB Radar n'est pas prêt." : `Capteur introuvable : ${this._c.entity}`));
        this.shadowRoot.replaceChildren(el("style", {}, CSS), card);
        return;
      }
      const a = st.attributes;
      const admin = this._admin();
      const all = ((admin && this._ips) || []).filter((i) => CATS[i.cat]);
      const list = this._f && this._c.show_cats ? all.filter((i) => i.cat === this._f) : all;
      head.append(el("div", { class: "sum" }, `${st.state} IP` + (a.bannies ? ` · ${a.bannies} bannie${a.bannies > 1 ? "s" : ""}` : "") + (a.quota != null ? ` · quota ${a.quota}` : "")));
      if (admin && this._c.show_map) card.append(this._map(list));
      if (admin && this._c.show_form) card.append(this._form());
      if (this._c.show_cats) card.append(this._cats(a.categories || {}));

      if (!admin) {
        card.append(el("div", { class: "msg" }, "Les adresses sont réservées aux administrateurs."));
        if (this._c.show_footer) card.append(el("div", { class: "src" }, "Données AbuseIPDB"));
        this.shadowRoot.replaceChildren(el("style", {}, CSS), card);
        return;
      }
      if (this._ipsErr) card.append(el("div", { class: "err", role: "alert" }, this._ipsErr));

      let rows = list.slice(0, this._c.max);
      const sel = list.find((i) => i.ip === this._sel);
      if (sel) rows = [sel, ...rows.filter((i) => i !== sel)].slice(0, Math.max(1, this._c.max));
      // Liste repliée : seule l'adresse choisie ou tout juste vérifiée reste visible.
      if (!this._open) rows = sel ? [sel] : [];
      const focused = this._tog && this.shadowRoot.activeElement === this._tog;
      if (this._c.show_list) {
        const filtered = this._f && this._c.show_cats;
        card.append(this._toggle(filtered ? `${CATS[this._f][0]} (${(a.categories || {})[this._f] || 0})` : `Adresses (${st.state})`));
        for (const i of rows) card.append(this._row(i));
      }
      if (this._c.show_list && this._open && !list.length && this._ips) card.append(el("div", { class: "msg" }, "Aucune adresse pour l'instant."));
      if (this._c.show_footer) card.append(el("div", { class: "src" }, "Données AbuseIPDB · position : centre du pays"));
      this.shadowRoot.replaceChildren(el("style", {}, CSS), card);
      if (typing && this._c.show_form) this._input.focus();
      if (focused && this._c.show_list) this._tog.focus();
    }

    _toggle(label) {
      const b = this._tog = el("button", { type: "button", class: "tog", "aria-expanded": String(!!this._open) });
      const icon = svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" });
      icon.append(svg("path", { d: "M6 9l6 6 6-6" }));
      b.append(el("span", {}, label), el("span", { class: "act" }, this._open ? "Masquer" : "Afficher"), icon);
      b.addEventListener("click", () => { this._open = !this._open; this._render(); });
      return b;
    }

    _form() {
      if (!this._box) {
        this._box = el("div");
        const form = el("form");
        this._input = el("input", { type: "text", placeholder: "Vérifier une adresse IP", "aria-label": "Adresse IP à vérifier", autocomplete: "off", maxlength: "45" });
        const send = el("button", { type: "submit" }, "Vérifier");
        const err = el("div", { class: "err", role: "alert" });
        form.append(this._input, send);
        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          const ip = this._input.value.trim();
          if (!ip || send.disabled) return;
          send.disabled = true;
          err.textContent = "";
          try {
            await this._hass.callService("abuseipdb_radar", "check_ip", { ip }, undefined, false);
            this._input.value = "";
            this._sel = ip;
            this._f = null;
            this._render();
          } catch (x) {
            err.textContent = (x && x.message) || "Vérification impossible.";
          }
          send.disabled = false;
        });
        this._box.append(form, err);
      }
      return this._box;
    }

    _map(list) {
      const m = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" });
      m.setAttribute("aria-label", `Carte de ${list.length} adresses`);
      m.append(svg("path", { class: "land", d: dots }));
      const cfg = this._hass.config || {};
      const hx = X(cfg.longitude ?? 2), hy = Y(cfg.latitude ?? 47);
      const placed = list.map((i) => [i, place(i)]).filter((p) => p[1]).reverse();
      for (const [i, [x, y]] of placed) {
        const lift = Math.min(70, Math.hypot(hx - x, hy - y) * 0.3);
        m.append(svg("path", { class: "arc", style: `--c:${CATS[i.cat][1]}`, d: `M${x} ${y}Q${(x + hx) / 2} ${Math.max(4, (y + hy) / 2 - lift)} ${hx} ${hy}` }));
      }
      for (const [i, [x, y]] of placed) {
        const color = CATS[i.cat][1];
        if (Date.now() - new Date(i.vu) < 3600e3 || i.ip === this._sel) {
          m.append(svg("circle", { class: "ring", cx: x, cy: y, r: 3, style: `--c:${color}` }));
        }
        const p = svg("circle", { class: "pt", cx: x, cy: y, style: `--c:${color}`, r: Math.min(9, 4 + Math.log2(1 + (i.tentatives || 0))) });
        const t = svg("title", {});
        t.textContent = `${i.ip} – ${country(i.pays)} – ${CATS[i.cat][0]}`;
        p.append(t);
        p.addEventListener("click", () => { this._sel = this._sel === i.ip ? null : i.ip; this._render(); });
        m.append(p);
      }
      m.append(svg("circle", { class: "home", cx: hx, cy: hy, r: 5 }));
      return m;
    }

    _cats(counts) {
      const box = el("div", { class: "cats" });
      for (const k in CATS) {
        const b = el("button", { type: "button", style: `--c:${CATS[k][1]}`, "aria-pressed": String(this._f === k) });
        const n = el("div", { class: "n" });
        n.append(el("span", { class: "d" }), el("span", {}, counts[k] || 0));
        b.append(n, el("div", { class: "l", title: CATS[k][0] }, CATS[k][0]));
        b.addEventListener("click", () => { this._f = this._f === k ? null : k; this._render(); });
        box.append(b);
      }
      return box;
    }

    _row(i) {
      const r = el("div", { class: "row" + (i.ip === this._sel ? " sel" : ""), style: `--c:${CATS[i.cat][1]}` });
      const mid = el("div", { style: "min-width:0" });
      const n = i.signalements || 0, t = i.tentatives || 0;
      const what = [i.banni ? "bannie par HA" + (i.banni_le ? ` le ${new Date(i.banni_le).toLocaleDateString("fr-FR")}` : "") : null,
        i.locale ? "adresse locale, jamais envoyée" : null, i.pays && country(i.pays), i.reseau, n ? `${n} signalement${n > 1 ? "s" : ""}` : null,
        t ? `${t} connexion${t > 1 ? "s" : ""} refusée${t > 1 ? "s" : ""}` : null,
        i.tor ? "Tor" : null, i.liste_blanche ? "liste blanche" : null, i.usage].filter(Boolean).join(" · ") || "Pas encore vérifiée";
      mid.append(el("div", { class: "ip" }, i.ip), el("div", { class: "s", title: what }, what));
      const right = el("div", { class: "r" });
      right.append(el("div", { class: "sc" }, i.score == null ? "?" : `${i.score} %`), el("div", {}, ago(i.vu)));
      r.append(el("span", { class: "d" }), mid, right);
      return r;
    }
  }
  if (!customElements.get("abuseipdb-radar-card")) customElements.define("abuseipdb-radar-card", AbuseipdbRadarCard);
  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === "abuseipdb-radar-card")) {
    window.customCards.push({ type: "abuseipdb-radar-card", name: "AbuseIPDB Radar",
      description: "Réputation des adresses IP sur une carte du monde", preview: true,
      documentationURL: "https://github.com/Marlboro62/ha-AbuseIPDB-card" });
  }
  console.info(`%c ABUSEIPDB-RADAR-CARD %c ${CARD_VERSION} © Marlboro62 `, "background:#e5484d;color:#fff;font-weight:700", "background:#1d93e3;color:#fff");
})();
