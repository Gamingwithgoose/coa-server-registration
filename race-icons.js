/* CoA character-create race icons (Interface\Icons\CoA_Race_*.blp extracted
   to race-icons/*.png). Overrides portrait() to use the exact icon the
   character-create screen shows (gender variant when the client has
   one, otherwise the base CoA icon; never a vanilla approximation). */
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
  "Arakkoa":{"male":"Race_Arakkoa_Male","female":"Race_Arakkoa_Female"},
  "Centaur":{"male":"CoA_RaceG_CENTAURALLIANCE_MALE","female":"CoA_RaceG_CENTAURALLIANCE_FEMALE"},
  "Darkfallen":{"male":"UI-CharacterCreate-DarkfallenMale","female":"UI-CharacterCreate-DarkfallenFemale"},
  "Drakkin":{"male":"ui-charactercreate-drakkinalliancemale","female":"ui-charactercreate-drakkinalliancefemale"},
  "Earthen":{"male":"UI-CharacterCreate-EarthenMale","female":"UI-CharacterCreate-EarthenFemale"},
  "Haranir":{"male":"UI-CharacterCreate-HaranirMale","female":"UI-CharacterCreate-HaranirFemale"},
  "Highmountain Tauren":{"male":"UI-CharacterCreate-HighmountainTaurenMale","female":"UI-CharacterCreate-HighmountainTaurenFemale"},
  "Sethrak":{"male":"UI-CharacterCreate-SethrakAllianceMale","female":"UI-CharacterCreate-SethrakAllianceFemale"},
  "Drakonid":{"male":"CoA_RaceG_DRAKONIDALLIANCE_MALE"},
  "Ethereal":{"male":"CoA_RaceG_ETHEREALALLIANCE_MALE","female":"CoA_RaceG_ETHEREALALLIANCE_FEMALE"},
  "Furbolg":{"male":"CoA_RaceG_FURBOLG_MALE"},
  "Kyrian":{"male":"CoA_RaceG_KYRIANALLIANCE_MALE","female":"CoA_RaceG_KYRIANALLIANCE_FEMALE"},
  "Mantid":{"male":"CoA_RaceG_MANTIDHORDE_MALE","female":"CoA_RaceG_MANTIDHORDE_FEMALE"},
  "Slime Giant":{"male":"CoA_RaceG_SLIMEGIANTHORDE_MALE","female":"CoA_RaceG_SLIMEGIANTHORDE_FEMALE"},
  "Sylvari":{"male":"CoA_RaceG_SYLVARIALLIANCE_MALE","female":"CoA_RaceG_SYLVARIALLIANCE_FEMALE"},
  "Venthyr":{"male":"CoA_RaceG_VENTHYRHORDE_MALE","female":"CoA_RaceG_VENTHYRHORDE_FEMALE"}
};
(function () {
  var origPortrait = window.portrait;
  if (typeof origPortrait !== "function") return;
  window.portrait = function (name, cls, race, gender) {
    var coa = COA_RACE_ICONS[race];
    if (!coa) return origPortrait(name, cls, race, gender);
    var g = (gender === "female") ? "female" : "male";
    var gendered = COA_RACE_GENDER_ICONS[race];
    if (gendered && gendered[g]) coa = gendered[g];
    /* Custom races always use the CoA character-create icon: the real
       gender variant when the client has one, otherwise the base CoA
       icon. Never a vanilla/retail approximation. */
    var primary = "race-icons/" + coa + ".png";
    var fallback = "race-icons/" + COA_RACE_ICONS[race] + ".png";
    var letter = String(name || "?").charAt(0).toUpperCase();
    return '<span class="portrait" style="background:#111;overflow:hidden;padding:0">' +
      '<img src="' + primary + '" alt="' +
      String(race || "").replace(/"/g, "") + '" loading="lazy" ' +
      'style="width:100%;height:100%;object-fit:cover;display:block" ' +
      'onerror="if(this.dataset.fb){this.parentNode.textContent=\'' + letter +
      '\'}else{this.dataset.fb=1;this.src=\'' + fallback + '\'}"></span>';
  };
})();
