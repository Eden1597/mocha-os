// Mocha TV: fa partire il film scelto dalla ricerca. Tv.qml lo interroga una volta al secondo; qui si guarda la pagina e,
// se è quella giusta, si preme «Riproduci». Regole: mai fuori dalla pagina del titolo scelto; mai un pulsante che parli
// d'altro (noleggio, acquisto, abbonamento, prova, trailer); mai toccare accessi, profili e PIN, né leggerne i campi.
(function () {
    if (window.__mochaAvvia) return;
    const VERBO = /(^|\s)(riproduci|riprendi a guardare|riprendi|guarda|continua a guardare|continua|inizia a guardare|play|resume|continue watching|continue|start watching|watch|seguir viendo|continuar viendo|reproducir|reproduce|reanudar|ver ahora|ver|jetzt ansehen|weiter ansehen|weiterschauen|ansehen|abspielen|wiedergeben|fortsetzen|reprendre la lecture|reprendre|continuer a regarder|continuer|regarder|lecture|lire|continuar assistindo|continuar|assistir agora|assistir|reproduzir|retomar)(?=\s|$)/;
    const EPISODIO = /(^|\s)(s ?\d+ e ?\d+|s ?\d+|e ?\d+|st ?\d+|ep ?\d+|stagione \d+|season \d+|episodio \d+|episode \d+|puntata \d+|temporada \d+|staffel \d+|saison \d+|folge \d+|capitulo \d+)(?=\s|$)/g;
    const INNOCUE = /(^|\s)(ora|adesso|subito|now|il|la|lo|the|film|movie|serie|series|show|visione|con pubblicita|with ads|ahora|jetzt|maintenant|agora|el|los|der|die|das|le|les|o|pelicula|filme|con anuncios|mit werbung|avec publicite|com anuncios|\d+ (min|minuti|minutes|minutos|minuten)( rimanenti| rimasti| left| remaining| restantes?| ubrig| restants?)?)(?=\s|$)/g;
    const RIPRENDI = /^(riprendi|continua|resume|continue)(?=\s|$)/;
    const VIETATE = /noleg|rent\b|acquis|compra|buy\b|purchase|abbon|iscriv|subscri|sign ?up|prova|trial|gratis|trailer|anteprim|preview|teaser|clip|extra|inizio|beginning|start over|lista|list\b|party|anywhere|ovunque|scaric|download|\bcon\b|\bwith\b|\bsu\b|\bon\b|eur|usd/;
    // interi pezzi dell'indirizzo, non parole dentro il nome di un film
    const ACCESSO = /^(login|log-in|signin|sign-in|accedi|accesso|auth|oauth2?|sso|identity|select-profile|profiles?|profiles?gate|switchprofile|whos-watching|chi-guarda|mfa|otp|pin|enter-pin|ap)$/i;
    const ISCRIZIONE = /^(sign-?up|subscribe|subscriptions?|checkout|payments?|plans?|offers?|abbonati|abbonament[oi]|registrazione|registrati|register|join|buy|acquista|noleggia|rent)$/i;
    const CASA = /^\/([a-z]{2}([-_][a-z]{2,3})?\/?){0,2}(home|watch\/home|browse|index\.html|storefront|gp\/video\/storefront)?\/?$/i;
    const CONTORNO = /(^|\s)(guarda|watch|prime video|streaming|in streaming|online|film|movie|serie|series|su|on|netflix|official site|disney|hbo max|now|timvision|raiplay|stagione \d+|season \d+|temporada \d+|staffel \d+|saison \d+|ver|ansehen|regarder|assistir|pelicula|filme|en|auf|sur|em|(19|20)\d\d)(?=\s|$)/g;
    const ACCEDI = /^(accedi|entra|log ?in|sign ?in|iniciar sesion|inicia sesion|entrar|anmelden|einloggen|se connecter|connexion|fazer login)( |$)/;
    const piana = s => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9€$£+]+/g, " ").trim();
    const togli = (t, x) => (" " + t + " ").split(" " + x + " ").join(" ").trim();
    const pezzi = (p, re) => String(p).split("/").some(x => re.test(x));
    const senza = (t, titoli) => titoli.reduce(togli, t);

    // un pulsante «Riproduci» che non dica altro: verbo, titolo, stagione ed episodio, e basta. Nel dubbio non si preme
    function buono(testo, titoli) {
        const t = senza(piana(testo), titoli);
        if (t.length > 140 || !VERBO.test(t)) return false;
        return t.replace(EPISODIO, " ").replace(EPISODIO, " ").replace(/\s+/g, " ").replace(VERBO, " ")
                .replace(INNOCUE, " ").replace(INNOCUE, " ").trim() === "";
    }
    // il testo che si vede deve essere giusto da solo; l'etichetta per chi non vede può aggiungere il nome dell'episodio
    function daPremere(scritta, etichetta, titoli) {
        const a = piana(scritta), b = piana(etichetta);
        if (!a) return buono(b, titoli);
        if (!buono(a, titoli)) return false;
        const r = senza(b, titoli);
        return !b || buono(b, titoli) || (r.search(EPISODIO) >= 0 && VERBO.test(r) && !/[€$£+]/.test(r) && !VIETATE.test(r.replace(/con pubblicita|with ads/g, "")));
    }
    // la pagina di quel titolo, non di un seguito: il codice nel percorso, oppure il titolo e nient'altro
    function giusta(o, titoli) {
        if (o.chiave && new URLSearchParams(location.search).get("jbv") === o.chiave) return "codice";   // la scheda di Netflix sopra la home
        if (o.chiave && (pezzi(location.pathname, { test: x => decodeURIComponent(x) === o.chiave }) ||
                         new URLSearchParams(location.search).get("gti") === o.chiave)) return "codice";
        const h = piana((document.querySelector("h1") || {}).innerText), n = piana(document.title);
        return titoli.some(x => h === x || (n !== senza(n, [x]) && togli(n, x).replace(CONTORNO, " ").replace(CONTORNO, " ").trim() === "")) ? "titolo" : "";
    }
    function tutti(sel) {
        const out = [], giro = r => { for (const e of r.querySelectorAll("*")) { if (e.matches(sel)) out.push(e); if (e.shadowRoot) giro(e.shadowRoot); } };
        giro(document);
        return out;
    }
    function sopra(e, sel) { for (let x = e; x; x = x.parentElement || (x.getRootNode && x.getRootNode().host)) if (x.matches && x.matches(sel)) return true; return false; }
    function visto(e) { const r = e.getBoundingClientRect(), c = getComputedStyle(e);
        return r.width > 8 && r.height > 8 && r.top + scrollY < innerHeight * 1.3 && c.visibility !== "hidden" && c.display !== "none" && !e.disabled; }
    function scoperto(e) {
        const r = e.getBoundingClientRect();
        let d = document, h = null;
        for (;;) { const x = d.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); if (!x || x === h) break; h = x; if (!x.shadowRoot) break; d = x.shadowRoot; }
        for (let x = h; x; x = x.parentElement || (x.getRootNode && x.getRootNode().host)) if (x === e) return true;
        return false;
    }
    // tra più pulsanti buoni. Via gli elenchi (episodi, file di altri titoli); poi quello principale, cioè il primo.
    // Una serie riprende da dove eri: se accanto al principale c'è «Riprendi», vale quello. Mai uno più in basso nella pagina
    function scegli(buoni, serie) {
        const FILA = '[class*="episode" i], [data-testid*="episode" i], [data-automation-id*="ep-" i], [class*="carousel" i], [class*="slider" i], [class*="swiper" i], [class*="shelf" i]';
        const lista = e => { for (let x = e; x; x = x.parentElement || (x.getRootNode && x.getRootNode().host))
            if (x.matches && x.matches('ul, ol, [role="list"]') && buoni.filter(b => b !== e && x.contains(b)).length) return true; return false; };
        const soli = buoni.filter(e => !sopra(e, FILA) && !lista(e)), primo = soli[0];
        if (!primo || !serie) return primo;
        const alto = e => e.getBoundingClientRect().top;
        // il verbo in testa alla scritta: «La vita continua» è il nome di un episodio
        return soli.find(e => RIPRENDI.test(piana(e.innerText) || piana(e.getAttribute("aria-label"))) && Math.abs(alto(e) - alto(primo)) < 250) || primo;
    }
    function chiedeChiSei() {
        if (pezzi(location.pathname, ACCESSO) || tutti('input[type="password"], [data-uia*="profile-gate"], .list-profiles, [data-uia*="pin-"], [data-testid*="pin-input"]').some(visto)) return true;
        return /^(chi (vuole )?guarda|chi sta guardando|chi c e|who s watching|(scegli|seleziona) (il |un |il tuo )?profilo|(choose|select) (a |your )?profile|(inserisci|enter) .*pin)/.test(piana((document.querySelector("h1") || {}).innerText));
    }

    // chi guarda ha scelto qualcosa (dito, mouse, Invio, controller): da lì decide lui. L'avviso dei cookie non conta
    function tocco(e) {
        if (!e.isTrusted || (e.type === "keydown" && e.key !== "Enter" && e.key !== " ")) return;
        const nav = window.__mochaNav, x = e.type === "keydown" ? (nav && nav.scelto && nav.scelto()) || document.activeElement : e.composedPath()[0];
        if (!x || !x.matches || sopra(x, '[id*="cookie" i], [class*="cookie" i], [id*="consent" i], [class*="consent" i], [id*="onetrust" i], [id*="didomi" i], [data-testid*="cookie" i]')) return;
        const b = x.closest('a, button, [role="button"]') || x;
        console.info(ACCEDI.test(piana(b.innerText || b.getAttribute("aria-label")).slice(0, 40)) ? "mocha-tv-avvio:accede" : "mocha-tv-avvio:tocca");
    }
    if (typeof addEventListener === "function") { addEventListener("keydown", tocco, true); addEventListener("pointerdown", tocco, true); }

    let ultimo = 0;
    window.__mochaAvvia = {
        buono, daPremere, accesso: p => pezzi(p, ACCESSO), iscrizione: p => pezzi(p, ISCRIZIONE), casa: p => CASA.test(p),
        // -> "parte" | "accesso" | "casa" | "manca" | "premuto" | "pagina" (quella giusta, ma niente da premere) | "altro"
        guarda(o) {
            const titoli = o.titoli.map(piana).filter(x => x), nav = window.__mochaNav;
            if (nav && nav.lettore && nav.lettore(o.premuti > 0)) return "parte";
            if (chiedeChiSei()) return "accesso";
            if (pezzi(location.pathname, ISCRIZIONE)) return "altro";
            const t = [piana(document.title), piana((document.querySelector("h1") || {}).innerText)];
            if (t.some(x => /^(errore |error )?404( |$)|^(pagina|contenuto) non trovat|(page|content) not found/.test(x)) && !titoli.some(x => t[1] === x)) return "manca";
            const g = giusta(o, titoli);
            if (g !== "codice" && CASA.test(location.pathname)) return "casa";
            if (!g) return "altro";
            if (!o.premi || Date.now() - ultimo < 5000) return "pagina";
            // su Netflix dietro la scheda del titolo c'è la home, con i «Riproduci» di altri: vale solo la scheda
            const SCHEDA = '[role="dialog"], [aria-modal="true"], [class*="previewModal"]', solo = /(^|\.)netflix\.com$/.test(location.hostname) || /[?&]jbv=/.test(location.search);
            const buoni = tutti('a[href], button, [role="button"]').filter(e => visto(e) && (!solo || sopra(e, SCHEDA) || titoli.includes(t[1])) && !sopra(e, "nav, header, footer, form") &&
                daPremere(e.innerText, e.getAttribute("aria-label"), titoli) &&
                // «Continua» da solo c'è anche in offerte e conferme: vale solo se porta davvero al lettore
                (!/^continu[ae]$/.test(piana(e.innerText || e.getAttribute("aria-label"))) || (g === "codice" &&
                    (/\/(watch|play|player|video)\//.test(e.getAttribute("href") || "") || /play/i.test((e.dataset.testid || "") + (e.dataset.uia || ""))))));
            const b = scegli(buoni, o.serie);
            if (!b || (o.premuti > 0 && !scoperto(b))) return "pagina";       // coperto: sopra c'è già il lettore
            ultimo = Date.now();
            b.click();
            return "premuto";
        }
    };
})();
