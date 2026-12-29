/* CoA character-create race icons (Interface\Icons\CoA_Race_*.blp extracted
   to race-icons/*.png). Overrides portrait() to use the exact icon the
   character-create screen shows, falling back to the generic zamimg race
   icon, then the initial letter. */
var COA_RACE_ICONS = {
  "Alpha Goblin":"CoA_Race_AlphaGoblin","Alpha Worgen":"CoA_Race_AlphaWorgen",
  "Arakkoa":"Race_Arakkoa_Male","Banshee":"CoA_Race_Banshee",
  "Broken":"CoA_Race_Broken","Centaur":"CoA_Race_Centaur",
  "Dark Iron Dwarf":"CoA_Race_DarkIronDwarf","Darkfallen":"CoA_Race_Darkfallen",
  "Dracthyr":"CoA_Race_Dracthyr","Drakkari Troll":"CoA_Race_DrakkariTroll",
  "Drakkin":"ui-charactercreate-drakkinalliancemale",
  "Drakonid":"ui-charactercreate-drakonidalliancemale",
  "Dreadlord":"CoA_Race_Dreadlord","Earthen":"CoA_Race_Earthen",
  "Elune's Chosen":"CoA_Race_EluneChosen","Eredar":"CoA_Race_Eredar",
  "Ethereal":"CoA_Race_Ethereal","Faceless One":"CoA_Race_Faceless",
  "Fel Orc":"CoA_Race_FelOrc","Forest Troll":"CoA_Race_ForestTroll",
  "Forgotten":"CoA_Race_ThinHuman","Fungarian":"CoA_Race_Fungarian",
  "Furbolg":"CoA_Race_Furbolg","Gilgoblin":"CoA_Race_Unshackled",
  "Gnoll":"CoA_Race_Gnoll","Goblin":"CoA_Race_AlphaGoblin",
  "Grummle":"CoA_Race_Grummle","Haranir":"CoA_Race_Haranir",
  "Harpy":"CoA_Race_Harpy","High Elf":"CoA_Race_HighElf",
  "Highmountain Tauren":"CoA_Race_HighmountainTauren","Hozen":"CoA_Race_Hozen",
  "Ice Troll":"CoA_Race_IceTroll",
  "Illidari Blood Elf":"CoA_Race_IllidariBloodElf",
  "Illidari Night Elf":"CoA_Race_IllidariNightElf","Jinyu":"CoA_Race_Jinyu",
  "Kul Tiran":"CoA_Race_KulTiran","Kyrian":"CoA_Race_Kyrian",
  "Leper Troll":"CoA_Race_LeperTroll","Lich":"CoA_Race_Lich",
  "Lightforged Draenei":"CoA_Race_LightforgedDraenei",
  "Lost One":"CoA_Race_LostOne","Mag'har Orc":"CoA_Race_MagHarOrc",
  "Mantid":"CoA_Race_Mantid","Mechagnome":"CoA_Race_Mechagnome",
  "Mo'arg":"CoA_Race_Moarg","Mogu":"CoA_Race_Mogu","Murloc":"CoA_Race_Murloc",
  "Naga":"CoA_Race_Naga","Nerubian":"CoA_Race_Nerubian",
  "Nightborne":"CoA_Race_Nightborne","Northrend Skeleton":"CoA_Race_Skeleton",
  "Ogre":"CoA_Race_Ogre","Pandaren":"CoA_Race_Pandaren",
  "Qiraji":"CoA_Race_Qiraji","Quillboar":"CoA_Race_Quillboar",
  "Saberon":"CoA_Race_Saberon","Satyr":"CoA_Race_Satyr",
  "Sethrak":"CoA_Race_Sethrak","Skeleton":"CoA_Race_Skeleton",
  "Slime Giant":"CoA_Race_SlimeGiant","Sporeling":"CoA_Race_Sporeling",
  "Stormforged":"CoA_Race_Stormforged","Sureki":"CoA_Race_Sureki",
  "Sylvari":"CoA_Race_Sylvari","Taunka":"CoA_Race_Taunka",
  "Thin Human":"CoA_Race_ThinHuman","Titan":"CoA_Race_Titan",
  "Troglodyte":"CoA_Race_Troglodyte","Tuskarr":"CoA_Race_Tuskarr",
  "Two-Headed Ogre":"CoA_Race_Ogre","Undead Gnome":"CoA_Race_UndeadGnome",
  "Venthyr":"CoA_Race_Venthyr","Void Elf":"CoA_Race_VoidElf",
  "Vrykul":"CoA_Race_Vrykul","Vulpera":"CoA_Race_Vulpera",
  "Windshaper Skyborne":"CoA_Race_Skyborne",
  "High Order Skyborne":"CoA_Race_Skyborne","Worgen":"CoA_Race_Worgen",
  "Wretched":"CoA_Race_Wretched","Zandalari Troll":"CoA_Race_ZandalariTroll"
};
/* Gender variants that actually exist in the client (CoA_RaceG_*). */
var COA_RACE_GENDER_ICONS = {
  "Centaur":{"male":"CoA_RaceG_CENTAURALLIANCE_MALE","female":"CoA_RaceG_CENTAURALLIANCE_FEMALE"},
  "Drakonid":{"male":"CoA_RaceG_DRAKONIDALLIANCE_MALE"},
  "Ethereal":{"male":"CoA_RaceG_ETHEREALALLIANCE_MALE","female":"CoA_RaceG_ETHEREALALLIANCE_FEMALE"},
  "Furbolg":{"male":"CoA_RaceG_FURBOLG_MALE"},
  "Kyrian":{"male":"CoA_RaceG_KYRIANALLIANCE_MALE","female":"CoA_RaceG_KYRIANALLIANCE_FEMALE"},
  "Mantid":{"male":"CoA_RaceG_MANTIDHORDE_MALE","female":"CoA_RaceG_MANTIDHORDE_FEMALE"},
  "Slime Giant":{"male":"CoA_RaceG_SLIMEGIANTHORDE_MALE","female":"CoA_RaceG_SLIMEGIANTHORDE_FEMALE"},
  "Sylvari":{"male":"CoA_RaceG_SYLVARIALLIANCE_MALE","female":"CoA_RaceG_SYLVARIALLIANCE_FEMALE"},
  "Venthyr":{"male":"CoA_RaceG_VENTHYRHORDE_MALE","female":"CoA_RaceG_VENTHYRHORDE_FEMALE"}
};
/* Races whose single CoA icon reads male but which have a real female
   retail race icon (exact race or its parent race). Female characters
   of these use the female icon; other custom races keep the CoA icon
   rather than a wrong-race approximation (e.g. Sethrak != troll). */
var COA_FEMALE_RETAIL_ICON = {
  "Broken":1,"Dark Iron Dwarf":1,"Dracthyr":1,"High Elf":1,
  "Highmountain Tauren":1,"Illidari Blood Elf":1,"Illidari Night Elf":1,
  "Kul Tiran":1,"Lightforged Draenei":1,"Mag'har Orc":1,"Mechagnome":1,
  "Nightborne":1,"Pandaren":1,"Void Elf":1,"Vulpera":1,"Worgen":1,
  "Zandalari Troll":1
};
(function () {
  var origPortrait = window.portrait;
  if (typeof origPortrait !== "function") return;
  window.portrait = function (name, cls, race, gender) {
    var coa = COA_RACE_ICONS[race];
    if (!coa) return origPortrait(name, cls, race, gender);
    var zam = (typeof RACE_ICONS !== "undefined" && RACE_ICONS[race])
      ? "https://wow.zamimg.com/images/wow/icons/large/race_" + RACE_ICONS[race] +
        "_" + (gender === "female" ? "female" : "male") + ".jpg" : "";
    var g = (gender === "female") ? "female" : "male";
    var gendered = COA_RACE_GENDER_ICONS[race];
    if (gendered && gendered[g]) coa = gendered[g];
    var coaUrl = "race-icons/" + coa + ".png";
    var primary = coaUrl, fallback = zam;
    if (g === "female" && !gendered && COA_FEMALE_RETAIL_ICON[race] && zam) {
      primary = zam; fallback = coaUrl;
    }
    var letter = String(name || "?").charAt(0).toUpperCase();
    return '<span class="portrait" style="background:#111;overflow:hidden;padding:0">' +
      '<img src="' + primary + '" alt="' +
      String(race || "").replace(/"/g, "") + '" loading="lazy" ' +
      'style="width:100%;height:100%;object-fit:cover;display:block" ' +
      'onerror="if(this.dataset.fb){this.parentNode.textContent=\'' + letter +
      '\'}else{this.dataset.fb=1;this.src=\'' + fallback + '\'}"></span>';
  };
})();
