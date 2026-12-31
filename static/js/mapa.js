// Funsaun mapa hamutuk (Leaflet + OpenStreetMap). Dili mak sentru bazeia.
var SENTRU_DILI = [-8.5586, 125.5736];

// Escape HTML: & < > " ' (aspas mós, tanba esk() uza iha atributu: href="...", alt="...", title="...")
function esk(testu) {
    return (testu == null ? '' : String(testu))
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// CSRF_USE_SESSIONS = True: la iha kookie csrftoken, token foti husi <meta> iha Layout.html
function csrfToken() {
    var m = document.querySelector('meta[name=csrf-token]');
    return m ? m.content : '';
}

// Mapa ba Timor-Leste tomak (inklui Oecusse no Atauro): [sul-oeste], [norte-leste]. Mapa loke iha Dili.
var LIMITE_TL = [[-9.55, 124.0], [-8.10, 127.40]];

// Peta Google (server fó: Layout.html #peta-google): satelite no mapa foun liu. Mamuk = OpenStreetMap / Esri de'it.
var PETA_GOOGLE = (function () {
    try { var el = document.getElementById('peta-google'); return el ? JSON.parse(el.textContent) : null; } catch (e) { return null; }
})();
// Layer Google iha leten layer grátis: tile Google falla -> layer grátis iha okos mak mosu
function lapisGoogle(tipu, okos) {
    if (!PETA_GOOGLE || !PETA_GOOGLE[tipu]) { return null; }
    return L.layerGroup(okos.concat([L.tileLayer(PETA_GOOGLE[tipu], {
        maxZoom: 20, maxNativeZoom: 20, attribution: PETA_GOOGLE.atribuisaun && PETA_GOOGLE.atribuisaun !== 'Google'
            ? esk(PETA_GOOGLE.atribuisaun) : 'Map data &copy; Google'
    })]));
}

function kriaMapa(id, sentru, zoom) {
    var mapa = L.map(id, { minZoom: 8, maxBounds: LIMITE_TL, maxBoundsViscosity: 1.0 })
        .setView(sentru || SENTRU_DILI, zoom || 13);
    var osm = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 20, maxNativeZoom: 19,
        attribution: '&copy; OpenStreetMap'
    });
    mapa._osm = (lapisGoogle('mapa', [osm]) || osm).addTo(mapa);
    // Ujun pin driver naruk liu bainhira mapa zoom dook (zoom ki'ik): fatin loos driver hatene klaru
    function ujunZoom() { mapa.getContainer().style.setProperty('--ujun', ujunPin(mapa.getZoom()) + 'px'); }
    mapa.on('zoomend', ujunZoom);
    ujunZoom();
    return mapa;
}

// Naruk ujun pin driver (px) tuir zoom: besik = 18, klean = 28, dook = 42 (UJUN_MAKS)
var UJUN_MAKS = 42;
function ujunPin(zoom) { return zoom >= 15 ? 18 : (zoom >= 13 ? 28 : UJUN_MAKS); }

// Mapa kliente: butaun troka Mapa (OpenStreetMap) / Satelite (Esri World Imagery + naran fatin).
// Hili ikus rai iha browser (localStorage), nune'e loke fali ho tipu hanesan.
function tauSatelite(mapa, naranMapa, naranSatelite) {
    var esri = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
    var esriFoto = L.tileLayer(esri + 'World_Imagery/MapServer/tile/{z}/{y}/{x}', {
        maxZoom: 20, maxNativeZoom: 18, attribution: 'Imagery &copy; Esri'
    });
    // Google satelite (foun liu, ho naran dalan) iha leten Esri; la iha Google: Esri + naran fatin
    var satelite = lapisGoogle('satelite', [esriFoto]) || L.layerGroup([
        esriFoto,
        L.tileLayer(esri + 'Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}', {
            maxZoom: 20, maxNativeZoom: 18
        })
    ]);
    var base = {};
    base['<i class="fa fa-map"></i> ' + esk(naranMapa)] = mapa._osm;
    base['<i class="fa fa-globe"></i> ' + esk(naranSatelite)] = satelite;
    L.control.layers(base, null, { position: 'bottomleft', collapsed: false }).addTo(mapa);
    L.control.scale({ imperial: false, position: 'bottomright' }).addTo(mapa);   // eskala metru (ex: 50 m)
    try {
        if (localStorage.getItem('mapa_tipu') === 'satelite') { mapa.removeLayer(mapa._osm); satelite.addTo(mapa); }
    } catch (e) {}
    mapa.on('baselayerchange', function (e) {
        try { localStorage.setItem('mapa_tipu', e.layer === satelite ? 'satelite' : 'mapa'); } catch (x) {}
    });
    return satelite;
}

// Pontu ojek: kór tuir estadu (server fó 'warna'): bebas = hijau kedip, order = kuning kedip, seluk = estátiku.
// estadu: 'bebas' | 'order' | 'la_aktivu' | 'moras' | 'halangan' (false = bebas, true = order, hodi kompatível)
// offline = GPS la haruka liu minutu 3 (kinur, la kedip)
// jenis (opsional): 'taksi' -> ikon mobil; la iha = ikon motor
// Ikon ema sa'e motor (metan) iha laran pin driver (static/img/ikon/motor_ema.svg)
var SVG_MOTOR_EMA = '<svg class="pin-motor" viewBox="0 0 64 56" aria-hidden="true"><circle cx="13" cy="44" r="9" fill="none" stroke="currentColor" stroke-width="5"/> <circle cx="13" cy="44" r="2.8" fill="currentColor"/> <circle cx="51" cy="44" r="9" fill="none" stroke="currentColor" stroke-width="5"/> <circle cx="51" cy="44" r="2.8" fill="currentColor"/> <path d="M5 33 Q10 29.5 19 30.5 L33 30.5 L37 27 L46 27 L48.5 31 L42 35 L40 41 L27 41 L22 36 L9 36.5 Z" fill="currentColor"/> <path d="M44 27 L51 44" stroke="currentColor" stroke-width="4.5" stroke-linecap="round"/> <path d="M44 27 L45 22 M41 22.5 L49 20.5" stroke="currentColor" stroke-width="3.5" stroke-linecap="round"/> <circle cx="27" cy="6.5" r="5.8" fill="currentColor"/> <path d="M21 14.5 Q17 22 19.5 30.5 L30.5 30.5 L29.5 21 Q27.5 14 21 14.5 Z" fill="currentColor"/> <path d="M25 17.5 L34 22.5 L42 22.5" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/> <path d="M23 28 L35 29.5 L33.5 39.5" fill="none" stroke="currentColor" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';

function ikonaOjek(kor, estadu, offline, perkiraan, jenis) {
    if (!estadu) { estadu = 'bebas'; } else if (estadu === true) { estadu = 'order'; }
    var ikon = jenis === 'taksi' ? '<i class="fa fa-car"></i>' : SVG_MOTOR_EMA;
    // Forma pin: bulat mutin ho anel kór estadu, ikon metan (ema sa'e motor / kareta), ujun lancip kór estadu
    // iha okos (ujun = fatin loos driver). Kór mai husi server, la muda.
    return L.divIcon({
        className: 'ojek-gerak pin-ikon',
        html: '<div class="pin-ojek' + (offline ? ' offline' : '') + '">' +
            '<svg class="pin-ujun" viewBox="0 0 16 18" preserveAspectRatio="none"><path d="M0 0 H16 L8 18 Z" fill="' + esk(kor) + '"/></svg>' +
            '<div class="pontu-ojek pontu-driver st-' + esk(estadu) + (offline ? ' offline' : '') + (perkiraan ? ' perkiraan' : '') +
            '" style="border-color:' + esk(kor) + '">' + ikon + '</div></div>',
        // Kaixa naruk ho ujun maksimu; ujun (iha okos) = fatin loos driver. Naruk ujun tuir zoom (CSS --ujun)
        iconSize: [32, 32 + UJUN_MAKS], iconAnchor: [16, 32 + UJUN_MAKS], popupAnchor: [0, -50]
    });
}

// ---------- Bunyi notifikasaun (Web Audio). Browser husu klik/touch dala ida atu fó lisensa ----------
var _soruCtx = null;
function soruSiap() {
    try {
        if (!_soruCtx) { _soruCtx = new (window.AudioContext || window.webkitAudioContext)(); }
        if (_soruCtx.state === 'suspended') { _soruCtx.resume(); }
        return _soruCtx.state === 'running';
    } catch (e) { return false; }
}
// Nada notifikasaun (hanesan account/models.py NADA_LISTA). Nota ida = [frekuénsia Hz, hahú (s), duru (s), forma onda, volume]
var NADA = {
    klasiku: [[880, 0, 0.2, 'square', 0.3], [660, 0.22, 0.2, 'square', 0.3]],
    sinu: [[1318.5, 0, 0.9, 'sine', 0.5], [1975.5, 0, 0.6, 'sine', 0.2], [1046.5, 0.35, 0.9, 'sine', 0.5]],
    marimba: [[784, 0, 0.25, 'triangle', 0.6], [988, 0.15, 0.25, 'triangle', 0.6], [1175, 0.3, 0.4, 'triangle', 0.6]],
    alarme: [[1000, 0, 0.12, 'sawtooth', 0.25], [1400, 0.15, 0.12, 'sawtooth', 0.25],
             [1000, 0.3, 0.12, 'sawtooth', 0.25], [1400, 0.45, 0.12, 'sawtooth', 0.25]],
    kmaan: [[523.3, 0, 0.5, 'sine', 0.5], [659.3, 0.25, 0.5, 'sine', 0.5], [784, 0.5, 0.7, 'sine', 0.5]],
    dijital: [[1568, 0, 0.08, 'square', 0.2], [1568, 0.14, 0.08, 'square', 0.2], [1568, 0.28, 0.08, 'square', 0.2]],
    la_iha: []
};
// Duru nada ida (segundu), ba repete
function nadaDuru(naran) {
    var notas = NADA[naran] || NADA.klasiku, fim = 0;
    notas.forEach(function (n) { fim = Math.max(fim, n[1] + n[2]); });
    return fim + 0.25;
}
// Toka nada ida 'kali' dala. naran = 'klasiku', 'sinu', ...
function soruNada(naran, kali) {
    if (!soruSiap()) { return false; }
    var notas = NADA[naran] || NADA.klasiku, duru = nadaDuru(naran);
    for (var i = 0; i < (kali || 1); i++) {
        notas.forEach(function (n) {
            var t0 = _soruCtx.currentTime + i * duru + n[1];
            var o = _soruCtx.createOscillator(), g = _soruCtx.createGain();
            o.type = n[3]; o.frequency.value = n[0];
            g.gain.setValueAtTime(0.0001, t0);
            g.gain.exponentialRampToValueAtTime(n[4], t0 + 0.02);
            g.gain.exponentialRampToValueAtTime(0.0001, t0 + n[2]);
            o.connect(g); g.connect(_soruCtx.destination);
            o.start(t0); o.stop(t0 + n[2] + 0.02);
        });
    }
    return true;
}
// Nada ne'ebé uza-na'in hili (Layout: <body data-nada-pedidu / data-nada-chat>). tipu = 'pedidu' (default) ka 'chat'
function nadaUza(tipu) {
    var d = document.body ? document.body.dataset : {};
    return (tipu === 'chat' ? d.nadaChat : d.nadaPedidu) || 'klasiku';
}
// Bunyi notifikasaun tuir nada uza-na'in; 'kali' = dala hira
function soruBip(kali, tipu) {
    return soruNada(nadaUza(tipu), kali);
}
// Toka ekran dala ida (iha fatin ne'ebé de'it) = bunyi ativa automátiku; la presiza butaun 'Ativa'.
// Izin notifikasaun telemóvel mós husu automátiku iha toka dahuluk.
function _soruToka() {
    soruSiap();
    if ('Notification' in window && Notification.permission === 'default') {
        try { Notification.requestPermission(); } catch (e) {}
    }
}
['click', 'touchstart', 'keydown'].forEach(function (ev) {
    document.addEventListener(ev, _soruToka, { passive: true });
});

// Naran ojek (naran dahuluk) permanente iha okos pontu: pontu jelas iha mapa
function tauNaran(marka, naran) {
    var nama = String(naran || '').split(' ')[0];
    if (marka._nama === nama) { return; }
    if (marka.getTooltip()) { marka.setTooltipContent(esk(nama)); }
    else { marka.bindTooltip(esk(nama), { permanent: true, direction: 'bottom', offset: [0, 10], className: 'label-ojek' }); }
    marka._nama = nama;
}

// Pontu ojek ne'ebé iha fatin hanesan (ka besik liu iha ekran): fahe sira iha sirkulu iha fatin loos nia leten,
// nune'e kliente bele klik/hili ojek ne'ebé nia hakarak. marka._posLoos = koordenada loos. Bolu fali bainhira zoom muda.
var SEPARA_PX = 20;     // pontu besik liu pixel ne'e = grupu ida
function separaMarka(mapa, lista) {
    var grupu = [];
    lista.forEach(function (m) {
        if (!m._posLoos) { return; }
        var pt = mapa.latLngToLayerPoint(m._posLoos);
        var g = grupu.filter(function (g) { return g.pt.distanceTo(pt) < SEPARA_PX; })[0];
        if (g) { g.marka.push(m); } else { grupu.push({ pt: pt, marka: [m] }); }
    });
    grupu.forEach(function (g) {
        var n = g.marka.length;
        if (n === 1) { g.marka[0].setLatLng(g.marka[0]._posLoos); return; }
        // Sirkulu: raiu boot tuir ojek hira (la sobrepoin), hahu husi leten
        var raiu = Math.max(22, n * 8);
        g.marka.forEach(function (m, i) {
            var a = -Math.PI / 2 + 2 * Math.PI * i / n;
            m.setLatLng(mapa.layerPointToLatLng(L.point(g.pt.x + raiu * Math.cos(a), g.pt.y + raiu * Math.sin(a))));
        });
    });
}

// Pontu kliente (pontu-ema) 36px: ki'ik liu uluk, maibé boot uitoan liu driver (30px)
function ikonaPontu(kelas, ikon) {
    var sz = kelas === 'pontu-ema' ? 22 : 44;   // kliente ki'ik liu driver: pin driver klaru
    return L.divIcon({
        className: '',
        html: '<div class="pontu-ojek ' + kelas + '"><i class="fa ' + ikon + '"></i></div>',
        iconSize: [sz, sz], iconAnchor: [sz / 2, sz / 2], popupAnchor: [0, -sz / 2]
    });
}

// Kliente sa'e ona (pasajeiru kaer): pontu kliente ki'ik iha kanto ojek, la'o hamutuk (transisaun hanesan ojek)
function ikonaKlienteTula() {
    return L.divIcon({
        className: 'ojek-gerak',
        html: '<div class="pontu-tula"><i class="fa fa-user"></i></div>',
        iconSize: [26, 26], iconAnchor: [-8, 36], popupAnchor: [21, -36]
    });
}

// Mapa tuir kendaraan: se pontu besik sai husi ekran, mapa muda ba pontu (la troka zoom)
function tuirKendaraan(mapa, pos) {
    if (!pos || mapa._tuirLa) { return; }
    if (!mapa.getBounds().pad(-0.15).contains(L.latLng(pos[0], pos[1]))) { mapa.panTo(pos, { animate: true }); }
}

// ---------- Fatin destinu: bandeira + naran fatin iha leten pontu (la uza numeru) ----------
function markaFatin(mapa, pos, naran) {
    var m = L.marker(pos, { icon: ikonaPontu('pontu-destinu', 'fa-flag') }).addTo(mapa);
    tauLabelFatin(m, naran);
    return m;
}

function tauLabelFatin(marka, naran) {
    naran = String(naran || '').trim();
    if (!naran) { if (marka.getTooltip()) { marka.unbindTooltip(); } return; }
    if (marka.getTooltip()) { marka.setTooltipContent(esk(naran)); }
    else { marka.bindTooltip(esk(naran), { permanent: true, direction: 'top', offset: [0, -20], className: 'label-fatin' }); }
}

// Naran fatin husi koordenada (Google liu husi server, ka OpenStreetMap Nominatim). callback(naran) ka callback('') se la hetan / >4 segundu.
var NOMINATIM_URL = 'https://nominatim.openstreetmap.org/reverse';
var _naranFatin = {};
function buscaNaranFatin(lat, lng, callback) {
    var xave = Number(lat).toFixed(5) + ',' + Number(lng).toFixed(5);
    if (_naranFatin[xave] !== undefined) { callback(_naranFatin[xave]); return; }
    var remata = false;
    function fim(naran) {
        if (remata) { return; }
        remata = true; clearTimeout(tempu);
        callback(naran);
    }
    var tempu = setTimeout(function () { fim(''); }, 4000);
    var osm = function () { buscaNaranOsm(lat, lng, xave, fim); };
    if (!window.GOOGLE_MAPA) { osm(); return; }
    // Google (liu husi server, key la iha browser); la hetan / falla: OpenStreetMap
    fetch(window.GOOGLE_MAPA.naran + '?lat=' + lat + '&lng=' + lng, { credentials: 'same-origin' })
        .then(function (r) { return r.json(); })
        .then(function (j) {
            if (j.google_ativu && j.naran) { _naranFatin[xave] = j.naran; fim(j.naran); } else { osm(); }
        })
        .catch(osm);
}
function buscaNaranOsm(lat, lng, xave, fim) {
    var lian = { tet: 'pt,id,en', id: 'id,en', en: 'en', pt: 'pt,en' }[document.documentElement.lang] || 'en';
    fetch(NOMINATIM_URL + '?format=jsonv2&zoom=18&addressdetails=1&lat=' + lat + '&lon=' + lng +
          '&accept-language=' + encodeURIComponent(lian))
        .then(function (r) { return r.json(); })
        .then(function (d) {
            var a = d.address || {};
            var fatin = d.name || a.amenity || a.shop || a.building || a.road || '';
            var area = a.suburb || a.village || a.neighbourhood || a.city_district || a.town || a.city || '';
            var naran = fatin && area && fatin !== area ? fatin + ', ' + area : (fatin || area);
            _naranFatin[xave] = naran.slice(0, 100);
            fim(_naranFatin[xave]);
        })
        .catch(function () { fim(''); });
}

// ---------- Buka fatin: naran (ex: "Aimutin") -> koordenada. Nominatim search, Timor-Leste de'it ----------
var NOMINATIM_BUKA_URL = 'https://nominatim.openstreetmap.org/search';
var _bukaCache = {};
// callback(lista [{lat, lng, naran, detalle, limoride}]) ka callback(null) bainhira erro.
// url = fatin LIMORIDE (Admin hatama, koordenada loos): mosu uluk, depois OpenStreetMap
function buscaFatin(teks, callback, url) {
    var xave = teks.toLowerCase();
    if (_bukaCache[xave]) { callback(_bukaCache[xave]); return; }
    var google = null;      // Google iha server: substitui OpenStreetMap
    var rasik = !url ? Promise.resolve([]) : fetch(url + '?q=' + encodeURIComponent(teks) + (window.GOOGLE_MAPA ? '&google=1' : ''))
        .then(function (r) { return r.json(); })
        .then(function (j) {
            if (j.google_ativu) { google = j.google || []; }
            return (j.fatin || []).map(function (f) { f.limoride = true; return f; });
        })
        .catch(function () { return []; });
    rasik.then(function (fatin) {
        if (google && google.length) { _bukaCache[xave] = fatin.concat(google); callback(_bukaCache[xave]); return; }
        buscaOsm(teks, function (osm) {
            if (osm === null) { callback(fatin.length ? fatin : null); return; }
            _bukaCache[xave] = fatin.concat(osm);
            callback(_bukaCache[xave]);
        });
    });
}
function buscaOsm(teks, callback) {
    var lian = { tet: 'pt,id,en', id: 'id,en', en: 'en', pt: 'pt,en' }[document.documentElement.lang] || 'en';
    fetch(NOMINATIM_BUKA_URL + '?format=jsonv2&limit=6&countrycodes=tl&q=' + encodeURIComponent(teks) +
          '&accept-language=' + encodeURIComponent(lian))
        .then(function (r) { return r.json(); })
        .then(function (dadus) {
            var lista = (dadus || []).map(function (d) {
                var parte = (d.display_name || '').split(', ');
                return { lat: parseFloat(d.lat), lng: parseFloat(d.lon), naran: (d.name || parte[0] || '').slice(0, 100),
                         detalle: parte.slice(d.name ? 1 : 0, 4).join(', ') };
            });
            callback(lista);
        })
        .catch(function () { callback(null); });
}
// Km tuir dalan husi server (Google Routes: hanesan folin ne'ebé server sura bainhira bokin).
// callback(km) ka callback(null): la iha Google / falla -> pájina uza km OSRM.
function kmServer(husi, ba, callback) {
    if (!window.GOOGLE_MAPA) { callback(null); return; }
    fetch(window.GOOGLE_MAPA.km + '?lat1=' + husi[0] + '&lng1=' + husi[1] + '&lat2=' + ba[0] + '&lng2=' + ba[1],
          { credentials: 'same-origin' })
        .then(function (r) { return r.json(); })
        .then(function (j) { callback(typeof j.km === 'number' ? j.km : null); })
        .catch(function () { callback(null); });
}
// Kaixa buka (Ojek/_buka_fatin.html): hakerek naran -> lista rezultadu -> klik ida = onHili({lat, lng, naran})
function kaixaBukaFatin(kaixa, onHili) {
    if (typeof kaixa === 'string') { kaixa = document.getElementById(kaixa); }
    if (!kaixa) { return; }
    var input = kaixa.querySelector('.buka-input'), lista = kaixa.querySelector('.buka-lista'), tempu = null;
    function taka() { lista.hidden = true; lista.innerHTML = ''; }
    function hatudu(rez) {
        lista.innerHTML = '';
        if (!rez || !rez.length) {
            lista.innerHTML = '<span class="list-group-item small text-muted">' + esk(kaixa.dataset.mamuk || '') + '</span>';
        }
        (rez || []).forEach(function (f) {
            var b = document.createElement('button');
            b.type = 'button';
            b.className = 'list-group-item list-group-item-action py-2';
            b.innerHTML = '<i class="fa ' + (f.limoride ? 'fa-star text-warning' : 'fa-map-marker text-danger') + '"></i> <b>' + esk(f.naran) + '</b>' +
                (f.detalle ? '<br><small class="text-muted">' + esk(f.detalle) + '</small>' : '');
            b.addEventListener('click', function () { input.value = f.naran; taka(); onHili(f); });
            lista.appendChild(b);
        });
        lista.hidden = false;
    }
    function buka() {
        var teks = input.value.trim();
        if (teks.length < 3) { taka(); return; }
        buscaFatin(teks, function (rez) { if (input.value.trim() === teks) { hatudu(rez); } }, kaixa.dataset.url);
    }
    // Hein 0,6s depois hakerek (Nominatim: pedidu ida kada segundu)
    input.addEventListener('input', function () { clearTimeout(tempu); tempu = setTimeout(buka, 600); });
    input.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') { e.preventDefault(); clearTimeout(tempu); buka(); }
    });
    kaixa.querySelector('.buka-butaun').addEventListener('click', function () { clearTimeout(tempu); buka(); });
    document.addEventListener('click', function (e) { if (!kaixa.contains(e.target)) { taka(); } });
}

// ---------- Filtru GPS: pozisaun ne'ebé sala liu 50 m la uza se foin hetan pozisaun di'ak ----------
// Sinál ladi'ak nafatin (uma laran): simu fali depois segundu 30, nune'e pontu la hela metin iha fatin tuan.
var GPS_METRU_MAKS = 50;
function FiltruGps() { this.oras = 0; this.metru = Infinity; }
FiltruGps.prototype.simu = function (coords) {
    var metru = coords.accuracy || 0, agora = Date.now();
    if (metru > GPS_METRU_MAKS && metru > this.metru && agora - this.oras < 30000) { return false; }
    this.oras = agora; this.metru = metru;
    return true;
};
FiltruGps.prototype.ladiak = function () { return this.metru > GPS_METRU_MAKS; };

function distansiaKm(lat1, lng1, lat2, lng2) {
    var r = Math.PI / 180;
    var a = Math.pow(Math.sin((lat2 - lat1) * r / 2), 2) +
        Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.pow(Math.sin((lng2 - lng1) * r / 2), 2);
    return 6371 * 2 * Math.asin(Math.sqrt(a));
}

// ---------- Tarifa tuir KM (Admin hatama kada jenis kendaraan) ----------
// tabela = { lista: [[km, folin], ...], aumenta: folin kada km tan depois km ikus }. Hanesan folin_tuir_tabela() iha distansia.py:
// km la tomak sa'e ba km tuir mai (2.3 km = 3 km), minimu 1 km.
// Tarifa ho Aumenta = $0 no liña ida (ex. '6 km $6'): folin kada km = folin / km (hanesan folin_kada_km_tabela Python).
// null = tarifa normál.
function folinKadaKm(tabela) {
    var lista = tabela.lista || [];
    if (!lista.length || (tabela.aumenta || 0) > 0) { return null; }
    var km = tabela.km_hahu ? tabela.km_hahu : (lista.length === 1 ? lista[0][0] : 0);
    return km > 0 ? lista[0][1] / km : null;
}

function folinTarifa(tabela, km) {
    var lista = tabela.lista;
    var kadaKm = folinKadaKm(tabela);
    if (kadaKm !== null) {
        return Math.round(kadaKm * Math.max(1, Math.ceil(km - 0.000001)) * 100) / 100;   // 5 km x $1 = $5
    }
    if (tabela.km_hahu) {
        // Otomátiku: folin ba distansia dahuluk (ex. 1.5 km), depois aumenta kada km (ka kada pasu) tan
        return Math.round((lista[0][1] + aumentaPasu(km - tabela.km_hahu, tabela.aumenta, tabela)) * 100) / 100;
    }
    // Liña dahuluk ne'ebé km >= distansia (km tabela bele desimál, ex. 1.50 km)
    var dist = km - 0.000001;
    for (var i = 0; i < lista.length; i++) {
        if (lista[i][0] >= dist) { return lista[i][1]; }
    }
    var ikus = lista[lista.length - 1];
    // Aumenta $0: km liu liña ikus sura ho folin kada km liña ikus
    var aumenta = (tabela.aumenta || 0) > 0 ? tabela.aumenta : (ikus[0] > 0 ? ikus[1] / ikus[0] : 0);
    return Math.round((ikus[1] + aumentaPasu(km - ikus[0], aumenta, tabela)) * 100) / 100;
}

// Folin tan ba distánsia liu: sa'e kada pasu tomak (padraun 1 km; ex. pasu 0.5 km = kada 500 m). Hanesan _aumenta_pasu Python
function aumentaPasu(liuKm, aumenta, tabela) {
    var pasu = tabela.pasu || 1;
    return aumenta * pasu * Math.max(0, Math.ceil((liuKm - 0.000001) / pasu - 1e-9));
}

// Distánsia: la to'o 1000 m = metru (100 m, 350 m); 1000 m ba leten = km (1 km, 1.25 km)
function teksKm(km) { var m = Math.round(km * 1000); return m < 1000 ? m + ' m' : +(+km).toFixed(2) + ' km'; }

// Tekstu badak: "500 m $1.00 · 1 km $1.50 · 2 km $2.00 · +$0.50/km"
function teksTarifa(tabela, maks) {
    var kadaKm = folinKadaKm(tabela);
    if (kadaKm !== null) { return '$' + kadaKm.toFixed(2) + '/km'; }
    var lista = tabela.km_hahu
        ? [teksKm(tabela.km_hahu) + ' $' + tabela.lista[0][1].toFixed(2)]
        : tabela.lista.slice(0, maks || 3).map(function (r) { return teksKm(r[0]) + ' $' + r[1].toFixed(2); });
    if (tabela.aumenta > 0) {
        lista.push(tabela.pasu ? '+$' + (tabela.aumenta * tabela.pasu).toFixed(2) + '/' + teksKm(tabela.pasu)
            : '+$' + tabela.aumenta.toFixed(2) + '/km');
    }
    return lista.join(' · ');
}

// ---------- Rota iha dalan: Leaflet Routing Machine + OSRM ----------
// Server OSRM públiku (demo). Produsaun boot: halo server OSRM rasik ka uza provedor selu, troka OSRM_URL.
var OSRM_URL = 'https://router.project-osrm.org/route/v1';

// Rota ida iha mapa (husi -> ba). tau() bele valia dala barak: halo pedidu foun de'it se pozisaun muda liu 50 m
// (OSRM demo la hakarak pedidu barak). Se OSRM falla: liña-lurus tasak no estimativa km.
// opsaun: { fit: ajusta mapa ba rota (default true), onFound: function ({ km, menit, loos }),
//           instrusaun: hatudu panel hatudu dalan (lisuk karuk/loos) kedas (default false: klik ikon iha kanto) }
function RotaOSRM(mapa, kor, opsaun) {
    opsaun = opsaun || {};
    this.mapa = mapa;
    this.kor = kor || '#2563eb';
    this.fit = opsaun.fit !== false;
    this.onFound = opsaun.onFound || function () {};
    this.onRota = opsaun.onRota || null;
    this.instrusaun = !!opsaun.instrusaun;
    this.kontrola = null;
    this.garis = null;
    this._husi = null;
    this._ba = null;
}

RotaOSRM.prototype.tau = function (husi, ba) {
    var tuan = this._husi, self = this;
    if (tuan && this._ba && distansiaKm(tuan[0], tuan[1], husi[0], husi[1]) < 0.05 &&
        distansiaKm(this._ba[0], this._ba[1], ba[0], ba[1]) < 0.05) {
        return false;    // la muda (< 50 m): rota tuan nafatin
    }
    this._husi = husi; this._ba = ba;
    this._waypoints([L.latLng(husi[0], husi[1]), L.latLng(ba[0], ba[1])]);
    return true;     // husu rota foun
};

RotaOSRM.prototype._waypoints = function (wp) {
    var self = this;
    if (!this.kontrola) {
        this.kontrola = L.Routing.control({
            waypoints: wp,
            router: L.Routing.osrmv1({ serviceUrl: OSRM_URL, profile: 'driving', timeout: 15000 }),
            createMarker: function () { return null; },          // pontu rasik (ojek, kliente, destinu)
            addWaypoints: false, draggableWaypoints: false, routeWhileDragging: false,
            fitSelectedRoutes: this.fit ? 'smart' : false,
            show: this.instrusaun, collapsible: true,             // instrusaun dalan: loke kedas ka klik ikon iha kanto
            lineOptions: { styles: [{ color: this.kor, weight: 6, opacity: .85 }], addWaypoints: false }
        }).addTo(this.mapa);
        this.kontrola.on('routesfound', function (e) {
            self._hamoosGaris();
            var s = e.routes[0].summary;
            if (self.kontrola) { self.kontrola.options.fitSelectedRoutes = false; }   // ajusta mapa dala dahuluk de'it
            self.onFound({ km: s.totalDistance / 1000, menit: Math.max(1, Math.round(s.totalTime / 60)), loos: true });
            if (self.onRota) { self.onRota(e.routes[0]); }      // instrusaun dalan (voz navigasaun)
        });
        this.kontrola.on('routingerror', function () { self._garisLurus(); });
    } else {
        this.kontrola.setWaypoints(wp);
    }
};

RotaOSRM.prototype._hamoosGaris = function () {
    if (this.garis) { this.mapa.removeLayer(this.garis); this.garis = null; }
};

RotaOSRM.prototype._garisLurus = function () {
    this._hamoosGaris();
    if (!this._husi || !this._ba) { return; }
    this.garis = L.polyline([this._husi, this._ba], { color: this.kor, weight: 4, dashArray: '8 8' }).addTo(this.mapa);
    var km = distansiaKm(this._husi[0], this._husi[1], this._ba[0], this._ba[1]);
    this.onFound({ km: km, menit: Math.max(1, Math.round(km / 25 * 60)), loos: false });   // ~25 km/oras
};

RotaOSRM.prototype.hamoos = function () {
    if (this.kontrola) { this.mapa.removeControl(this.kontrola); this.kontrola = null; }
    this._hamoosGaris();
    this._husi = null; this._ba = null;
};

// ---------- Panah arah navigasaun (driver): iha leten mapa, tuir rota (lisuk karuk/loos, los, to'o) ----------
// teks = dataset voz (los, karuk, loos, ...). Bainhira lisuk <= 22 m ("5 metru tan"): panah laranja no kedip.
var PANAH_IKON = {
    los: ['fa-arrow-up', 0], karuk: ['fa-arrow-up', -90], loos: ['fa-arrow-up', 90],
    karuk_uitoan: ['fa-arrow-up', -45], loos_uitoan: ['fa-arrow-up', 45],
    fila: ['fa-undo', 0], rotunda: ['fa-refresh', 0], to_o: ['fa-flag-checkered', 0]
};
function PanahNav(mapa, teks) {
    this.teks = teks;
    var el = this.el = L.DomUtil.create('div', 'panah-nav');
    el.hidden = true;
    el.innerHTML = '<i class="fa fa-arrow-up"></i><div><b></b><span></span></div>';
    mapa.getContainer().appendChild(el);
}
PanahNav.prototype.hatudu = function (tipu, metru) {
    var ik = PANAH_IKON[tipu] || PANAH_IKON.los;
    var i = this.el.querySelector('i');
    i.className = 'fa ' + ik[0];
    i.style.transform = 'rotate(' + ik[1] + 'deg)';
    var to_o = tipu === 'to_o';
    this.el.querySelector('b').textContent = to_o ? '' : (metru >= 1000 ? (metru / 1000).toFixed(1) + ' km' : Math.max(5, Math.round(metru / 5) * 5) + ' m');
    this.el.querySelector('span').textContent = to_o ? (this.teks.to_o_curtu || '') : (this.teks[tipu] || '');
    this.el.classList.toggle('dekat', !to_o && tipu !== 'los' && metru <= 22);
    this.el.classList.toggle('to-o', to_o);
    this.el.hidden = false;
};
PanahNav.prototype.subar = function () { this.el.hidden = true; };

// Link navigasaun Google Maps (app iha telemóvel): hatudu dalan ho lian no lisuk ba fatin 'ba'
function linkNavigasaun(ba) {
    return 'https://www.google.com/maps/dir/?api=1&travelmode=driving&destination=' + ba[0] + ',' + ba[1];
}

// Tekstu badak: "~12 min · 5.3 km"
function rotaTeks(r) {
    return '~' + r.menit + ' min \u00b7 ' + teksKm(r.km) + (r.loos ? '' : ' (liña-lurus)');
}

// Mapa layar tomak: butaun "Mapa boot" (.mapa-btn-penuh) loke, butaun "Fila ba Mapa" (.mapa-btn-fila) ka
// butaun back telemóvel taka. kaixa = <div class="mapa-kaixa"> ne'ebé iha mapa no butaun rua. Return funsaun loke/taka.
function mapaLayarTomak(mapa, kaixa) {
    if (typeof kaixa === 'string') { kaixa = document.getElementById(kaixa); }
    if (!kaixa) { return function () {}; }
    function penuh(loke) {
        if (kaixa.classList.contains('penuh') === loke) { return; }
        kaixa.classList.toggle('penuh', loke);
        document.body.classList.toggle('mapa-penuh-loke', loke);
        if (loke) { history.pushState({ mapaPenuh: true }, ''); }
        setTimeout(function () { mapa.invalidateSize(); }, 50);
    }
    kaixa.querySelector('.mapa-btn-penuh').addEventListener('click', function () { penuh(true); });
    kaixa.querySelector('.mapa-btn-fila').addEventListener('click', function () {
        if (history.state && history.state.mapaPenuh) { history.back(); } else { penuh(false); }
    });
    window.addEventListener('popstate', function () { penuh(false); });
    return penuh;
}

// ---------- Voz navigasaun (driver): instrusaun dalan ho lian ne'ebé uza-na'in hili ----------
// teks = { los, karuk, loos, karuk_uitoan, loos_uitoan, fila, rotunda, metru_tan ('{n} metru tan,'), agora,
//          to_o_foti, to_o_destinu }. lian = 'tet' | 'id' | 'en' | 'pt' (Tetun uza voz Portugés).
// La'o los: dala 3 de'it kada dalan. Lisuk: "100 metru tan" -> "30 metru tan" -> "5 metru tan, lisuk karuk" (molok tikungan).
// To'o: "Ita to'o ona fatin kliente / destinu".
var VOZ_LIAN = { tet: 'pt-PT', id: 'id-ID', en: 'en-US', pt: 'pt-PT' };
var VOZ_TIPU = {
    Straight: 'los', Head: 'los', Continue: 'los', Merge: 'los', Fork: 'los', OnRamp: 'los', OffRamp: 'los',
    EndOfRoad: 'los', Left: 'karuk', SharpLeft: 'karuk', SlightLeft: 'karuk_uitoan', Right: 'loos', SharpRight: 'loos',
    SlightRight: 'loos_uitoan', TurnAround: 'fila', Roundabout: 'rotunda',
    DestinationReached: 'to_o', WaypointReached: 'to_o'
};
function NavVoz(teks, lian) {
    this.teks = teks;
    this.lian = VOZ_LIAN[lian] || 'pt-PT';
    this.ativu = localStorage.getItem('voz_navigasaun') !== '0';
    this.passu = [];
    this.alvu = null;          // { pos: [lat, lng], tipu: 'foti' | 'destinu' }
    this.to_oOna = {};
    this.onAtualiza = null;    // function (tipu, metru): panah arah iha mapa (PanahNav)
}
NavVoz.prototype.koalia = function (testu) {
    if (!this.ativu || !window.speechSynthesis || !testu) { return; }
    try {
        window.speechSynthesis.cancel();
        var u = new SpeechSynthesisUtterance(testu);
        u.lang = this.lian; u.rate = 0.95;
        window.speechSynthesis.speak(u);
    } catch (e) {}
};
NavVoz.prototype.troka = function (ativu) {
    this.ativu = ativu;
    try { localStorage.setItem('voz_navigasaun', ativu ? '1' : '0'); } catch (e) {}
    if (!ativu && window.speechSynthesis) { window.speechSynthesis.cancel(); }
};
// Rota foun (Leaflet Routing Machine): instrusaun + pontu lisuk. alvu = fatin foti ka destinu
NavVoz.prototype.rota = function (route, alvu, tipuAlvu) {
    var self = this;
    var alvuFoun = !this.alvu || this.alvu.tipu !== tipuAlvu;
    this.alvu = { pos: alvu, tipu: tipuAlvu };
    this.passu = (route.instructions || []).map(function (ins) {
        var c = route.coordinates[ins.index] || route.coordinates[0];
        return { tipu: VOZ_TIPU[ins.type] || 'los', pos: [c.lat, c.lng], dist: ins.distance, ann100: false, ann30: false, ann5: false, dMin: Infinity, los: 0, losIkus: 0 };
    }).filter(function (p, i) { return i > 0 || p.tipu !== 'los'; });
    if (alvuFoun) { this.losAlvu = 0; }
};
NavVoz.prototype._fraze = function (tipu) {
    return this.teks[tipu] || '';
};
// Pozisaun GPS foun: koalia instrusaun tuir distansia
NavVoz.prototype.pozisaun = function (pos) {
    if (!this.alvu) { return; }
    var t = this.teks;
    // To'o fatin alvu
    var dAlvu = distansiaKm(pos[0], pos[1], this.alvu.pos[0], this.alvu.pos[1]) * 1000;
    if (dAlvu <= 25) {
        if (this.onAtualiza) { this.onAtualiza('to_o', 0); }
        if (!this.to_oOna[this.alvu.tipu]) {
            this.to_oOna[this.alvu.tipu] = true;
            this.koalia(this.alvu.tipu === 'foti' ? t.to_o_foti : t.to_o_destinu);
        }
        return;
    }
    // Pontu ne'ebé liu ona hasai: dalan los < 15 m; lisuk: depois avizu "5 metru tan" no (< 15 m ka dook fali)
    while (this.passu.length) {
        var p = this.passu[0];
        var dp = distansiaKm(pos[0], pos[1], p.pos[0], p.pos[1]) * 1000;
        var lisuk = p.tipu !== 'los' && p.tipu !== 'to_o';
        if (!(lisuk ? p.ann5 && (dp < 15 || dp > p.dMin + 20) : dp < 15)) { break; }
        this.passu.shift();
        if (p.tipu !== 'los') { this.losAlvu = 0; }     // liu lisuk ona: dalan los foun (dala 3 fali)
    }
    var tuir = this.passu.filter(function (p) { return p.tipu !== 'los' && p.tipu !== 'to_o'; })[0];
    var d = tuir ? distansiaKm(pos[0], pos[1], tuir.pos[0], tuir.pos[1]) * 1000 : Infinity;
    if (tuir) { tuir.dMin = Math.min(tuir.dMin, d); }
    // Panah arah: lisuk tuir mai (<= 100 m) ka la'o los
    if (this.onAtualiza) {
        if (tuir && d <= 100) { this.onAtualiza(tuir.tipu, d); }
        else { this.onAtualiza('los', isFinite(d) ? d : dAlvu); }
    }
    // "5 metru tan, lisuk karuk/loos": avizu ikus molok tikungan (GPS kada segundu, motor ~8 m/s)
    if (tuir && d <= 22 && !tuir.ann5) {
        tuir.ann5 = tuir.ann30 = tuir.ann100 = true;
        this.koalia(t.metru_tan.replace('{n}', 5) + ' ' + this._fraze(tuir.tipu));
        return;
    }
    if (tuir && d <= 40 && !tuir.ann30) {
        tuir.ann30 = tuir.ann100 = true;
        this.koalia(t.metru_tan.replace('{n}', Math.round(d / 10) * 10) + ' ' + this._fraze(tuir.tipu));
        return;
    }
    if (tuir && d <= 100 && !tuir.ann100) {
        tuir.ann100 = true;
        this.koalia(t.metru_tan.replace('{n}', Math.round(d / 10) * 10) + ' ' + this._fraze(tuir.tipu));
        return;
    }
    // La'o los: dalan naruk (lisuk sei dook) -> "La'o los", dala 3 de'it (kada segundu 30)
    if (d > 150 && this.losAlvu < 3 && Date.now() - (this.losIkus || 0) > 30000) {
        this.losAlvu += 1;
        this.losIkus = Date.now();
        this.koalia(t.los);
    }
};
