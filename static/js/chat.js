// Chat kliente-driver: teks, voz (MediaRecorder) no foto (kompresa iha telemóvel molok haruka).
// Mensajem foun koko kada segundu 3 (polling, hanesan notifikasaun pedidu). Presiza mapa.js (esk, csrfToken, soruBip).
(function () {
    var kaixa = document.getElementById('chat');
    if (!kaixa) { return; }
    var d = kaixa.dataset;
    var lista = document.getElementById('chat-lista');
    var nota = document.getElementById('chat-nota');
    var input = document.getElementById('chat-input');
    var form = document.getElementById('chat-form');
    var teks = document.getElementById('chat-teks');
    var erroEl = document.getElementById('chat-erro');
    var ikusId = 0, leeTo = 0, dahuluk = true, harukaHela = false, beleHaruka = false;

    function hatuduErro(msg) {
        erroEl.textContent = msg || '';
        erroEl.hidden = !msg;
    }

    // ---------- Hatudu mensajem ----------
    function teksHamoos() { return '<div class="chat-teks"><i class="fa fa-ban"></i> ' + esk(d.hamoosOna) + '</div>'; }

    function gelembung(m) {
        var div = document.createElement('div');
        div.className = 'chat-msg ' + (m.ita ? 'ita' : 'seluk');
        div.dataset.id = m.id;
        div.dataset.urlHamoos = m.url_hamoos || '';
        div.dataset.ita = m.ita ? '1' : '';
        var html = '';
        if (m.hamoos) {
            div.classList.add('hamoos');
        } else if (m.tipu === 'foto' && m.url) {
            html += '<a href="' + esk(m.url) + '" target="_blank" rel="noopener"><img src="' + esk(m.url) + '" alt="" class="chat-foto" loading="lazy"></a>';
        } else if (m.tipu === 'audio' && m.url) {
            html += '<audio controls preload="none" src="' + esk(m.url) + '"></audio>';
        } else if (m.tipu !== 'teks') {   // foto/voz hamoos ona (liu loron 30)
            html += '<i class="text-muted"><i class="fa ' + (m.tipu === 'foto' ? 'fa-camera' : 'fa-microphone') + '"></i> &mdash;</i>';
        }
        if (m.hamoos) { html += teksHamoos(); } else if (m.teks) { html += '<div class="chat-teks">' + esk(m.teks) + '</div>'; }
        html += '<div class="chat-ora">' + esk(m.ora) +
            (m.ita ? ' <span class="chat-lee" title="' + esk(d.lee) + '"><i class="fa fa-check"></i></span>' : '') +
            ' <button type="button" class="chat-hamoos-btn" title="' + esk(d.hamoos) + '" aria-label="' + esk(d.hamoos) + '"><i class="fa fa-trash-o"></i></button></div>';
        div.innerHTML = html;
        return div;
    }

    function besikAtus() { return lista.scrollHeight - lista.scrollTop - lista.clientHeight < 80; }

    function koko() {
        fetch(d.urlJson + '?depois=' + ikusId, { credentials: 'same-origin' })
            .then(function (r) { return r.json(); })
            .then(function (j) {
                if (!j.mensajem) { return; }
                var foun = j.mensajem.filter(function (m) { return m.id > ikusId; });
                if (foun.length) {
                    var tun = dahuluk || besikAtus() || foun.some(function (m) { return m.ita; });
                    var mamuk = lista.querySelector('.chat-mamuk');
                    if (mamuk) { mamuk.remove(); }
                    foun.forEach(function (m) { lista.appendChild(gelembung(m)); ikusId = Math.max(ikusId, m.id); });
                    if (tun) { lista.scrollTop = lista.scrollHeight; }
                    // Mensajem foun husi parte seluk (la'ós bainhira loke pájina): bunyi + getar
                    if (!dahuluk && foun.some(function (m) { return !m.ita; })) {
                        if (typeof soruBip === 'function') { soruBip(1, 'chat'); }
                        if (navigator.vibrate) { navigator.vibrate(200); }
                    }
                }
                // ✓ azul: parte seluk lee ona
                leeTo = j.lee_to_o || 0;
                Array.prototype.forEach.call(lista.querySelectorAll('.chat-msg.ita'), function (el) {
                    el.classList.toggle('lee', Number(el.dataset.id) <= leeTo);
                });
                // Hamoos: ba hotu = troka ba "hamoos ona"; ba ha'u de'it = lakon husi lista
                (j.hamoos || []).forEach(function (id) {
                    var el = lista.querySelector('.chat-msg[data-id="' + id + '"]:not(.hamoos)');
                    if (!el) { return; }
                    var ora = el.querySelector('.chat-ora').outerHTML;
                    el.classList.add('hamoos');
                    el.innerHTML = teksHamoos() + ora;
                });
                (j.subar || []).forEach(function (id) {
                    var el = lista.querySelector('.chat-msg[data-id="' + id + '"]');
                    if (el) { el.remove(); }
                });
                beleHaruka = j.bele_haruka;
                input.hidden = !j.bele_haruka;
                nota.hidden = j.bele_haruka;
                nota.textContent = d.taka;
                dahuluk = false;
            })
            .catch(function () {});
    }

    // ---------- Hamoos mensajem: ba ha'u de'it / ba hotu ----------
    var hamoosEl = null;
    lista.addEventListener('click', function (e) {
        var b = e.target.closest('.chat-hamoos-btn');
        if (!b) { return; }
        hamoosEl = b.closest('.chat-msg');
        // Ba hotu: mensajem rasik de'it, seidauk hamoos, pedidu sei la'o
        document.getElementById('chat-hamoos-hotu').hidden =
            !(hamoosEl.dataset.ita && beleHaruka && !hamoosEl.classList.contains('hamoos'));
        $('#modal-hamoos-chat').modal('show');
    });
    function hamoos(modu) {
        $('#modal-hamoos-chat').modal('hide');
        if (!hamoosEl) { return; }
        hatuduErro('');
        var dadus = new FormData();
        dadus.append('modu', modu);
        fetch(hamoosEl.dataset.urlHamoos, { method: 'POST', headers: { 'X-CSRFToken': csrfToken() }, body: dadus, credentials: 'same-origin' })
            .then(function (r) { return r.json(); })
            .then(function (j) { if (j.erro) { hatuduErro(j.erro); } koko(); })
            .catch(function () { hatuduErro(d.erro); });
    }
    document.getElementById('chat-hamoos-hau').addEventListener('click', function () { hamoos('hau'); });
    document.getElementById('chat-hamoos-hotu').addEventListener('click', function () { hamoos('hotu'); });

    // ---------- Haruka ----------
    function haruka(dadus, remata) {
        if (harukaHela) { return; }
        harukaHela = true;
        hatuduErro('');
        kaixa.classList.add('haruka-hela');
        fetch(d.urlHaruka, { method: 'POST', headers: { 'X-CSRFToken': csrfToken() }, body: dadus, credentials: 'same-origin' })
            .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
            .then(function (res) {
                if (!res.ok) { hatuduErro(res.j.erro || d.erro); return; }
                if (remata) { remata(); }
                koko();
            })
            .catch(function () { hatuduErro(d.erro); })
            .then(function () { harukaHela = false; kaixa.classList.remove('haruka-hela'); });
    }

    function harukaTeks(valor) {
        valor = (valor || '').trim();
        if (!valor) { return; }
        var dadus = new FormData();
        dadus.append('tipu', 'teks');
        dadus.append('teks', valor);
        haruka(dadus, function () { teks.value = ''; });
    }

    form.addEventListener('submit', function (e) { e.preventDefault(); harukaTeks(teks.value); });
    Array.prototype.forEach.call(document.querySelectorAll('.chat-lalais-btn'), function (b) {
        b.addEventListener('click', function () { harukaTeks(b.textContent); });
    });

    // ---------- Foto: kompresa (maks 1280px, JPEG) molok haruka ----------
    // Butaun kamera: loke kamera kedas (input ho capture). Butaun galeria: hili foto husi galeria
    var inpKamera = document.getElementById('chat-kamera'), inpGaleria = document.getElementById('chat-foto');
    document.getElementById('chat-foto-btn').addEventListener('click', function () { inpKamera.click(); });
    document.getElementById('chat-galeria-btn').addEventListener('click', function () { inpGaleria.click(); });
    inpKamera.addEventListener('change', function () { fotoHili(inpKamera); });
    inpGaleria.addEventListener('change', function () { fotoHili(inpGaleria); });
    function fotoHili(inpFoto) {
        var arkivu = inpFoto.files[0];
        inpFoto.value = '';
        if (!arkivu) { return; }
        function harukaFoto(blob) {
            var dadus = new FormData();
            dadus.append('tipu', 'foto');
            dadus.append('arkivu', blob, 'foto.jpg');
            haruka(dadus);
        }
        var img = new Image();
        var url = URL.createObjectURL(arkivu);
        img.onload = function () {
            var maks = 1280, eskala = Math.min(1, maks / Math.max(img.width, img.height));
            var tela = document.createElement('canvas');
            tela.width = Math.round(img.width * eskala);
            tela.height = Math.round(img.height * eskala);
            tela.getContext('2d').drawImage(img, 0, 0, tela.width, tela.height);
            URL.revokeObjectURL(url);
            tela.toBlob(function (blob) { harukaFoto(blob || arkivu); }, 'image/jpeg', 0.8);
        };
        img.onerror = function () { URL.revokeObjectURL(url); harukaFoto(arkivu); };   // server koko/kompresa
        img.src = url;
    }

    // ---------- Voz: klik mikrofone = hahú grava; Haruka ka X (kansela). Maksimu segundu 60 ----------
    var mik = document.getElementById('chat-mik');
    var painelGrava = document.getElementById('chat-grava');
    var tempuEl = document.getElementById('chat-grava-tempu');
    var grava = null, pedasu = [], hahu = 0, relojiu = null, kansela = false;
    var MAKS_SEGUNDU = 60;

    if (!window.isSecureContext || !navigator.mediaDevices || !window.MediaRecorder) {
        mik.disabled = true;
        mik.title = d.mikSeguru;   // HTTP (la'ós localhost/HTTPS): browser bloku mikrofone
    }

    function segundu() { return Math.min(MAKS_SEGUNDU, Math.round((Date.now() - hahu) / 1000)); }

    function para(haruka_) {
        kansela = !haruka_;
        if (grava && grava.state !== 'inactive') { grava.stop(); }
    }

    mik.addEventListener('click', function () {
        if (mik.disabled) { hatuduErro(d.mikSeguru); return; }
        hatuduErro('');
        navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
            var tipus = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm'];
            var tipu = tipus.filter(function (t) { return MediaRecorder.isTypeSupported(t); })[0] || '';
            grava = tipu ? new MediaRecorder(stream, { mimeType: tipu }) : new MediaRecorder(stream);
            pedasu = []; kansela = false;
            grava.ondataavailable = function (e) { if (e.data && e.data.size) { pedasu.push(e.data); } };
            grava.onstop = function () {
                stream.getTracks().forEach(function (t) { t.stop(); });
                clearInterval(relojiu);
                painelGrava.hidden = true;
                form.hidden = false;
                if (kansela || !pedasu.length) { return; }
                var blob = new Blob(pedasu, { type: grava.mimeType || tipu || 'audio/webm' });
                var ext = /ogg/.test(blob.type) ? 'ogg' : (/mp4|aac/.test(blob.type) ? 'm4a' : 'webm');
                var dadus = new FormData();
                dadus.append('tipu', 'audio');
                dadus.append('duru', segundu());
                dadus.append('arkivu', blob, 'voz.' + ext);
                haruka(dadus);
            };
            grava.start();
            hahu = Date.now();
            form.hidden = true;
            painelGrava.hidden = false;
            tempuEl.textContent = '0:00';
            relojiu = setInterval(function () {
                var s = segundu();
                tempuEl.textContent = Math.floor(s / 60) + ':' + ('0' + (s % 60)).slice(-2);
                if (s >= MAKS_SEGUNDU) { para(true); }
            }, 250);
        }).catch(function () { hatuduErro(d.mikErro); });
    });
    document.getElementById('chat-grava-haruka').addEventListener('click', function () { para(true); });
    document.getElementById('chat-grava-kansela').addEventListener('click', function () { para(false); });

    // ---------- Polling: kada segundu 3 (pájina subar: kada segundu 9) ----------
    var kontador = 0;
    koko();
    setInterval(function () {
        kontador++;
        if (!document.hidden || kontador % 3 === 0) { koko(); }
    }, 3000);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) { koko(); } });
})();
