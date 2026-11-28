// Grafiku relatoriu: kolunu pendapatan tuir periodu + batang horizontal ba driver ida-idak.
// Spec: kolunu <= 24px, ponta 4px redondu iha leten (baze kuadradu), liña grade fino, tooltip ba pontu ida-idak.
(function () {
    var dadus = JSON.parse(document.getElementById('dadus-grafiku').textContent);
    var txt = document.getElementById('txt').dataset;
    var tip = document.getElementById('tooltip-grafiku');
    var NS = 'http://www.w3.org/2000/svg';

    function svg(naran, atributu, anak) {
        var el = document.createElementNS(NS, naran);
        for (var k in atributu) { el.setAttribute(k, atributu[k]); }
        if (anak != null) { el.textContent = anak; }
        return el;
    }

    function dolar(v) { return '$' + v.toFixed(2); }

    // Tooltip: konteudu hakerek ho textContent (la uza innerHTML)
    function hatudu(x, y, liña) {
        tip.textContent = '';
        liña.forEach(function (l, i) {
            var s = document.createElement(i === 0 ? 'strong' : 'span');
            s.textContent = l;
            tip.appendChild(s);
            tip.appendChild(document.createElement('br'));
        });
        tip.hidden = false;
        var w = tip.offsetWidth, h = tip.offsetHeight;
        var kiri = Math.min(Math.max(8, x - w / 2), window.innerWidth - w - 8);
        var leten = y - h - 12;
        if (leten < 8) { leten = y + 18; }
        tip.style.left = kiri + 'px';
        tip.style.top = leten + 'px';
    }
    function subar() { tip.hidden = true; }

    // Maximu "nice" ba aksu Y: 1, 2, 2.5, 5 x 10^n
    function nice(max) {
        if (max <= 0) { return 1; }
        var p = Math.pow(10, Math.floor(Math.log10(max)));
        var f = max / p;
        var n = f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10;
        return n * p;
    }

    // Path kolunu: ponta leten redondu 4px, baze kuadradu
    function pathKolunu(x, y, w, base) {
        var h = base - y;
        var r = Math.min(4, h, w / 2);
        if (h <= 0) { return ''; }
        return 'M' + x + ',' + base + ' L' + x + ',' + (y + r) +
            ' A' + r + ',' + r + ' 0 0 1 ' + (x + r) + ',' + y +
            ' L' + (x + w - r) + ',' + y +
            ' A' + r + ',' + r + ' 0 0 1 ' + (x + w) + ',' + (y + r) +
            ' L' + (x + w) + ',' + base + ' Z';
    }

    function kolunu(el, seri) {
        el.textContent = '';
        var largura = Math.max(280, el.clientWidth), altura = 260;
        var m = { k: 52, d: 8, t: 22, b: 28 };
        var plotW = largura - m.k - m.d, plotH = altura - m.t - m.b, base = m.t + plotH;
        var max = 0, idxMax = -1;
        seri.forEach(function (s, i) { if (s.osan > max) { max = s.osan; idxMax = i; } });
        var topu = nice(max);

        var s = svg('svg', { width: largura, height: altura, viewBox: '0 0 ' + largura + ' ' + altura, 'class': 'grafiku-svg' });

        // Liña grade fino + etiketa aksu Y (4 divizaun)
        for (var i = 0; i <= 4; i++) {
            var v = topu * i / 4, y = base - plotH * i / 4;
            s.appendChild(svg('line', { x1: m.k, x2: largura - m.d, y1: y, y2: y, 'class': i === 0 ? 'ks-baze' : 'ks-grade' }));
            s.appendChild(svg('text', { x: m.k - 8, y: y + 4, 'text-anchor': 'end', 'class': 'ks-tick' },
                '$' + (v % 1 === 0 ? v.toFixed(0) : v.toFixed(2))));
        }

        var banda = plotW / seri.length;
        var lebar = Math.min(24, banda * 0.6);
        var passu = Math.max(1, Math.ceil(46 / banda));   // etiketa X la sobrepoe malu
        var kolunus = [];

        seri.forEach(function (d, idx) {
            var cx = m.k + banda * idx + banda / 2;
            var h = plotH * (d.osan / topu), y = base - h;
            var kol = svg('path', { d: pathKolunu(cx - lebar / 2, y, lebar, base), 'class': 'ks-kolunu' });
            s.appendChild(kol);
            kolunus.push(kol);
            if (idx % passu === 0) {
                s.appendChild(svg('text', { x: cx, y: altura - 8, 'text-anchor': 'middle', 'class': 'ks-tick' }, d.label));
            }
            if (idx === idxMax && d.osan > 0) {
                s.appendChild(svg('text', { x: cx, y: y - 6, 'text-anchor': 'middle', 'class': 'ks-valor' }, dolar(d.osan)));
            }
            // Alvu hover boot liu kolunu: banda tomak, altura hotu
            var alvu = svg('rect', { x: m.k + banda * idx, y: m.t, width: banda, height: plotH, fill: 'transparent', tabindex: 0,
                'aria-label': d.label + ': ' + dolar(d.osan) + ', ' + d.n + ' ' + txt.viajen });
            function hatudu1() {
                kol.classList.add('ks-hover');
                var r = alvu.getBoundingClientRect();
                hatudu(r.left + r.width / 2, r.top + (y - m.t), [d.label,
                    txt.tarifa + ': ' + dolar(d.osan), txt.viajen + ': ' + d.n, d.km.toFixed(1) + ' km']);
            }
            function subar1() { kol.classList.remove('ks-hover'); subar(); }
            alvu.addEventListener('mouseenter', hatudu1);
            alvu.addEventListener('focus', hatudu1);
            alvu.addEventListener('mouseleave', subar1);
            alvu.addEventListener('blur', subar1);
            s.appendChild(alvu);
        });
        el.appendChild(s);
    }

    // Batang horizontal ranking driver (hue ida de'it; naran = identidade)
    function driverBatang(el, drivers) {
        el.textContent = '';
        var max = 0;
        drivers.forEach(function (d) { if (d.osan > max) { max = d.osan; } });
        if (!drivers.length || max === 0) {
            var p = document.createElement('div');
            p.className = 'text-muted';
            p.textContent = txt.mamuk;
            el.appendChild(p);
            return;
        }
        drivers.forEach(function (d) {
            var lina = document.createElement('div');
            lina.className = 'bd-lina';
            lina.tabIndex = 0;
            var naran = document.createElement('div');
            naran.className = 'bd-naran';
            var pontu = document.createElement('span');
            pontu.className = 'pontu-kor';
            pontu.style.background = d.kor;
            naran.appendChild(pontu);
            naran.appendChild(document.createTextNode(d.naran));
            var trilha = document.createElement('div');
            trilha.className = 'bd-trilha';
            var batang = document.createElement('div');
            batang.className = 'bd-batang';
            batang.style.width = Math.max(d.osan > 0 ? 2 : 0, d.osan / max * 100) + '%';
            trilha.appendChild(batang);
            var valor = document.createElement('div');
            valor.className = 'bd-valor';
            valor.textContent = dolar(d.osan);
            lina.appendChild(naran);
            lina.appendChild(trilha);
            lina.appendChild(valor);
            function hatudu1() {
                var r = batang.getBoundingClientRect();
                hatudu(r.right, r.top, [d.naran, txt.tarifa + ': ' + dolar(d.osan), txt.viajen + ': ' + d.n, d.km.toFixed(1) + ' km']);
            }
            lina.addEventListener('mouseenter', hatudu1);
            lina.addEventListener('focus', hatudu1);
            lina.addEventListener('mouseleave', subar);
            lina.addEventListener('blur', subar);
            el.appendChild(lina);
        });
    }

    var elSeri = document.getElementById('grafiku-seri');
    var elDriver = document.getElementById('grafiku-driver');
    function tau() { kolunu(elSeri, dadus.seri); driverBatang(elDriver, dadus.drivers); }
    tau();
    var temporizador = null;
    window.addEventListener('resize', function () {
        clearTimeout(temporizador);
        temporizador = setTimeout(tau, 150);
    });

    // Bele troka entre grafiku no tabela (versaun tabela ba asesibilidade)
    var butaun = document.getElementById('troka-tabela');
    var tabela = document.getElementById('tabela-seri');
    var ikus = butaun.textContent;
    butaun.addEventListener('click', function () {
        var hatudaTabela = tabela.hidden;
        tabela.hidden = !hatudaTabela;
        elSeri.hidden = hatudaTabela;
        butaun.textContent = hatudaTabela ? txt.grafiku : ikus;
        subar();
        if (!hatudaTabela) { tau(); }
    });
})();
