#pragma once
namespace ValorText {
static const char16_t* valor(unsigned lang) {
    static const char16_t* const t[] = {u"Valor Charge Blade", u"Volto-hache Vaillance", u"Hacha cargada Valor", u"Mut-Energieklinge", u"Lama caricata Valore"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* charge(unsigned lang) {
    static const char16_t* const t[] = {u"MHXX Charged Slash Glow", u"Lueur de charge (MHXX)", u"Destello de carga (MHXX)", u"Leuchten beim Aufladen (MHXX)", u"Bagliore di carica (MHXX)"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* arts(unsigned lang) {
    static const char16_t* const t[] = {u"Hunter Arts", u"Arts de chasse", u"Artes de caza", u"Jagdk\u00fcnste", u"Arti di caccia"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* spin(unsigned lang) {
    static const char16_t* const t[] = {u"Shield Spin Effect", u"Rotation du bouclier", u"Giro del escudo", u"Schildrotation", u"Rotazione dello scudo"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* phial(unsigned lang) {
    static const char16_t* const t[] = {u"MHXX Phial Discharge Trails", u"Tra\u00een\u00e9e des fioles (MHXX)", u"Estela de los viales (MHXX)", u"Leuchtspur der Phiolen (MHXX)", u"Scia delle fiale (MHXX)"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* hybrid(unsigned lang) {
    static const char16_t* const t[] = {u"Valor + 4U Hybrid Mode", u"Mode hybride Vaillance + 4U", u"Modo h\u00edbrido Valor + 4U", u"Hybridmodus (Mut + 4U)", u"Modalit\u00e0 ibrida Valore + 4U"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* effects(unsigned lang) {
    static const char16_t* const t[] = {u"Charge Blade Effects", u"Effets de la volto-hache", u"Efectos del hacha cargada", u"Energieklingeneffekte", u"Effetti della lama caricata"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* show(unsigned lang) {
    static const char16_t* const t[] = {u"Show numbers", u"Afficher", u"Mostrar", u"Anzeigen", u"Mostra"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* size(unsigned lang) {
    static const char16_t* const t[] = {u"Font size", u"Taille", u"Tama\u00f1o", u"Gr\u00f6\u00dfe", u"Dimensione"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* bold(unsigned lang) {
    static const char16_t* const t[] = {u"Font weight", u"\u00c9paisseur", u"Grosor", u"Schriftst\u00e4rke", u"Spessore"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* remove(unsigned lang) {
    static const char16_t* const t[] = {u"Remove", u"Retirer", u"Quitar", u"Entfernen", u"Rimuovi"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* evade(unsigned lang) {
    static const char16_t* const t[] = {u"Absolute Evasion", u"Esquive absolue", u"Evasi\u00f3n absoluta", u"Absolut ausweichen", u"Schivata assoluta"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* ready(unsigned lang) {
    static const char16_t* const t[] = {u"Absolute Readiness", u"Esquive pr\u00e9par\u00e9e", u"Evasi\u00f3n preparada", u"Bereitschaft", u"Prontezza assoluta"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* saw(unsigned lang) {
    static const char16_t* const t[] = {u"Ripper Shield III", u"Bouclier-scie III", u"Escudo sierra III", u"S\u00e4geschild III", u"Scudo sega III"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* up(unsigned lang) {
    static const char16_t* const t[] = {u"Up", u"Haut", u"Arriba", u"Oben", u"Su"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* right(unsigned lang) {
    static const char16_t* const t[] = {u"Right", u"Droite", u"Der.", u"Rechts", u"Destra"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* down(unsigned lang) {
    static const char16_t* const t[] = {u"Down", u"Bas", u"Abajo", u"Unten", u"Gi\u00f9"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* left(unsigned lang) {
    static const char16_t* const t[] = {u"Left", u"Gauche", u"Izq.", u"Links", u"Sinistra"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* input(unsigned lang) {
    static const char16_t* const t[] = {u"Button", u"Touche", u"Bot\u00f3n", u"Taste", u"Tasto"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* pick(unsigned lang) {
    static const char16_t* const t[] = {u"Choose an Art", u"Choisir un art", u"Elige un arte", u"Kunst w\u00e4hlen", u"Scegli arte"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* locked(unsigned lang) {
    static const char16_t* const t[] = {u"Charge Blade only", u"Volto-hache requise", u"Solo hacha cargada", u"Nur Energieklinge", u"Solo lama caricata"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* move(unsigned lang) {
    static const char16_t* const t[] = {u"A Move here", u"A D\u00e9placer ici", u"A Mover aqu\u00ed", u"A Verschieben", u"A Sposta qui"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* apply(unsigned lang) {
    static const char16_t* const t[] = {u"A Set   B Back", u"A OK  B Retour", u"A Fijar  B Atr\u00e1s", u"A OK  B Zur\u00fcck", u"A OK  B Indietro"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* unset(unsigned lang) {
    static const char16_t* const t[] = {u"A Remove", u"A Retirer", u"A Quitar", u"A Entfernen", u"A Rimuovi"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* pad(unsigned lang) {
    static const char16_t* const t[] = {u"D-Pad", u"Croix directionnelle", u"Cruz de control", u"Steuerkreuz", u"Pulsantiera"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* disabled(unsigned lang) {
    static const char16_t* const t[] = {u"Enable in Mod", u"Activer dans Mod", u"Activa en Mod", u"Im Mod-Men\u00fc an", u"Attiva in Mod"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* style(unsigned lang) {
    static const char16_t* const t[] = {u"Controls", u"Commandes", u"Controles", u"Steuerung", u"Comandi"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* cycle(unsigned lang) {
    static const char16_t* const t[] = {u"A Change controls", u"A Changer de style", u"A Cambiar modo", u"A Tasten \u00e4ndern", u"A Cambia comandi"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* limit(unsigned lang) {
    static const char16_t* const t[] = {u"Equip up to 3 Arts", u"3 arts maximum", u"Hasta 3 artes", u"Bis zu 3 K\u00fcnste", u"Massimo 3 arti"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* setup(unsigned lang) {
    static const char16_t* const t[] = {u"Set Arts and controls", u"Arts et touches", u"Artes y botones", u"K\u00fcnste und Tasten", u"Arti e comandi"};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* valHelp(unsigned lang) {
    static const char16_t* const t[] = {u"Enables Valor Style and\nturns off Hybrid Mode.", u"La Vaillance d\u00e9sactive\nle mode hybride.", u"Activa Valor y desactiva\nel modo h\u00edbrido.", u"Der Mut-Stil deaktiviert\nden Hybridmodus.", u"Attiva Valore e disattiva\nla modalit\u00e0 ibrida."};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* redHelp(unsigned lang) {
    static const char16_t* const t[] = {u"Red shield unlocks\nValor Step and ED3.", u"Pas et d\u00e9charge III\navec le bouclier rouge.", u"Pasos y descarga III\ncon el escudo rojo.", u"Schritte und Entladung III\nmit rotem Schild.", u"Passi e scarica III\ncon lo scudo rosso."};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* chargeHelp(unsigned lang) {
    static const char16_t* const t[] = {u"Adds a red charge glow\noutside Valor Style.", u"Lueur de charge rouge\nhors du style Vaillance.", u"La carga brilla en rojo\nsin el estilo Valor.", u"Rotes Leuchten beim Aufladen\nohne Mut-Stil.", u"Luce rossa in carica\nsenza lo stile Valore."};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* phialHelp(unsigned lang) {
    static const char16_t* const t[] = {u"The axe glows when\nyou spend a phial.", u"La hache luit \u00e0 chaque\nfiole utilis\u00e9e.", u"El hacha deja una estela\nal gastar un vial.", u"Die Axt leuchtet beim\nEinsatz einer Phiole.", u"L'ascia lascia una scia\nse consumi una fiala."};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* spinHelp(unsigned lang) {
    static const char16_t* const t[] = {u"Spin effect for Ripper Shield\nand SAED.", u"Rotation pour la scie et\nla super d\u00e9charge.", u"Giro con Escudo sierra\ny superdescarga.", u"Schildwirbel bei S\u00e4geschild\nund Superentladung.", u"Rotazione con Scudo sega\ne superscarica."};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* artsHelp(unsigned lang) {
    static const char16_t* const t[] = {u"Set Arts at the\nItem Box.", u"Arts au coffre\n\u00e0 objets.", u"Elige artes en\nel ba\u00fal.", u"K\u00fcnste in der\nObjektbox w\u00e4hlen.", u"Scegli arti nella\ncassa oggetti."};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* effectsHelp(unsigned lang) {
    static const char16_t* const t[] = {u"GP ring, charge glow,\nphials and shield spin.", u"Anneau GP, charge, fioles\net bouclier rotatif.", u"Anillo de GP, carga, viales\ny giro del escudo.", u"GP-Ring, Aufladen, Phiolen\nund Schildrotation.", u"Anello GP, carica, fiale\ne scudo rotante."};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* gpHelp(unsigned lang) {
    static const char16_t* const t[] = {u"Guard points and\nCharge Blade modes.", u"Points de garde et modes\nde la volto-hache.", u"Puntos de guardia y modos\ndel hacha cargada.", u"Blockpunkte und Modi\nder Energieklinge.", u"Parate e modalit\u00e0\ndella lama caricata."};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* modHelp(unsigned lang) {
    static const char16_t* const t[] = {u"Style saved.\nArts reset on exit.", u"Style enregistr\u00e9.\nArts temporaires.", u"Estilo guardado.\nArtes temporales.", u"Stil gespeichert.\nK\u00fcnste nur hier.", u"Stile salvato.\nArti temporanee."};
    return t[lang && lang<=5 ? lang-1 : 0];
}

static const char16_t* dmgHelp(unsigned lang) {
    static const char16_t* const t[] = {u"Damage numbers,\nsize and weight.", u"D\u00e9g\u00e2ts, taille\net \u00e9paisseur.", u"Da\u00f1o, tama\u00f1o\ny grosor.", u"Schaden, Gr\u00f6\u00dfe\nund St\u00e4rke.", u"Danni, dimensione\ne spessore."};
    return t[lang && lang<=5 ? lang-1 : 0];
}
}
