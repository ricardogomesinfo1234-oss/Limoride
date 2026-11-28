// Funsaun mapa hamutuk (Leaflet + OpenStreetMap). Dili mak sentru bazeia.
var SENTRU_DILI = [-8.5586, 125.5736];

function esk(testu) {
    var d = document.createElement('div');
    d.textContent = testu == null ? '' : String(testu);
    return d.innerHTML;
}

// CSRF_USE_SESSIONS = True: la iha kookie csrftoken, token foti husi <meta> iha Layout.html
function csrfToken() {
    var m = document.querySelector('meta[name=csrf-token]');
    return m ? m.content : '';
}

// Mapa ba Dili de'it (sidade, Tibar to'o Metinaro nia sorin; Atauro la inklui): [sul-oeste], [norte-leste]
var LIMITE_DILI = [[-8.65, 125.44], [-8.47, 125.75]];

function kriaMapa(id, sentru, zoom) {
    var mapa = L.map(id, { minZoom: 12, maxBounds: LIMITE_DILI, maxBoundsViscosity: 1.0 })
        .setView(sentru || SENTRU_DILI, zoom || 13);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; OpenStreetMap'
    }).addTo(mapa);
    return mapa;
}

// Pontu ojek: kór tuir estadu (server fó 'warna'): bebas = hijau kedip, order = kuning kedip, seluk = estátiku.
// estadu: 'bebas' | 'order' | 'la_aktivu' | 'moras' | 'halangan' (false = bebas, true = order, hodi kompatível)
// offline = GPS la haruka liu minutu 3 (kinur, la kedip)
// jenis (opsional): 'taksi' -> ikon mobil; la iha = ikon motor
function ikonaOjek(kor, estadu, offline, perkiraan, jenis) {
    if (!estadu) { estadu = 'bebas'; } else if (estadu === true) { estadu = 'order'; }
    var ikon = jenis === 'taksi' ? 'fa-car' : 'fa-motorcycle';
    return L.divIcon({
        className: 'ojek-gerak',
        html: '<div class="pontu-ojek st-' + esk(estadu) + (offline ? ' offline' : '') + (perkiraan ? ' perkiraan' : '') + '" style="background:' + esk(kor) + '"><i class="fa ' + ikon + '"></i></div>',
        iconSize: [44, 44], iconAnchor: [22, 22], popupAnchor: [0, -24]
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
// Bip rua nada (880/660 Hz); 'kali' = ia dala hira ho intervalu 0,6s
function soruBip(kali) {
    if (!soruSiap()) { return false; }
    for (var i = 0; i < (kali || 1); i++) {
        [[880, 0], [660, 0.22]].forEach(function (n) {
            var t0 = _soruCtx.currentTime + i * 0.6 + n[1];
            var o = _soruCtx.createOscillator(), g = _soruCtx.createGain();
            o.type = 'square'; o.frequency.value = n[0];
            g.gain.setValueAtTime(0.0001, t0);
            g.gain.exponentialRampToValueAtTime(0.3, t0 + 0.02);
            g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.2);
            o.connect(g); g.connect(_soruCtx.destination);
            o.start(t0); o.stop(t0 + 0.22);
        });
    }
    return true;
}
['click', 'touchstart', 'keydown'].forEach(function (ev) {
    document.addEventListener(ev, soruSiap, { passive: true });
});

// Naran ojek (naran dahuluk) permanente iha okos pontu: pontu jelas iha mapa
function tauNaran(marka, naran) {
    var nama = String(naran || '').split(' ')[0];
    if (marka._nama === nama) { return; }
    if (marka.getTooltip()) { marka.setTooltipContent(esk(nama)); }
    else { marka.bindTooltip(esk(nama), { permanent: true, direction: 'bottom', offset: [0, 14], className: 'label-ojek' }); }
    marka._nama = nama;
}

function ikonaPontu(kelas, ikon) {
    return L.divIcon({
        className: '',
        html: '<div class="pontu-ojek ' + kelas + '"><i class="fa ' + ikon + '"></i></div>',
        iconSize: [44, 44], iconAnchor: [22, 22]
    });
}

function distansiaKm(lat1, lng1, lat2, lng2) {
    var r = Math.PI / 180;
    var a = Math.pow(Math.sin((lat2 - lat1) * r / 2), 2) +
        Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.pow(Math.sin((lng2 - lng1) * r / 2), 2);
    return 6371 * 2 * Math.asin(Math.sqrt(a));
}

// ---------- Rota iha dalan: Leaflet Routing Machine + OSRM ----------
// Server OSRM públiku (demo). Produsaun boot: halo server OSRM rasik ka uza provedor selu, troka OSRM_URL.
var OSRM_URL = 'https://router.project-osrm.org/route/v1';

// Rota ida iha mapa (husi -> ba). tau() bele valia dala barak: halo pedidu foun de'it se pozisaun muda liu 50 m
// (OSRM demo la hakarak pedidu barak). Se OSRM falla: liña-lurus tasak no estimativa km.
// opsaun: { fit: ajusta mapa ba rota (default true), onFound: function ({ km, menit, loos }) }
function RotaOSRM(mapa, kor, opsaun) {
    opsaun = opsaun || {};
    this.mapa = mapa;
    this.kor = kor || '#2563eb';
    this.fit = opsaun.fit !== false;
    this.onFound = opsaun.onFound || function () {};
    this.kontrola = null;
    this.garis = null;
    this._husi = null;
    this._ba = null;
}

RotaOSRM.prototype.tau = function (husi, ba) {
    var tuan = this._husi, self = this;
    if (tuan && this._ba && distansiaKm(tuan[0], tuan[1], husi[0], husi[1]) < 0.05 &&
        distansiaKm(this._ba[0], this._ba[1], ba[0], ba[1]) < 0.05) {
        return;    // la muda (< 50 m)
    }
    this._husi = husi; this._ba = ba;
    var wp = [L.latLng(husi[0], husi[1]), L.latLng(ba[0], ba[1])];
    if (!this.kontrola) {
        this.kontrola = L.Routing.control({
            waypoints: wp,
            router: L.Routing.osrmv1({ serviceUrl: OSRM_URL, profile: 'driving', timeout: 15000 }),
            createMarker: function () { return null; },          // pontu rasik (ojek, kliente, destinu)
            addWaypoints: false, draggableWaypoints: false, routeWhileDragging: false,
            fitSelectedRoutes: this.fit ? 'smart' : false,
            show: false, collapsible: true,                       // instrusaun dalan: klik ikon iha kanto
            lineOptions: { styles: [{ color: this.kor, weight: 6, opacity: .85 }], addWaypoints: false }
        }).addTo(this.mapa);
        this.kontrola.on('routesfound', function (e) {
            self._hamoosGaris();
            var s = e.routes[0].summary;
            if (self.kontrola) { self.kontrola.options.fitSelectedRoutes = false; }   // ajusta mapa dala dahuluk de'it
            self.onFound({ km: s.totalDistance / 1000, menit: Math.max(1, Math.round(s.totalTime / 60)), loos: true });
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

// Tekstu badak: "~12 min · 5.3 km"
function rotaTeks(r) {
    return '~' + r.menit + ' min \u00b7 ' + r.km.toFixed(1) + ' km' + (r.loos ? '' : ' (liña-lurus)');
}




