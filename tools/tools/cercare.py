"""Cercare come scrivono le persone: più parole insieme in qualunque ordine, singolare o plurale, verbi, senza accenti.
La usa Impostazioni; non dipende da niente, così si prova da sola."""
import re
import unicodedata

# parole che non dicono che cosa si cerca
VUOTE = set("""a ad ai al alla alle all con come che cosa d da dal dalla dei del della delle dell di e i il in l la le lo gli mio mia miei
    mie nel nella nell o per piu si su sul sulla sull un una uno vorrei voglio posso the my to of""".split())
# si trovano se ci sono, ma da sole non escludono: «cambiare password» cerca «password»
DEBOLI = set("""cambia cambiare cambio modifica modificare imposta impostare impostazione impostazioni aggiungi aggiungere metti mettere togli
    togliere scegli scegliere regola regolare attiva attivare disattiva disattivare gestisci gestire nuovo nuova pc computer set change""".split())


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def parole(s):
    return re.findall(r"[a-z0-9]+", re.sub(r"\bwi[\s-]+fi\b", "wifi", norm(s)))


def radice(p):
    """«dischi» e «disco», «aggiornare» e «aggiorna»: la stessa radice. Le parole corte restano come sono."""
    if len(p) < 5:
        return p
    r = re.sub(r"(are|ere|ire)$", "", p) if len(p) > 6 else p
    r = re.sub(r"[aeiou]{1,2}$", "", r)
    return re.sub(r"([cg])h$", r"\1", r)


def vicina(q, p):
    """Quanto la parola cercata somiglia a una del testo: 3 uguale, 2 la sto ancora scrivendo, 1 stessa famiglia, 0 no."""
    if q == p or (len(q) > 3 and radice(q) == radice(p)):
        return 3
    if p.startswith(q):
        return 2
    r = radice(q)
    return 1 if len(r) >= 5 and p.startswith(r) else 0


def punti(q, campi):
    """(parole trovate, punteggio). campi: [(testo, peso)]."""
    trovate = totale = 0
    for w in q:
        meglio = max((vicina(w, p) * peso for testo, peso in campi for p in parole(testo)), default=0)
        trovate, totale = trovate + (meglio > 0), totale + meglio
    return trovate, totale


def cerca(domanda, voci, campi, precisa=False):
    """Le voci in ordine. Servono tutte le parole che contano; se nessuna voce le ha tutte, quelle che ne hanno di più.
    precisa: solo chi le ha tutte, e le parole di tre lettere o meno devono esserci uguali (menu e Hover, dove ci sono anche app e file)."""
    tutte = [w for w in parole(domanda) if w not in VUOTE] or parole(domanda)
    contano = [w for w in tutte if w not in DEBOLI] or tutte
    if not contano:
        return []
    intera, out = " ".join(parole(domanda)), []
    for v in voci:
        c = campi(v)
        n, p = punti(contano, c)
        if precisa and (n < len(contano) or any(len(w) < 4 and not any(w in parole(t) for t, _ in c) for w in contano)):
            continue
        if n:
            titolo = " ".join(parole(c[0][0]))
            p += (30 if titolo == intera else 12 if titolo.startswith(intera) else 0) + punti([w for w in tutte if w in DEBOLI], c)[1] / 10
            out.append((n, p, v))
    massimo = max((n for n, _, _ in out), default=0)
    return [v for _, _, v in sorted((x for x in out if x[0] == massimo), key=lambda x: -x[1])]
