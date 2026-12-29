/* Shared site logic: status pill, realm selector, auth, page data. */
"use strict";
var API_BASE = "https://api.gamingwithgoose.com";
var _stub = {style:{},dataset:{},classList:{add:function(){},remove:function(){},toggle:function(){return false;},contains:function(){return false;}},
  addEventListener:function(){},setAttribute:function(){},getAttribute:function(){return null;},
  textContent:"",innerHTML:"",value:"",disabled:false,focus:function(){},reset:function(){},
  scrollIntoView:function(){},closest:function(){return null;}};
var $ = function (s) { return document.querySelector(s) || _stub; };
var $$ = function (s) { return Array.prototype.slice.call(document.querySelectorAll(s)); };

/* ---------- images (embedded once, assigned here) ---------- */
$$("[data-img]").forEach(function (img) { img.src = IMG[img.dataset.img] || ""; });

/* ---------- helpers ---------- */
function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c];
  });
}
var toastTimer;
function toast(msg) {
  var t = $("#toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () { t.classList.remove("show"); }, 3800);
}
function apiFetch(path, opts) {
  opts = opts || {};
  var ctrl = ("AbortController" in window) ? new AbortController() : null;
  var timer = ctrl ? setTimeout(function () { ctrl.abort(); }, 12000) : null;
  var headers = {};
  if (opts.body) headers["Content-Type"] = "application/json";
  var token = localStorage.getItem("descension_token");
  if (opts.auth && token) headers["Authorization"] = "Bearer " + token;
  return fetch(API_BASE + path, {
    method: opts.method || "GET",
    headers: headers,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
    signal: ctrl ? ctrl.signal : undefined
  }).then(function (r) {
    if (timer) clearTimeout(timer);
    return r.json().catch(function () { return {}; }).then(function (data) {
      data._status = r.status;
      return data;
    });
  }, function (err) {
    if (timer) clearTimeout(timer);
    throw err;
  });
}
var CLASS_COLORS = {"Death Knight": "#c41e3a", "Druid": "#ff7c0a", "Hunter": "#aad372",
  "Mage": "#3fc7eb", "Paladin": "#f48cba", "Priest": "#e8e8e8", "Rogue": "#c9a227",
  "Shaman": "#0070dd", "Warlock": "#8788ee", "Warrior": "#c69b6d"};
var RACE_ICONS = {"Human":"human","Orc":"orc","Dwarf":"dwarf","Night Elf":"nightelf",
  "Undead":"scourge","Tauren":"tauren","Gnome":"gnome","Troll":"troll","Goblin":"goblin",
  "Blood Elf":"bloodelf","Draenei":"draenei","Zandalari Troll":"zandalaritroll",
  "Worgen":"worgen","Kul Tiran":"kultiran","Vulpera":"vulpera","Pandaren":"pandaren",
  "Thin Human":"human","Fel Orc":"orc","Naga":"nightelf","Broken":"draenei",
  "Skeleton":"scourge","Vrykul":"human","Tuskarr":"tauren","Forest Troll":"troll",
  "Taunka":"tauren","Northrend Skeleton":"scourge","Ice Troll":"troll",
  "Drakkari Troll":"zandalaritroll","Leper Troll":"troll","Troglodyte":"dwarf",
  "High Elf":"bloodelf","Murloc":"goblin","Dark Iron Dwarf":"darkirondwarf",
  "Mag'har Orc":"magharorc","Void Elf":"voidelf","Lightforged Draenei":"lightforgeddraenei",
  "Nightborne":"nightborne","Highmountain Tauren":"highmountaintauren",
  "Mechagnome":"mechagnome","Illidari Blood Elf":"bloodelf","Illidari Night Elf":"nightelf",
  "Alpha Worgen":"worgen","Alpha Goblin":"goblin","Undead Gnome":"gnome","Ogre":"orc",
  "Dracthyr":"dracthyr","Eredar":"draenei","Harpy":"nightelf","Furbolg":"tauren",
  "Forgotten":"scourge","Sethrak":"troll","Gnoll":"worgen","Jinyu":"pandaren",
  "Arakkoa":"troll","Darkfallen":"bloodelf","Ethereal":"human","Haranir":"nightelf",
  "Earthen":"dwarf","Thin Human":"human","Gilgoblin":"goblin","Hozen":"pandaren",
  "Tortollan":"pandaren","Nerubian":"scourge","Lich":"scourge","Banshee":"scourge",
  "Dreadlord":"draenei","Kyrian":"human","Venthyr":"bloodelf","Centaur":"tauren",
  "Quillboar":"tauren","Mantid":"troll","Saberon":"worgen","Drakonid":"dracthyr",
  "Grummle":"pandaren","Mogu":"pandaren","Satyr":"nightelf","Lost One":"draenei",
  "Elune's Chosen":"nightelf","Mo'arg":"draenei","Titan":"human","Stormforged":"dwarf",
  "Windshaper Skyborne":"bloodelf","High Order Skyborne":"bloodelf","Sylvari":"nightelf",
  "Sporeling":"gnome","Slime Giant":"scourge","Faceless One":"scourge","Qiraji":"troll",
  "Sureki":"troll","Fungarian":"gnome","Snagtooth":"worgen","Wretched":"bloodelf",
  "Two-Headed Ogre":"orc","Drakkin":"dracthyr","Test Race":"human",
  "Human Cultist":"human"};
function portrait(name, cls, race, gender) {
  var c = CLASS_COLORS[cls] || "#5ec8e6";
  var icon = RACE_ICONS[race];
  if (icon) {
    var url = "https://wow.zamimg.com/images/wow/icons/large/race_" + icon +
      "_" + (gender === "female" ? "female" : "male") + ".jpg";
    return '<span class="portrait" style="background:#111;overflow:hidden;padding:0">' +
      '<img src="' + url + '" alt="' + esc(race || "") + '" loading="lazy" ' +
      'style="width:100%;height:100%;object-fit:cover;display:block" ' +
      'onerror="this.parentNode.textContent=\'' +
      esc(String(name || "?").charAt(0).toUpperCase()) + '\'"></span>';
  }
  return '<span class="portrait" style="background:linear-gradient(150deg,' + c + "," + c + '88)">' +
    esc(String(name || "?").charAt(0).toUpperCase()) + "</span>";
}
function badge(f) {
  if (f === "Alliance") return '<span class="badge ally">Alliance</span>';
  if (f === "Horde") return '<span class="badge horde">Horde</span>';
  return '<span class="badge">' + esc(f || "Unknown") + "</span>";
}
function num(v) { return v == null ? "—" : Number(v).toLocaleString(); }

/* ---------- realms ---------- */
var REALMS = {
  descension: {name: "Goose's Descension", type: "Custom classes"},
  digimon: {name: "Faction Free - Digimon", type: "Faction Free + Digimon partners"}
};
var currentRealm = "descension";
try {
  var savedRealm = localStorage.getItem("descension_realm");
  if (savedRealm && REALMS[savedRealm]) currentRealm = savedRealm;
} catch (e) {}
function realmName() { return REALMS[currentRealm].name; }
/* Old API ignores ?realm= and sends no realm tag: only trust an untagged
   payload for the default realm, so Digimon views degrade to unavailable. */
function realmMatches(d, requested) {
  if (d && d.realm) return d.realm === requested;
  if (d && d.realm_name) return d.realm_name === REALMS[requested].name;
  return requested === "descension";
}
function partnerOf(r) {
  if (!r) return null;
  var p = r.partner;
  if (p && typeof p === "object") {
    return {
      entry: p.entry != null ? p.entry
        : (p.partner_entry != null ? p.partner_entry : p.current_entry),
      name: p.name || p.species || "",
      level: p.level != null ? p.level : p.digimon_level,
      icon: p.icon || ""
    };
  }
  var e = r.partner_entry != null ? r.partner_entry : r.current_entry;
  if (e == null && !r.partner_name) return null;
  return {entry: e, name: r.partner_name || "",
          level: r.partner_level != null ? r.partner_level : r.digimon_level,
          icon: r.partner_icon || ""};
}
function partnerChip(r, force) {
  if (!force && currentRealm !== "digimon") return "";
  var p = partnerOf(r);
  if (!p || (!p.entry && !p.name)) return "";
  var name = p.name || "Partner";
  var initial = String(name).charAt(0).toUpperCase();
  if (!/[A-Z0-9]/.test(initial)) initial = "?";
  var entry = parseInt(p.entry, 10), url = "";
  if (entry > 0) url = API_BASE + "/partner-icon/" + entry + ".png";
  else if (p.icon)
    url = /^https?:\/\//.test(p.icon) ? p.icon
      : (p.icon.charAt(0) === "/" ? API_BASE + p.icon : p.icon);
  var icon = url
    ? '<span class="partner-icon"><img src="' + esc(url) + '" alt="' + esc(name) +
      '" loading="lazy" onerror="this.parentNode.textContent=\'' + initial + '\'"></span>'
    : '<span class="partner-icon">' + initial + "</span>";
  var lvl = (p.level != null && p.level !== "") ? " · Lv " + esc(p.level) : "";
  return '<span class="partner-chip" title="Partner: ' + esc(name) + '">' + icon +
    '<span class="partner-name">' + esc(name) + lvl + "</span></span>";
}
function applyRealmUI() {
  $$(".realm-seg button").forEach(function (b) {
    var on = b.dataset.realm === currentRealm;
    b.classList.toggle("on", on);
    b.setAttribute("aria-pressed", on ? "true" : "false");
  });
  var digi = currentRealm === "digimon";
  $("#factionPanel").style.display = digi ? "none" : "";
  $("#statusDetailGrid").classList.toggle("solo", digi);
  $("#lbPartnerTab").style.display = digi ? "" : "none";
  $("#factionSeg").style.display = digi ? "none" : "";
  if (digi && factionFilter !== "all") {
    factionFilter = "all";
    $$("#factionSeg button").forEach(function (x) {
      x.classList.toggle("on", x.dataset.f === "all");
    });
  }
  ["partnerTamersLabel", "partnerTamers", "topPartnerLabel", "topPartnerLevel"]
    .forEach(function (id) {
      var el=document.getElementById(id); if(el) el.style.display = digi ? "" : "none";
    });
  $("#realmDetailName").textContent = realmName();
  $("#realmDetailType").textContent = REALMS[currentRealm].type;
  document.body.classList.toggle("realm-digimon", digi);
}
function setRealm(key) {
  if (!REALMS[key] || key === currentRealm) { applyRealmUI(); return; }
  currentRealm = key;
  try { localStorage.setItem("descension_realm", key); } catch (e) {}
  if (key !== "digimon" && currentLB === "partner") {
    currentLB = "level";
    $$("#lbSeg button").forEach(function (x) {
      x.classList.toggle("on", x.dataset.lb === "level");
    });
  }
  applyRealmUI();
  $("#statusPillText").textContent = "Checking " + realmName() + "…";
  $("#heroKickerText").textContent = "Checking " + realmName() + " status…";
  $("#playerCount").textContent = "Loading…";
  $("#playerRows").innerHTML = '<div class="empty">Loading online players…</div>';
  loadStatus();
  if (document.querySelector("#playerRows")) loadOnline();
  if (document.querySelector("#lbRows")) loadLB(currentLB);
}
$$(".realm-seg").forEach(function (seg) {
  seg.addEventListener("click", function (e) {
    var b = e.target.closest("button");
    if (b) setRealm(b.dataset.realm);
  });
});

/* ---------- server status ---------- */
function renderStatus(d) {
  var online = !!(d && d.online);
  var players = d && d.players_online != null ? d.players_online : null;
  $("#statusPill").classList.toggle("offline", !online);
  $("#statusPillText").textContent = realmName() + (online
    ? " · Online" + (players != null ? " · " + players + " playing" : "")
    : " · Offline");
  $("#heroKickerText").textContent = online
    ? (realmName() + " online" + (players != null
        ? " — " + players + " heroes in Azeroth now" : ""))
    : realmName() + " is offline right now — check back soon";
  $("#hsOnline").textContent = num(players);
  $("#hsAccounts").textContent = num(d && d.accounts);
  $("#hsChars").textContent = num(d && d.characters);
  $("#hsRealm").textContent = online ? "Online" : "Offline";
  $("#stRealm").innerHTML = (online
    ? '<span class="online-dot">●</span> ' : '<span class="offline-dot">●</span> ') + esc(realmName());
  $("#stRealmNote").textContent = online
    ? "Online — accepting logins."
    : "Offline — the worldserver isn't answering right now.";
  $("#stOnline").textContent = num(players);
  $("#stAccounts").textContent = num(d && d.accounts);
  $("#stChars").textContent = num(d && d.characters);
  $("#partnerTamers").textContent = num(d && d.partner_tamers);
  $("#topPartnerLevel").textContent = num(d && d.top_partner_level);
  var a = d && d.alliance_online, h = d && d.horde_online;
  if (a != null && h != null && (a + h) > 0) {
    var pct = Math.round(a / (a + h) * 100);
    $("#factionA").style.width = pct + "%";
    $("#factionH").style.width = (100 - pct) + "%";
    $("#factionA").textContent = "Alliance · " + a;
    $("#factionH").textContent = "Horde · " + h;
    $("#factionNote").textContent = "Online right now, by faction.";
  } else {
    $("#factionA").textContent = "Alliance · —";
    $("#factionH").textContent = "Horde · —";
    $("#factionNote").textContent = online
      ? "Nobody online yet — be the first." : "Faction balance unavailable while offline.";
  }
}
function loadStatus() {
  var requested = currentRealm;
  apiFetch("/status?realm=" + encodeURIComponent(requested)).then(function (d) {
    if (requested !== currentRealm) return;
    if (!d || d._status >= 400 || !realmMatches(d, requested))
      throw new Error("status unavailable");
    renderStatus(d);
  }).catch(function () {
    if (requested !== currentRealm) return;
    renderStatus(null);
    $("#statusPillText").textContent = realmName() + " · Status unavailable";
    $("#heroKickerText").textContent = realmName() + " status unavailable";
    $("#hsRealm").textContent = "—";
    $("#stRealmNote").textContent = "Couldn't reach the status service for this realm.";
  });
}

/* ---------- online players ---------- */
var PLAYERS = [], playersAvailable = false, factionFilter = "all";
function renderPlayers() {
  var q = $("#playerSearch").value.trim().toLowerCase();
  if (!playersAvailable) {
    $("#playerCount").textContent = "";
    $("#playerRows").innerHTML =
      '<div class="empty">Online list for ' + esc(realmName()) +
      ' unavailable right now — the realm may be offline or restarting.</div>';
    return;
  }
  var list = PLAYERS.filter(function (p) {
    if (factionFilter !== "all" && p.faction !== factionFilter) return false;
    if (!q) return true;
    var partner = partnerOf(p);
    return (p.name + " " + p.class + " " + p.zone + " " + (p.guild || "") +
            " " + (partner ? partner.name : ""))
      .toLowerCase().indexOf(q) > -1;
  });
  $("#playerCount").textContent = PLAYERS.length === 0
    ? "Nobody online on " + realmName() + " right now."
    : "Showing " + list.length + " of " + PLAYERS.length +
      " online on " + realmName();
  var html = '<div class="row head"><span>Character</span><span>Level</span><span>Zone</span><span>Guild</span><span style="text-align:right">Faction</span></div>';
  if (!list.length) html += '<div class="empty">No heroes match that search. Try another name or zone.</div>';
  list.forEach(function (p) {
    var chip = partnerChip(p);
    html += '<div class="row"><span class="who">' + portrait(p.name, p.class, p.race, p.gender) +
      '<span><span class="name">' + esc(p.name) + '</span><br><span class="cls" style="color:' +
      (CLASS_COLORS[p.class] || "#aaa") + '">' + esc(p.class) + " · " + esc(p.race) + "</span>" +
      (chip ? "<br>" + chip : "") + "</span></span>" +
      '<span class="lvl">' + esc(p.level) + '</span><span class="zone">' + esc(p.zone) +
      '</span><span class="guild">' + (p.guild ? "&lt;" + esc(p.guild) + "&gt;" : "—") +
      "</span>" + badge(p.faction) + "</div>";
  });
  $("#playerRows").innerHTML = html;
}
function loadOnline() {
  var requested = currentRealm;
  apiFetch("/online?realm=" + encodeURIComponent(requested)).then(function (d) {
    if (requested !== currentRealm) return;
    playersAvailable = !!(d && d.available) && realmMatches(d, requested);
    PLAYERS = playersAvailable ? (d.players || []) : [];
    renderPlayers();
  }).catch(function () {
    if (requested !== currentRealm) return;
    playersAvailable = false; PLAYERS = []; renderPlayers();
  });
}

$("#playerSearch").addEventListener("input", renderPlayers);
$("#factionSeg").addEventListener("click", function (e) {
  var b = e.target.closest("button"); if (!b) return;
  $$("#factionSeg button").forEach(function (x) { x.classList.toggle("on", x === b); });
  factionFilter = b.dataset.f; renderPlayers();
});

/* ---------- leaderboards ---------- */
var LB_UNITS = {level: "Level", honor: "Honor kills", arena: "Arena rating",
                gold: "Gold", partner: "Partner level"};
var currentLB = "level";
function renderLB(kind, d) {
  var unit = (d && d.unit) || LB_UNITS[kind];
  var rows = (d && d.rows) || [];
  if (!d || !d.available) {
    $("#podium").innerHTML = "";
    $("#lbRows").innerHTML =
      '<div class="empty">Leaderboard for ' + esc(realmName()) +
      ' unavailable right now — the realm may be offline or restarting.</div>';
    return;
  }
  if (!rows.length) {
    $("#podium").innerHTML = "";
    $("#lbRows").innerHTML = '<div class="empty">No standings yet — be the first name here.</div>';
    return;
  }
  function rowValue(r) {
    if (r.value != null) return r.value;
    var p = partnerOf(r);
    return p && p.level != null ? p.level : 0;
  }
  function fmt(v) { return kind === "gold" ? Number(v).toLocaleString() + "g"
                                            : Number(v).toLocaleString(); }
  var pod = "", rest = "";
  rows.slice(0, 3).forEach(function (r, i) {
    var chip = partnerChip(r);
    pod += '<div class="panel pod"><div class="rank">' + ["I", "II", "III"][i] + "</div>" +
      portrait(r.name, r.class, r.race, r.gender) + "<h3>" + esc(r.name) + '</h3><div class="cls" style="color:' +
      (CLASS_COLORS[r.class] || "#aaa") + '">' + esc(r.class) + "</div>" +
      (chip ? "<div>" + chip + "</div>" : "") +
      '<div style="margin-top:8px">' + badge(r.faction) + "</div>" +
      '<div class="score">' + fmt(rowValue(r)) + "<small>" + esc(unit) + "</small></div></div>";
  });
  rows.slice(3).forEach(function (r, i) {
    var chip = partnerChip(r);
    rest += '<div class="row lb-row"><span class="pos">' + (i + 4) + "</span>" +
      '<span class="who">' + portrait(r.name, r.class, r.race, r.gender) +
      '<span><span class="name">' + esc(r.name) + '</span><br><span class="cls" style="color:' +
      (CLASS_COLORS[r.class] || "#aaa") + '">' + esc(r.class) + "</span>" +
      (chip ? "<br>" + chip : "") + "</span></span>" +
      '<span class="guild">' + badge(r.faction) + '</span><span class="val">' +
      fmt(rowValue(r)) + "</span></div>";
  });
  $("#podium").innerHTML = pod;
  $("#lbRows").innerHTML = rest ||
    '<div class="empty">Only the podium is filled so far.</div>';
}
function loadLB(kind) {
  if (kind === "partner" && currentRealm !== "digimon") kind = "level";
  currentLB = kind;
  var requested = currentRealm;
  $("#podium").innerHTML = "";
  $("#lbRows").innerHTML = '<div class="empty">Loading leaderboard…</div>';
  apiFetch("/leaderboard?type=" + encodeURIComponent(kind) +
           "&realm=" + encodeURIComponent(requested))
    .then(function (d) {
      if (requested !== currentRealm || kind !== currentLB) return;
      renderLB(kind, realmMatches(d, requested) ? d : null);
    })
    .catch(function () {
      if (requested !== currentRealm || kind !== currentLB) return;
      renderLB(kind, null);
    });
}

$("#lbSeg").addEventListener("click", function (e) {
  var b = e.target.closest("button"); if (!b) return;
  $$("#lbSeg button").forEach(function (x) { x.classList.toggle("on", x === b); });
  loadLB(b.dataset.lb);
});

/* ---------- wallpaper picker ---------- */
var wallIdx = 0, wallTimer;
function setWall(i) {
  wallIdx = i;
  $$("#heroBg img").forEach(function (img, j) { img.classList.toggle("on", j === i); });
  $$(".wall-thumb").forEach(function (t, j) { t.classList.toggle("on", j === i); });
}
function wallAuto() {
  clearInterval(wallTimer);
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  wallTimer = setInterval(function () { setWall((wallIdx + 1) % 4); }, 7000);
}
$("#wallPicker").addEventListener("click", function (e) {
  var b = e.target.closest(".wall-thumb"); if (!b) return;
  setWall(+b.dataset.wall); wallAuto();
});
wallAuto();

/* ---------- accent toggle (Frostbound default) ---------- */
$("#themeBtn").addEventListener("click", function () {
  var frost = document.body.classList.toggle("frost");
  this.textContent = frost ? "❄ Frostbound" : "◆ Classic Gold";
  toast(frost ? "Accent: Frostbound." : "Accent: Classic Gold.");
});

/* ---------- copy / misc ---------- */
$$("[data-copy]").forEach(function (b) {
  b.addEventListener("click", function () {
    var text = b.dataset.copy;
    function done() {
      b.textContent = "Copied ✓";
      setTimeout(function () { b.textContent = "Copy"; }, 1800);
      toast("Realmlist copied — paste it into realmlist.wtf");
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, function () { toast(text); });
    } else toast(text);
  });
});
$$("[data-soon]").forEach(function (b) {
  b.addEventListener("click", function () {
    toast(b.dataset.soon + " is coming soon.");
  });
});
$("#burger").addEventListener("click", function () {
  $("#navLinks").classList.toggle("open");
});
$$("#navLinks a").forEach(function (a) {
  a.addEventListener("click", function () { $("#navLinks").classList.remove("open"); });
});

/* ---------- auth ---------- */
var mode = "login";
function setMode(m) {
  mode = m;
  $("#tabLogin").classList.toggle("on", m === "login");
  $("#tabRegister").classList.toggle("on", m === "register");
  $("#emailField").style.display = m === "register" ? "" : "none";
  $("#confirmField").style.display = m === "register" ? "" : "none";
  $("#userHint").style.display = m === "register" ? "" : "none";
  $("#authSubmit").textContent = m === "register" ? "Create Account" : "Log In";
  $("#fPass").autocomplete = m === "register" ? "new-password" : "current-password";
  $("#formErr").style.display = "none";
}
function openAuth(m) {
  setMode(m); $("#authOverlay").classList.add("open");
  setTimeout(function () { $("#fUser").focus(); }, 60);
}
function closeAuth() { $("#authOverlay").classList.remove("open"); }
$$("[data-auth]").forEach(function (b) {
  b.addEventListener("click", function () { openAuth(b.dataset.auth); });
});
$("#tabLogin").addEventListener("click", function () { setMode("login"); });
$("#tabRegister").addEventListener("click", function () { setMode("register"); });
$("#modalClose").addEventListener("click", closeAuth);
$("#authOverlay").addEventListener("click", function (e) {
  if (e.target === this) closeAuth();
});
document.addEventListener("keydown", function (e) {
  if (e.key === "Escape") closeAuth();
});

function setLoggedIn(username) {
  document.body.classList.add("logged-in");
  $("#chipName").textContent = username;
  $("#avatarLetter").textContent = username.charAt(0).toUpperCase();
  $("#dashName").textContent = username;
  if (document.querySelector("#charGrid")) loadCharacters();
}
function setLoggedOut() {
  document.body.classList.remove("logged-in");
  localStorage.removeItem("descension_token");
  localStorage.removeItem("descension_user");
}
function fmtPlayed(sec) {
  sec = Number(sec) || 0;
  var d = Math.floor(sec / 86400), h = Math.floor(sec % 86400 / 3600);
  if (d > 0) return d + "d " + h + "h";
  var m = Math.floor(sec % 3600 / 60);
  return h > 0 ? h + "h " + m + "m" : m + "m";
}
function charCard(c) {
  var seen = c.online ? "Online now"
    : (c.logout_time ? "Last seen " + new Date(c.logout_time * 1000).toLocaleDateString()
                     : "Not played yet");
  var chip = partnerChip(c, c.realm === "digimon" || !!partnerOf(c));
  return '<div class="panel char-card"><div class="top">' + portrait(c.name, c.class, c.race, c.gender) +
    "<div><h3>" + esc(c.name) + '</h3><div class="meta">Level ' + esc(c.level) +
    ' · <span style="color:' + (CLASS_COLORS[c.class] || "#aaa") + '">' + esc(c.class) +
    "</span> · " + esc(c.race) + " · " + esc(c.faction) + "</div>" +
    '<div class="meta">' + esc(c.zone) + " — " + esc(seen) + "</div>" +
    (chip ? "<div>" + chip + "</div>" : "") + "</div></div>" +
    '<div class="stats"><div><b>' + esc(c.level) + "</b><span>Level</span></div>" +
    "<div><b>" + Number(c.gold).toLocaleString() + "g</b><span>Gold</span></div>" +
    "<div><b>" + fmtPlayed(c.played_seconds) + "</b><span>Played</span></div></div></div>";
}
function loadCharacters() {
  $("#charGrid").innerHTML = '<div class="empty">Loading characters…</div>';
  apiFetch("/account/characters", {auth: true}).then(function (d) {
    if (d._status === 401) {
      setLoggedOut();
      toast("Session expired — log in again.");
      return;
    }
    if (!d.ok) {
      $("#charGrid").innerHTML = '<div class="empty">' +
        esc(d.message || "Character list unavailable right now.") + "</div>";
      return;
    }
    var chars = d.characters || [];
    if (!chars.length) {
      $("#charGrid").innerHTML =
        '<div class="empty realm-group-empty">No characters yet on either realm — log into the game and roll your first hero.</div>';
      return;
    }
    var tagged = chars.some(function (c) { return !!c.realm; });
    var groups = [
      {key: "descension", name: REALMS.descension.name, chars: []},
      {key: "digimon", name: REALMS.digimon.name, chars: []}
    ];
    chars.forEach(function (c) {
      var key = c.realm || "descension", group = null;
      groups.forEach(function (g) { if (g.key === key) group = g; });
      if (!group) {
        group = {key: key, name: c.realm_name || key, chars: []};
        groups.push(group);
      }
      group.chars.push(c);
    });
    var html = "";
    groups.forEach(function (g) {
      if (!tagged && g.key !== "descension") return;
      html += '<h3 class="realm-group-title">' + esc(g.name) + " <span>· " +
        g.chars.length + (g.chars.length === 1 ? " character" : " characters") +
        "</span></h3>";
      html += g.chars.length
        ? g.chars.map(charCard).join("")
        : '<div class="empty realm-group-empty">No characters on this realm yet.</div>';
    });
    $("#charGrid").innerHTML = html;
  }).catch(function () {
    $("#charGrid").innerHTML =
      '<div class="empty">Couldn\'t reach the server for your character list.</div>';
  });
}

$("#authForm").addEventListener("submit", function (e) {
  e.preventDefault();
  var user = $("#fUser").value.trim(), pass = $("#fPass").value, err = $("#formErr");
  var btn = $("#authSubmit");
  function fail(msg) { err.textContent = msg; err.style.display = "block"; }
  if (!/^[A-Za-z0-9_]{3,16}$/.test(user))
    return fail("Username must be 3-16 letters, numbers or underscores.");
  if (mode === "register") {
    if (pass.length < 6 || pass.length > 32 || /\s/.test(pass))
      return fail("Password must be 6-32 characters, no spaces.");
    if (pass !== $("#fConfirm").value) return fail("Passwords don't match.");
  } else if (!pass) return fail("Enter your password.");
  err.style.display = "none";
  btn.disabled = true;
  btn.textContent = mode === "register" ? "Creating account…" : "Logging in…";
  var body = {username: user, password: pass};
  if (mode === "register") {
    body.email = $("#fEmail").value.trim();
    body.website = document.querySelector('#authForm [name="website"]').value;
  }
  apiFetch(mode === "register" ? "/register" : "/login",
           {method: "POST", body: body})
    .then(function (d) {
      if (!d.ok) { fail(d.message || "Something went wrong. Try again."); return; }
      if (mode === "register") {
        toast("Account created — welcome to Descension, " + user + "! Now log in.");
        setMode("login");
        $("#fPass").value = "";
        return;
      }
      localStorage.setItem("descension_token", d.token);
      localStorage.setItem("descension_user", d.username);
      setLoggedIn(d.username);
      closeAuth();
      toast("Welcome back, " + d.username + "!");
      if (document.body.classList.contains("page-account")) { document.getElementById("account").scrollIntoView({behavior: "smooth"}); } else { location.href = "account.html"; }
    })
    .catch(function () {
      fail("Could not reach the server. It may be offline — try again shortly.");
    })
    .then(function () {
      btn.disabled = false;
      btn.textContent = mode === "register" ? "Create Account" : "Log In";
    });
});
$("#logoutBtn").addEventListener("click", function () {
  setLoggedOut();
  toast("Logged out.");
});

/* ---------- change password ---------- */
$("#pwTool").addEventListener("click", function () {
  var p = $("#pwPanel");
  p.style.display = p.style.display === "none" ? "" : "none";
  if (p.style.display === "") $("#pwCurrent").focus();
});
$("#pwForm").addEventListener("submit", function (e) {
  e.preventDefault();
  var err = $("#pwErr"), btn = $("#pwSubmit");
  function fail(msg) { err.textContent = msg; err.style.display = "block"; }
  var current = $("#pwCurrent").value, next = $("#pwNew").value;
  if (next.length < 6 || next.length > 32 || /\s/.test(next))
    return fail("New password must be 6-32 characters, no spaces.");
  if (next !== $("#pwConfirm").value) return fail("New passwords don't match.");
  err.style.display = "none";
  btn.disabled = true; btn.textContent = "Changing…";
  apiFetch("/account/password",
           {method: "POST", auth: true, body: {current: current, new: next}})
    .then(function (d) {
      if (!d.ok) { fail(d.message || "Password change failed."); return; }
      toast(d.message || "Password changed.");
      $("#pwForm").reset();
      $("#pwPanel").style.display = "none";
    })
    .catch(function () { fail("Could not reach the server. Try again shortly."); })
    .then(function () { btn.disabled = false; btn.textContent = "Change Password"; });
});

/* ---------- boot ---------- */
applyRealmUI();
loadStatus();
if (document.querySelector("#playerRows")) loadOnline();
if (document.querySelector("#lbRows")) loadLB(currentLB);
setInterval(loadStatus, 60000);
if (document.querySelector("#playerRows")) setInterval(loadOnline, 60000);
var savedUser = localStorage.getItem("descension_user");
if (savedUser && localStorage.getItem("descension_token")) setLoggedIn(savedUser);

