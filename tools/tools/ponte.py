"""«Telefono» (prima «Ponte rapido»): il telefono e questo PC si passano foto, file, link e testo, senza app sul telefono.
Lo stesso servizio fa da telecomando per Mocha TV e, se lo accendi, per tutto il PC (tools/telecomando.py).

    mt.py telefono           la finestra «Telefono»: collega, manda file, chi può comandare il PC
    mt.py ponte              la stessa finestra (nome di prima)
    mt.py ponte scollega     ferma subito il telefono che comanda il PC, finché sul PC non dici «Consenti» (lo usa l'isola)
    mt.py ponte consenti ID  quel telefono può riprendere
    mt.py ponte webcam-ferma il telefono smette di fare da webcam (lo usa l'isola)
    mt.py ponte servizio     il servizio (mochaglass-ponte.service)

Come è protetto:
  - ascolta solo sull'indirizzo della rete di casa che hai scelto, e risponde solo a chi è nella stessa rete;
  - si entra inquadrando un codice sullo schermo: vale una volta, per due minuti. La chiave sta nella parte
    dell'indirizzo dopo «#», che il telefono non spedisce mai;
  - ogni messaggio fra la pagina e il PC è cifrato e firmato (ChaCha20-Poly1305) e non si può ripetere;
  - fa eccezione il comando «Condividi» dell'iPhone, che non sa cifrare: usa un indirizzo segreto, che esiste
    solo se lo crei, e si annulla togliendo il telefono;
  - la pagina della webcam è in https sulla stessa porta (Safari dà la fotocamera solo così), con un certificato
    fatto da questo PC; il video va dal telefono al PC cifrato, e parte solo se lo avvii dal telefono;
  - una password copiata non viene mai mandata al telefono; quello che scrivi dal telefono non finisce nei registri.
"""
import base64
import ipaddress
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

import core
sys.path.append(os.path.abspath(__file__ + "/../../../mochaglass-lingue"))
from lingua import LINGUA, cartella_mocha, trad  # noqa: E402

PORTA = 47811
CONF = os.path.join(core.CONF, "ponte.json")
PAGINE = os.path.join(core.HERE, "telefono")
UNITA = "mochaglass-ponte.service"
SCHERMO = "mochaglass-iphonepad.service"
CERTO = os.path.join(core.CONF, "ponte-https.pem")
CODICE_VALE = 120                       # secondi
ICONA_VALE = 900                        # il codice dentro l'icona sulla schermata Home entra da solo una volta, entro questo tempo; dopo serve «Consenti» sul PC
PEZZO = 1024 * 1024                     # i file viaggiano a pezzi da 1 MB
MASSIMO = 4 * 1024 ** 3                 # un file solo, 4 GB
TESTO_MAX = 1024 * 1024


def sock_path():
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/%d" % os.getuid()), "mochaglass-ponte.sock")


# ------------------------------------------------------------------ messaggi cifrati (testati)
def b64(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def unb64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def impacca(testa, corpo=b""):
    t = json.dumps(testa, ensure_ascii=False).encode()
    return len(t).to_bytes(4, "little") + t + corpo


def spacca(b):
    n = int.from_bytes(b[:4], "little")
    if n > len(b) - 4:
        raise ValueError(trad("messaggio corto"))
    return json.loads(b[4:4 + n]), b[4 + n:]


def _aead(chiave):
    from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
    return ChaCha20Poly1305(chiave)


def cifra(chiave, verso, testa, corpo=b"", nonce=None):
    """verso: legge il messaggio alla direzione (e la risposta alla sua domanda)."""
    nonce = nonce or secrets.token_bytes(12)
    return nonce + _aead(chiave).encrypt(nonce, impacca(testa, corpo), verso)


def decifra(chiave, verso, busta):
    return spacca(_aead(chiave).decrypt(busta[:12], busta[12:], verso))


class Finestra:
    """Numeri di messaggio già visti: ognuno vale una volta sola, anche se arrivano fuori ordine."""
    def __init__(self, largo=256):
        self.max, self.visti, self.largo = 0, set(), largo

    def nuovo(self, n):
        if not isinstance(n, int) or isinstance(n, bool) or n <= 0 or n <= self.max - self.largo or n in self.visti:
            return False
        self.visti.add(n)
        self.max = max(self.max, n)
        self.visti = {x for x in self.visti if x > self.max - self.largo}
        return True


# ------------------------------------------------------------------ cosa è arrivato (testato)
def tipo_file(inizio, dichiarato=""):
    """Estensione dai primi byte: i Comandi rapidi non sempre mandano un nome."""
    for firma, est in ((b"\xff\xd8\xff", "jpg"), (b"\x89PNG\r\n", "png"), (b"GIF8", "gif"), (b"%PDF", "pdf"), (b"PK\x03\x04", "zip"),
                       (b"ID3", "mp3"), (b"bplist00", "plist")):
        if inizio.startswith(firma):
            return est
    if inizio[:4] == b"RIFF" and inizio[8:12] == b"WEBP":
        return "webp"
    if inizio[4:8] == b"ftyp":
        m = inizio[8:12]
        return "heic" if m in (b"heic", b"heix", b"mif1", b"msf1", b"hevc") else "avif" if m == b"avif" else "mov" if m == b"qt  " else "m4a" if m == b"M4A " else "mp4"
    import mimetypes
    d = dichiarato.split(";")[0].strip().lower()
    return (mimetypes.guess_extension(d) or "").lstrip(".") if d and d != "application/octet-stream" else ""


def solo_link(t):
    """Il link se il testo è solo un link (anche dentro un .url o un .webloc), altrimenti ""."""
    t = t.strip()
    if re.fullmatch(r"https?://[^\s<>\"]+", t):
        return t
    if len(t) < 4000 and (t.startswith("[InternetShortcut]") or "<plist" in t):
        m = re.search(r"(?:URL=|<string>)(https?://[^\s<]+)", t)
        if m:
            import html
            return html.unescape(m.group(1))
    return ""


def nome_sicuro(n):
    """Solo il nome, senza cartelle né caratteri strani, mai nascosto e mai troppo lungo."""
    n = re.sub(r"[\x00-\x1f\x7f/\\]", "_", os.path.basename((n or "").replace("\\", "/"))).strip().lstrip(".")
    base, est = os.path.splitext(n)
    while len((base + est).encode()) > 180 and base:
        base = base[:-1]
    return (base + est).strip()


def posto(cartella, nome):
    base, est = os.path.splitext(nome)
    p, i = os.path.join(cartella, nome), 2
    while os.path.lexists(p):
        p, i = os.path.join(cartella, "%s (%d)%s" % (base, i, est)), i + 1
    return p


def parti_modulo(percorso, tipo):
    """multipart/form-data da un file su disco -> [(campo, nome del file o None, tipo, inizio, fine)]."""
    import mmap
    m = re.search(r'boundary="?([^";]+)"?', tipo)
    if not m or not os.path.getsize(percorso):
        return []
    sep, out = b"--" + m.group(1).encode(), []
    with open(percorso, "rb") as fh, mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as mm:
        i = mm.find(sep)
        while i >= 0 and len(out) < 100:
            i += len(sep)
            if mm[i:i + 2] == b"--":
                break
            t = mm.find(b"\r\n\r\n", i)
            j = mm.find(b"\r\n" + sep, t + 2) if t >= 0 else -1
            if t < 0 or j < 0 or t - i > 8192:
                break
            testa = mm[i:t].decode("utf-8", "replace")
            campo = re.search(r'[; ]name="([^"]*)"', testa)
            nome = re.search(r"filename\*=(?:utf-8|UTF-8)''([^\r\n;]+)", testa)
            nome = unquote(nome.group(1)) if nome else (re.search(r'filename="([^"]*)"', testa) or [None, None])[1]
            ct = re.search(r"(?im)^content-type:\s*(.+?)\s*$", testa)
            out.append((campo.group(1) if campo else "", nome, ct.group(1) if ct else "", t + 4, max(t + 4, j)))
            i = j + 2
    return out


def nome_telefono(ua):
    for r, n in ((r"iPhone", "iPhone"), (r"iPad", "iPad"), (r"Android", "Android")):
        if re.search(r, ua or ""):
            return n
    return trad("Telefono")


def host_ammesso(host, indirizzi, nome):
    """Solo il nostro indirizzo o il nostro nome: un sito che fa puntare il suo nome qui non passa."""
    h = (host or "").lower()
    h = h[:-len(":%d" % PORTA)] if h.endswith(":%d" % PORTA) else h
    return h.rstrip(".") in {str(i) for i in indirizzi} | {nome.lower()}


def fa_certificato(nome, indirizzi):
    """Chiave e certificato per la pagina della webcam, firmati da soli. -> PEM"""
    import datetime
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    k = ec.generate_private_key(ec.SECP256R1())
    n = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Mocha OS")])
    ora = datetime.datetime.now(datetime.timezone.utc)
    san = ([x509.DNSName(nome)] if nome else []) + [x509.IPAddress(ipaddress.ip_address(i)) for i in indirizzi]
    c = (x509.CertificateBuilder().subject_name(n).issuer_name(n).public_key(k.public_key()).serial_number(x509.random_serial_number())
         .not_valid_before(ora - datetime.timedelta(days=1)).not_valid_after(ora + datetime.timedelta(days=800))
         .add_extension(x509.SubjectAlternativeName(san), False).add_extension(x509.BasicConstraints(ca=False, path_length=None), True)
         .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]), False).sign(k, hashes.SHA256()))
    return (k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
            + c.public_bytes(serialization.Encoding.PEM))


def certificato_vale(pem, nome):
    """Si rifà solo se scade o se il PC cambia nome: ogni certificato nuovo rimette l'avviso di Safari."""
    import datetime
    from cryptography import x509
    try:
        c = x509.load_pem_x509_certificate(pem)
        nomi = c.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
        return c.not_valid_after_utc - datetime.datetime.now(datetime.timezone.utc) > datetime.timedelta(days=30) and (not nome or nome in nomi)
    except (ValueError, x509.ExtensionNotFound):
        return False


def sicuro(nome, indirizzi):
    """Il contesto https, col certificato di questo PC."""
    try:
        with open(CERTO, "rb") as fh:
            ok = certificato_vale(fh.read(), nome)
    except OSError:
        ok = False
    if not ok:
        os.makedirs(core.CONF, exist_ok=True)
        fd = os.open(CERTO + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(fa_certificato(nome, indirizzi))
        os.replace(CERTO + ".tmp", CERTO)
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    c.minimum_version = ssl.TLSVersion.TLSv1_2
    c.load_cert_chain(CERTO)
    return c


# ------------------------------------------------------------------ rete e firewall
def reti():
    """Reti di casa collegate adesso: [{uuid, nome, dev, ip, rete}]."""
    def out(*a):
        try:
            return subprocess.run(a, capture_output=True, text=True, timeout=5, env=dict(os.environ, LC_ALL="C")).stdout
        except (OSError, subprocess.SubprocessError):
            return ""
    attive = {}
    for r in out("nmcli", "-t", "-f", "UUID,TYPE,DEVICE,NAME", "connection", "show", "--active").splitlines():
        u, t, d, n = (re.split(r"(?<!\\):", r, maxsplit=3) + [""] * 4)[:4]
        if t in ("802-11-wireless", "802-3-ethernet"):
            attive[d] = (u, n.replace("\\:", ":"))
    ris = []
    try:
        for i in json.loads(out("ip", "-j", "-4", "addr") or "[]"):
            for a in i.get("addr_info", []):
                if i["ifname"] in attive and ipaddress.ip_address(a["local"]).is_private:
                    u, n = attive[i["ifname"]]
                    ris.append({"uuid": u, "nome": n, "dev": i["ifname"], "ip": a["local"],
                                "rete": str(ipaddress.ip_interface("%s/%d" % (a["local"], a["prefixlen"])).network)})
    except (ValueError, KeyError):
        pass
    return ris


def nome_rete():
    """Il nome con cui il telefono trova questo PC anche se cambia indirizzo («mocha-os.local»), o ""."""
    try:
        r = subprocess.run(["busctl", "call", "--json=short", "org.freedesktop.Avahi", "/", "org.freedesktop.Avahi.Server", "GetHostNameFqdn"],
                           capture_output=True, text=True, timeout=3)
        return json.loads(r.stdout)["data"][0] if r.returncode == 0 else ""
    except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError):
        return ""


def _zona(dev):
    r = subprocess.run(["firewall-cmd", "--get-zone-of-interface=" + dev], capture_output=True, text=True, timeout=5)
    if r.returncode == 0:
        return r.stdout.strip()
    return subprocess.run(["firewall-cmd", "--get-default-zone"], capture_output=True, text=True, timeout=5).stdout.strip()


def regola(rete):
    n = ipaddress.ip_network(rete)
    return 'rule family="ipv4" source address="%s" port port="%d" protocol="tcp" accept' % (n, PORTA)


def porta_aperta(r):
    if not shutil.which("firewall-cmd"):
        return True
    try:
        q = lambda *a: subprocess.run(["firewall-cmd"] + list(a), capture_output=True, text=True, timeout=5)
        if subprocess.run(["systemctl", "is-active", "firewalld"], capture_output=True, timeout=5).returncode != 0:                 # firewall spento
            return True
        z = "--zone=" + _zona(r["dev"])
        return any(q(z, x).returncode == 0 for x in ("--query-rich-rule=" + regola(r["rete"]), "--query-port=%d/tcp" % PORTA))
    except (OSError, subprocess.SubprocessError):
        return True


def comando_porta(r, zona):
    """Apre la porta solo per la rete di casa. Una password sola per le due regole (adesso e per sempre)."""
    if not re.fullmatch(r"[\w-]+", zona):
        raise ValueError("zona")
    a = "firewall-cmd --zone=%s --add-rich-rule='%s'" % (zona, regola(r["rete"]))
    return ["pkexec", "/bin/sh", "-c", a + " && " + a.replace("firewall-cmd", "firewall-cmd --permanent", 1)]


def apri_porta(r=None):
    """La chiama la finestra o Mocha TV, mai il servizio. -> (riuscito, frase)"""
    r = r or next(iter(reti()), None)
    if not r:
        return False, trad("Nessuna rete collegata")
    p = subprocess.run(comando_porta(r, _zona(r["dev"])), capture_output=True, text=True, timeout=300)
    if p.returncode in (126, 127):
        return False, trad("Porta non aperta: serve la password")
    return (True, "") if p.returncode == 0 else (False, trad("Il firewall non ha accettato la regola"))


# ------------------------------------------------------------------ appunti
def _tipi():
    try:
        return subprocess.run(["wl-paste", "--list-types"], capture_output=True, text=True, timeout=3).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return []


def appunti():
    """Quello che hai copiato: {tipo: testo|immagine|file|segreto|vuoto, testo|dati|file}"""
    tipi = _tipi()
    if "x-kde-passwordManagerHint" in tipi:
        return {"tipo": "segreto"}
    from tools import island
    file = [f for f in island.clipboard_files() if os.path.isfile(f)]
    if file:
        return {"tipo": "file", "file": file}
    if any(t.startswith("text/plain") or t in ("UTF8_STRING", "STRING") for t in tipi):
        t = subprocess.run(["wl-paste", "--no-newline", "--type", "text"], capture_output=True, timeout=5).stdout[:TESTO_MAX].decode("utf-8", "replace")
        return {"tipo": "testo", "testo": t} if t.strip() else {"tipo": "vuoto"}
    if "image/png" in tipi:
        return {"tipo": "immagine", "dati": subprocess.run(["wl-paste", "--type", "image/png"], capture_output=True, timeout=10).stdout}
    return {"tipo": "vuoto"}


def copia(testo):
    subprocess.run(["wl-copy"], input=testo, text=True, timeout=5)


def cartella():
    d = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True).stdout.strip() or os.path.join(core.HOME, "Scaricati")
    return cartella_mocha(d, "Dal telefono")


# ------------------------------------------------------------------ il servizio
class Rifiuto(Exception):
    pass


class Ponte:
    def __init__(self):
        self.lock = threading.RLock()
        self.conf = {"attivo": False, "telecomando": False, "reti": [], "dispositivi": []}
        self.conf.update(core.load_json(CONF, {}))
        self.codici = {}                 # codice in attesa: id -> {chiave, scade, ospite, chi}
        self.ospiti = {}                 # telefoni che fanno solo da telecomando, finché Mocha TV è aperta
        self.sessioni = {}               # id del telefono -> {sessione: Finestra}
        self.carichi = {}                # file in arrivo
        self.scarichi = {}               # file offerti al telefono: codice -> percorso
        self.server = {}                 # indirizzo -> server
        self.reti_ora = []
        self.nome = ""
        self.tv = None                   # collegamento con Mocha TV
        self.tv_stato = {}
        self.tv_novita = threading.Condition(self.lock)
        self.tv_n = 1
        self.clienti = set()
        self.arrivati = []
        self.timer = None
        self.bus = None
        self.mani = None                 # il Telecomando del PC, creato la prima volta che serve
        self.avvisi = threading.Lock()
        self.mani_id = None              # quale telefono lo sta usando
        self.chiedendo = False           # KDE sta chiedendo il permesso
        self.visti = {}                  # id del telefono -> quando si è fatto vivo
        self.domande = {}                # id del telefono -> quando ha chiesto di riprendere
        self.cam = None                  # il telefono che fa da webcam: {id, nome, p, sdp, vivo}
        self.cam_lock = threading.Lock()                         # una partenza alla volta
        self.tls = {}                    # indirizzo -> contesto https
        self.mandati = []                # file scelti sul PC, in attesa: (percorso, telefono), con «» li prende il primo che arriva

    # ---- configurazione
    def salva(self):
        os.makedirs(core.CONF, exist_ok=True)
        fd = os.open(CONF + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)       # ci sono le chiavi: solo per te
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w") as fh:
            json.dump(self.conf, fh, indent=1, ensure_ascii=False)
        os.replace(CONF + ".tmp", CONF)

    def dispositivo(self, ident):
        d = self.ospiti.get(ident) or next((d for d in self.conf["dispositivi"] if d["id"] == ident), None)
        if d:
            return d
        d = next((d for d in self.conf["dispositivi"] if isinstance(d.get("cam"), dict) and d["cam"]["id"] == ident), None)
        return dict(d["cam"], nome=d["nome"], di=d["id"]) if d else None

    def accesso_webcam(self, d):
        """La pagina della webcam ha una chiave sua, che apre solo la webcam: niente file, appunti o telecomando. Cade col telefono."""
        with self.lock:
            if not isinstance(d.get("cam"), dict):
                d["cam"] = {"id": secrets.token_hex(8), "chiave": b64(secrets.token_bytes(32))}
                self.salva()
            return d["cam"]

    def rete_di_casa(self, ip):
        """La rete collegata a cui appartiene questo indirizzo del PC è fra quelle scelte?"""
        r = next((r for r in self.reti_ora if r["ip"] == ip), None)
        return bool(r) and any(x["uuid"] == r["uuid"] for x in self.conf["reti"])

    # ---- abbinamento
    def codice(self, ospite, ip=None, numerico=False, comanda=True):
        with self.lock:
            adesso = time.time()
            self.codici = {k: v for k, v in self.codici.items() if v["scade"] > adesso and (v["ospite"] != ospite or "dato" in v)}
            ident, chiave = secrets.token_hex(8), secrets.token_bytes(32)
            self.codici[ident] = {"chiave": chiave, "scade": adesso + CODICE_VALE, "ospite": ospite, "comanda": comanda}
            ip = ip or (next(iter(self.server), None))
            if not ip:
                return ""
            host = ip if numerico or not self.nome else self.nome
            return "http://%s:%d/#a=%s.%s" % (host, PORTA, ident, b64(chiave))

    def codice_webcam(self, ident, numerico=False):
        """Il codice che apre la pagina della webcam su un telefono già abbinato: resta lui, non ne nasce un altro."""
        with self.lock:
            d = self.dispositivo(ident)
            ip = next(iter(self.server), "")
            host = ip if numerico else self.nome or ip
            if not d or d.get("ospite") or d.get("di") or not host or not self.conf["attivo"]:
                return ""
            adesso = time.time()
            self.codici = {k: v for k, v in self.codici.items() if v["scade"] > adesso and ("per" not in v or "dato" in v)}
            k, chiave = secrets.token_hex(8), secrets.token_bytes(32)
            self.codici[k] = {"chiave": chiave, "scade": adesso + CODICE_VALE, "ospite": False, "per": ident}
            return "https://%s:%d/webcam#a=%s.%s" % (host, PORTA, k, b64(chiave))

    def codice_icona(self, d):
        """L'icona sulla Home dell'iPhone ha una memoria sua, separata da Safari: questo codice le passa lo stesso abbinamento.
        Resta riconosciuto finché il telefono non viene tolto, anche dopo un riavvio; ma da solo entra una volta sola."""
        with self.lock:
            i = d.get("icona")
            if not isinstance(i, dict):
                i = d["icona"] = {"id": secrets.token_hex(8), "chiave": b64(secrets.token_bytes(32))}
            i["libera"] = int(time.time()) + ICONA_VALE
            self.salva()
            return "%s.%s" % (i["id"], i["chiave"])

    def di_icona(self, ident):
        """Il telefono a cui appartiene questo codice dell'icona."""
        return next((d for d in self.conf["dispositivi"] if isinstance(d.get("icona"), dict) and d["icona"]["id"] == ident), None)

    def abbina_icona(self, d, testa):
        """-> l'abbinamento, o «attesa» finché dal PC non dici «Consenti»."""
        i, adesso = d["icona"], int(time.time())
        if i.get("libera", 0) > adesso:
            i["libera"] = min(i["libera"], adesso + 120)       # se la risposta si perde per strada può richiederla
            self.salva()
            return {"id": d["id"], "k": d["chiave"], "ospite": False, "pc": socket.gethostname()}
        quale = "icona-" + d["id"]
        if testa.get("chiedi") and adesso - self.domande.get(quale, 0) > 15:
            self.domande[quale] = adesso
            self.isola({"tipo": "consenti", "da": d["nome"], "id": quale, "icona": True})
        return {"attesa": True}

    def abbina(self, ident, testa, ua):
        c = self.codici.get(ident)
        if not c or c["scade"] < time.time():
            raise Rifiuto("codice")
        chi = str(testa.get("chi") or "")
        if "dato" in c:                                   # vale una volta sola; la stessa pagina può richiedere una risposta persa
            d = self.dispositivo(c["dato"]) if chi and chi == c["chi"] else None
            if not d:
                raise Rifiuto("codice")
            return d, c["chiave"]
        if "per" in c:                                    # la pagina della webcam di un telefono già abbinato
            d = self.dispositivo(c["per"])
            if not d:
                raise Rifiuto("codice")
            a = self.accesso_webcam(d)
            c["dato"], c["chi"] = a["id"], chi
            return a, c["chiave"]
        gia = testa.get("gia") if isinstance(testa.get("gia"), dict) else {}
        d = next((d for d in self.conf["dispositivi"] if d["id"] == gia.get("id") and secrets.compare_digest(d["chiave"].encode(), str(gia.get("k")).encode())), None)
        if d and not c["ospite"]:                         # è lo stesso telefono che inquadra di nuovo, non uno nuovo
            c["dato"], c["chi"] = d["id"], chi
            d["comanda"] = c.get("comanda", True)
            if d["comanda"]:
                d.pop("fermo", None)
            self.salva()
            self.avvisa({"op": "abbinato", "nome": d["nome"], "ospite": False})
            self.isola({"tipo": "abbinato", "da": d["nome"]})
            return d, c["chiave"]
        d = {"id": secrets.token_hex(8), "chiave": b64(secrets.token_bytes(32)), "nome": nome_telefono(ua), "quando": int(time.time())}
        if c["ospite"]:
            if not self.tv:
                raise Rifiuto("tv")
            d["ospite"] = True
            self.ospiti[d["id"]] = d
        else:
            nomi = {x["nome"] for x in self.conf["dispositivi"]}
            base, i = d["nome"], 2
            while d["nome"] in nomi:
                d["nome"], i = "%s %d" % (base, i), i + 1
            d["comanda"] = c.get("comanda", True)
            self.conf["dispositivi"].append(d)
            self.salva()
        c["dato"], c["chi"] = d["id"], chi
        self.avvisa({"op": "abbinato", "nome": d["nome"], "ospite": c["ospite"]})
        if not c["ospite"]:
            self.isola({"tipo": "abbinato", "da": d["nome"]})
        self.telefoni_alla_tv()
        return d, c["chiave"]

    def togli(self, ident):
        with self.lock:
            via = next((d for d in self.conf["dispositivi"] if d["id"] == ident), {})
            self.conf["dispositivi"] = [d for d in self.conf["dispositivi"] if d["id"] != ident]
            for i in (ident, (via.get("cam") or {}).get("id")):
                self.sessioni.pop(i, None)
            self.mandati = [x for x in self.mandati if x[1] != ident]        # quello che aspettava lui non va a un altro
            self.salva()
        if self.cam and self.cam["id"] == ident:
            self.webcam_ferma()
        if self.mani:                                        # chi non è stato tolto si ricollega da solo al prossimo tocco
            self.mani.chiudi()
        self.telefoni_alla_tv()

    # ---- messaggi della pagina
    def messaggio(self, busta, ua, ip):
        """Una busta cifrata -> risposta cifrata."""
        ident = busta[:16].decode("ascii", "replace")
        corpo = busta[16:]
        if len(corpo) < 32:
            raise Rifiuto("corto")
        with self.lock:
            in_attesa = self.codici.get(ident)
            d = None if in_attesa else self.dispositivo(ident)
        if in_attesa:
            testa, _ = decifra(in_attesa["chiave"], b"tel" + ident.encode(), corpo)
            if testa.get("op") != "abbina":
                raise Rifiuto("op")
            with self.lock:
                d, chiave = self.abbina(ident, testa, ua)
            return cifra(chiave, b"pc" + corpo[:12], {"id": d["id"], "k": d["chiave"], "ospite": bool(d.get("ospite")), "pc": socket.gethostname()})
        i = None if d else self.di_icona(ident)
        if i:
            chiave = unb64(i["icona"]["chiave"])
            testa, _ = decifra(chiave, b"tel" + ident.encode(), corpo)
            if testa.get("op") != "abbina":
                raise Rifiuto("op")
            if not self.conf["attivo"] or not self.rete_di_casa(ip):
                raise Rifiuto("rete")
            with self.lock:
                r = self.abbina_icona(i, testa)
            return cifra(chiave, b"pc" + corpo[:12], r)
        if not d:
            raise Rifiuto("sconosciuto")
        chiave = unb64(d["chiave"])
        testa, dati = decifra(chiave, b"tel" + ident.encode(), corpo)
        if not d.get("ospite") and not self.rete_di_casa(ip):
            raise Rifiuto("rete")
        self.visti[d.get("di") or ident] = time.time()
        fuori = b""
        if testa.get("op") == "ciao":
            s = secrets.token_hex(8)
            with self.lock:
                ss = self.sessioni.setdefault(ident, {})
                ss[s] = Finestra()
                while len(ss) > 8:                         # le più vecchie se ne vanno
                    ss.pop(next(iter(ss)))
            r = {"s": s, "ospite": bool(d.get("ospite")), "pc": socket.gethostname(), "nome": d["nome"], "accento": core.accent(), "tv": bool(self.tv), "webcam": self.webcam_stato()["driver"]}
        else:
            with self.lock:
                f = self.sessioni.get(ident, {}).get(testa.get("s"))
                if f is None:
                    r = {"errore": "sessione"}
                elif not f.nuovo(testa.get("n")):
                    raise Rifiuto("ripetuto")
                else:
                    r = None
            if r is None:
                r = self.esegui(d, testa, dati)
                if isinstance(r, tuple):
                    r, fuori = r
        return cifra(chiave, b"pc" + corpo[:12], r, fuori)

    def esegui(self, d, t, dati):
        op = t.get("op")
        if d.get("di") and op != "webcam":                   # la chiave della webcam non apre altro
            raise Rifiuto("webcam")
        # ---- telecomando
        if op == "tv":                                      # aspetta una novità (al massimo 20 secondi)
            fine = time.time() + 20
            with self.lock:
                while self.tv_n == t.get("visto") and time.time() < fine:
                    self.tv_novita.wait(fine - time.time())
                return {"n": self.tv_n, "aperta": bool(self.tv), "stato": self.tv_stato, "modo": self.modo(d),
                        "mandati": 0 if d.get("ospite") else len(self.per(d))}
        if op == "comando":
            c = {k: t[k] for k in ("tasto", "testo", "invio", "dx", "dy", "clic", "scorri", "volume", "pulisci", "cancella") if k in t}
            # la pagina dice a chi crede di parlare: se intanto è cambiato (Mocha TV chiusa o coperta) il testo non finisce altrove
            modo = self.modo(d)
            if t.get("per", "tv") != modo:
                return {"ok": False, "perche": modo if modo in ("spento", "fermo") else "cambiato"}
            if modo == "pc":
                return self.al_pc(dict(c, **({"destro": True} if t.get("destro") is True else {})), d)
            return {"ok": self.alla_tv(dict(c, op="comando"))}
        if d.get("ospite"):
            raise Rifiuto("ospite")
        # ---- ponte
        if not self.conf["attivo"]:                          # l'ascolto è aperto solo per Mocha TV
            raise Rifiuto("spento")
        if op == "testo":
            self.arriva_testo(str(t.get("testo", ""))[:TESTO_MAX], d["nome"])
            return {"ok": True}
        if op == "file":
            return self.pezzo(d, t, dati)
        if op == "guarda":                                   # cosa c'è da prendere sul PC
            return self.offerta(t.get("solo") is True, d)
        if op == "prendi":
            p = self.scarichi.get(t.get("file"))
            if not p or not os.path.isfile(p):
                return {"errore": trad("Il file non c'è più")}
            da = max(0, int(t.get("da", 0)))
            with open(p, "rb") as fh:
                fh.seek(da)
                b = fh.read(PEZZO)
            if da + len(b) >= os.path.getsize(p) and p in self.per(d):       # preso tutto: non è più in attesa
                with self.lock:
                    self.mandati = [x for x in self.mandati if x[0] != p or x[1] not in ("", d["id"])]
                self.novita()
            return {"ok": True}, b
        if op == "icona":
            return {"codice": self.codice_icona(d)}
        if op == "chiedi":                                   # fermato con «Scollega»: chiede di riprendere, decide il PC
            if self.modo(d) == "fermo" and time.time() - self.domande.get(d["id"], 0) > 15:
                self.domande[d["id"]] = time.time()
                self.isola({"tipo": "consenti", "da": d["nome"], "id": d["id"]})
            return {"ok": True}
        if op == "webcam-accesso":                           # la pagina normale passa a quella in https solo questa chiave
            a = self.accesso_webcam(d)
            return {"id": a["id"], "k": a["chiave"]}
        if op == "webcam":
            return self.webcam(d, t)
        if op == "condividi":                                # l'indirizzo segreto per i Comandi rapidi
            comando = comando_pronto()
            if t.get("guarda") and not comando:               # aprire la sezione da solo non crea l'indirizzo
                return {"comando": ""}
            with self.lock:
                if not d.get("segreto") or t.get("nuovo"):
                    d["segreto"] = b64(secrets.token_bytes(24))
                    self.salva()
            return {"segreto": d["segreto"], "comando": comando}
        raise Rifiuto("op")

    # ---- il telefono come webcam
    def webcam_scelte(self):
        c = self.conf.get("webcam")
        c = c if isinstance(c, dict) else {}
        return {"camera": "anteriore" if c.get("camera") == "anteriore" else "posteriore", "sfoca": c.get("sfoca") is True}

    def webcam_scegli(self, camera=None, sfoca=None):
        """Dalla finestra o dal telefono: quale fotocamera, e se sfocare lo sfondo. Vale subito e resta per la prossima volta."""
        with self.lock:
            c = self.webcam_scelte()
            if camera in ("anteriore", "posteriore"):
                c["camera"] = camera
            if isinstance(sfoca, bool):
                c["sfoca"] = sfoca
            self.conf["webcam"] = c
            self.salva()
            self.webcam_errore = ""
            if self.cam and isinstance(sfoca, bool):
                self.webcam_di(self.cam, {"sfoca": sfoca})       # dentro il lucchetto: l'ultima scelta è anche l'ultima che arriva
        self.novita()

    def webcam_di(self, cam, m):
        try:
            with cam["lock"]:
                cam["p"].stdin.write(json.dumps(m) + "\n")
                cam["p"].stdin.flush()
        except (OSError, ValueError):
            pass

    def webcam_ferma(self, cam=None):
        with self.lock:
            cam = cam or self.cam
            if not cam:
                return
            if self.cam is cam:
                self.cam = None
                self.webcam_segno("")
        self.webcam_di(cam, {"fine": True})
        try:
            cam["p"].wait(4)
        except subprocess.TimeoutExpired:
            cam["p"].kill()
        self.novita()

    def webcam_segui(self, cam):
        """Ascolta il programma che riceve il video, finché vive."""
        for riga in cam["p"].stdout:
            try:
                m = json.loads(riga)
            except ValueError:
                continue
            if m.get("sdp") or m.get("errore"):
                cam["risposta"] = cam["risposta"] or m
                cam["pronta"].set()
            if m.get("errore"):
                cam["errore"] = m["errore"]
                self.webcam_errore = m["errore"]
            if m.get("stato") in ("ferma", "failed") and self.cam is cam:
                self.webcam_errore = "ferma"
            if m.get("stato") == "immagini":
                with self.lock:
                    if self.cam is not cam:
                        continue
                    cam["vivo"] = True
                    self.webcam_segno(cam["nome"])
                self.isola({"tipo": "webcam", "da": cam["nome"]})
                self.novita()
        cam["p"].wait()
        cam["pronta"].set()
        with self.lock:
            if self.cam is cam:
                self.cam = None
                self.webcam_segno("")
        self.novita()

    webcam_errore = ""

    def webcam_segno(self, nome):
        """Finché c'è questo file, l'isola mostra che il telefono fa da webcam, con «Ferma»."""
        f = segno_webcam()
        try:
            if nome:
                with open(f, "w") as fh:
                    fh.write(nome)
            elif os.path.exists(f):
                os.remove(f)
        except OSError:
            pass

    def webcam(self, d, t):
        fa = t.get("fa")
        chi = d.get("di") or d["id"]
        mia = lambda: bool(self.cam and self.cam["id"] == chi and self.cam["pagina"] == t.get("pagina"))
        if fa == "inizia":
            from tools import webcam
            if not webcam.dispositivo():
                return {"errore": "driver"}
            with self.cam_lock:
                self.webcam_ferma()                          # una sola alla volta: l'ultima che lo chiede vince
                with self.lock:                              # intanto il telefono può essere stato tolto, o tutto spento
                    if not self.conf["attivo"] or not self.dispositivo(d["id"]):
                        raise Rifiuto("tolto")
                    cam = self.webcam_parti(chi, d["nome"], t.get("pagina"))
                    self.webcam_di(cam, {"sfoca": self.webcam_scelte()["sfoca"]})
                    self.webcam_di(cam, {"sdp": str(t.get("sdp", ""))[:100000]})
                threading.Thread(target=self.webcam_segui, args=(cam,), daemon=True).start()
                cam["pronta"].wait(12)
                r = cam["risposta"] or {"errore": "accordo"}
                if r.get("errore"):
                    self.webcam_ferma(cam)
                return r
        if fa == "ferma":
            if mia():
                self.webcam_ferma()
            return {"ok": True}
        if fa == "scegli":
            self.webcam_scegli(t.get("camera"), t.get("sfoca"))
        elif fa == "ascolta":                                # aspetta una novità (al massimo 20 secondi)
            fine = time.time() + 20
            with self.lock:
                while self.tv_n == t.get("visto") and time.time() < fine:
                    self.tv_novita.wait(fine - time.time())
        from tools import webcam
        return dict(self.webcam_scelte(), n=self.tv_n, mia=mia(), vivo=mia() and self.cam["vivo"], errore=self.webcam_errore,
                    driver=bool(webcam.dispositivo()), puoSfocare=webcam.puo_sfocare(), codec=self.webcam_codec())

    def webcam_codec(self):
        if not getattr(self, "_codec", ""):
            r = subprocess.run([sys.executable, os.path.join(core.HERE, "mt.py"), "webcam-motore", "codec"], capture_output=True, text=True)
            self._codec = r.stdout.strip() if r.stdout.strip() in ("H264", "VP8") else "VP8"
        return self._codec

    def webcam_parti(self, chi, nome, pagina):
        self.webcam_errore = ""
        # fuori dal servizio, così la memoria del video non conta nel suo limite; se il servizio cade, si ferma da sola
        p = subprocess.Popen(["systemd-run", "--user", "--scope", "--quiet", "--collect", "-p", "MemoryMax=1G",
                              sys.executable, os.path.join(core.HERE, "mt.py"), "webcam-motore"],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, start_new_session=True)
        self.cam = {"id": chi, "nome": nome, "pagina": pagina, "p": p, "lock": threading.Lock(), "vivo": False,
                    "risposta": None, "pronta": threading.Event(), "errore": ""}
        return self.cam

    def webcam_stato(self):
        from tools import webcam
        cam = self.cam
        return dict(self.webcam_scelte(), driver=bool(webcam.dispositivo()), puoSfocare=webcam.puo_sfocare(), errore=self.webcam_errore,
                    attiva=bool(cam and cam["vivo"]), da=cam["nome"] if cam else "", id=cam["id"] if cam else "")

    # ---- telecomando del PC
    def modo(self, d):
        """A chi vanno i comandi: Mocha TV se è davanti, altrimenti il PC, ma solo dai telefoni abbinati e se l'hai acceso."""
        if d.get("ospite") or (self.tv and self.tv_stato.get("davanti") is not False):
            return "tv"
        if self.conf["attivo"] and self.conf.get("telecomando") and d.get("comanda", True):
            return "fermo" if d.get("fermo") else "pc"
        return "tv" if self.tv else "spento"

    def al_pc(self, c, d):
        with self.lock:
            self.prepara_mani()
            nuovo = self.mani_id != d["id"] or not self.mani.chi
        r = self.mani.esegui(c, d["nome"], lambda: self.modo(d) == "pc" and self.dispositivo(d["id"]) is d)
        if r.get("perche") == "spento" and self.modo(d) == "fermo":
            r["perche"] = "fermo"
        if r["ok"] is not False and nuovo:
            self.mani_id = d["id"]
            self.isola({"tipo": "telecomando", "da": d["nome"]})
        return r

    def prepara_mani(self):
        if self.mani is None:
            from tools import telecomando
            self.mani = telecomando.Telecomando(self.novita, lambda: self.telecomando(False))

    def novita(self):
        """Telecomando acceso, spento o in uso: lo sanno i telefoni e la finestra."""
        with self.lock:
            self.tv_n += 1
            self.tv_novita.notify_all()
        if self.clienti:
            def giro():
                with self.avvisi:                            # uno alla volta: l'ultimo che arriva è lo stato vero
                    self.avvisa(self.stato())
            threading.Thread(target=giro, daemon=True).start()

    def telecomando(self, acceso):
        """Accenderlo passa dalla domanda di KDE; spegnerlo è immediato e stacca chi lo sta usando."""
        if acceso:
            with self.lock:
                if self.chiedendo or not self.conf["attivo"]:
                    return
                self.chiedendo = True
                self.prepara_mani()
            self.novita()
            try:
                acceso = self.mani.permesso()
            finally:
                self.chiedendo = False
            if not acceso:
                self.avvisa({"op": "negato"})
        with self.lock:
            self.conf["telecomando"] = bool(acceso and self.conf["attivo"])
            if self.conf["telecomando"]:                     # l'hai appena riacceso dal PC: vale anche come «Consenti»
                for d in self.conf["dispositivi"]:
                    d.pop("fermo", None)
            self.salva()
        if not acceso:                                       # via anche il permesso: riaccenderlo richiede un nuovo sì
            if self.mani:
                self.mani.chiudi()
            from tools import telecomando
            telecomando.dimentica()
            telecomando.via_segno()
        self.novita()

    def comanda(self, ident, si):
        """Chi può comandare il PC, telefono per telefono. Il primo sì passa dalla domanda di KDE."""
        with self.lock:
            if not self.conf["attivo"]:
                return
            spento = not self.conf.get("telecomando")
            for d in self.conf["dispositivi"]:
                if d["id"] == ident:
                    d["comanda"] = si
                    d.pop("fermo", None)
                elif si and spento:                          # era spento per tutti: si accende solo per questo
                    d["comanda"] = False
            self.salva()
            ferma = not si and self.in_uso() == ident
        if ferma:
            self.mani.chiudi()
        if si and spento:
            return self.telecomando(True)
        self.novita()

    def in_uso(self):
        """Il telefono che ha in mano il collegamento adesso (i nomi sono unici), o None."""
        chi = self.mani.chi if self.mani else ""
        return next((d["id"] for d in self.conf["dispositivi"] if chi and d["nome"] == chi), None)

    def scollega(self):
        """«Scollega»: chi sta comandando si ferma subito e riprende solo con «Consenti» dal PC. Il permesso di KDE resta."""
        with self.lock:
            usa = self.in_uso()
            for d in self.conf["dispositivi"]:
                if d.get("comanda", True) and usa in (None, d["id"]):
                    d["fermo"] = True
            self.salva()
        if self.mani:
            self.mani.chiudi()
        self.novita()

    def consenti(self, ident):
        if ident.startswith("icona-"):                       # l'icona sulla Home ha perso la memoria: rientra una volta
            with self.lock:
                for d in self.conf["dispositivi"]:
                    if "icona-" + d["id"] == ident and isinstance(d.get("icona"), dict) and self.domande.pop(ident, None):
                        d["icona"]["libera"] = int(time.time()) + 120
                self.salva()
            return
        with self.lock:
            for d in self.conf["dispositivi"]:
                if d["id"] == ident:
                    d.pop("fermo", None)
            self.domande.pop(ident, None)
            self.salva()
        self.novita()

    def per(self, d):
        """I file che aspettano questo telefono: i suoi e quelli mandati senza scegliere a chi."""
        return list(dict.fromkeys(p for p, a in self.mandati if a in ("", d["id"])))

    def offri(self, file, a=""):
        """File scelti sul PC: il telefono li trova aprendo la pagina. `a`: solo quel telefono."""
        if a and not self.dispositivo(a):                    # tolto nel frattempo: meglio niente che a un altro
            return False
        with self.lock:
            for f in file:
                if isinstance(f, str) and os.path.isabs(f) and os.path.isfile(f) and (f, a) not in self.mandati:
                    self.mandati.append((f, a))
            self.mandati = self.mandati[-30:]
        self.novita()
        return True

    def ritira(self, a=""):
        """Hai cambiato idea: i file scelti non si possono più prendere. `a`: solo quelli che aspettano quel telefono."""
        with self.lock:
            via = [x for x in self.mandati if not a or x[1] in ("", a)]
            self.scarichi = {k: v for k, v in self.scarichi.items() if v not in {p for p, _a in via}}
            self.mandati = [x for x in self.mandati if x not in via]
        self.novita()

    def offerta(self, solo=False, d=None):
        """solo: soltanto i file scelti sul PC, senza guardare gli appunti."""
        a = {"tipo": "solo"} if solo else appunti()
        with self.lock:
            self.scarichi = {k: v for k, v in list(self.scarichi.items())[-60:]}

            def file(p):
                k = next((k for k, v in self.scarichi.items() if v == p), None) or secrets.token_hex(8)
                self.scarichi[k] = p
                return {"id": k, "nome": os.path.basename(p), "peso": os.path.getsize(p)}
            self.mandati = [x for x in self.mandati if os.path.isfile(x[0])]
            r = {"tipo": a["tipo"], "file": [], "scaffale": [], "mandati": [file(p) for p in (self.per(d) if d else [x[0] for x in self.mandati])]}
            if a["tipo"] == "testo":
                r["testo"] = a["testo"]
            elif a["tipo"] == "immagine":
                p = os.path.join(os.path.dirname(sock_path()), "mochaglass-ponte-appunti.png")
                with open(p, "wb") as fh:
                    os.fchmod(fh.fileno(), 0o600)
                    fh.write(a["dati"])
                r["file"] = [dict(file(p), nome=trad("Immagine copiata.png"))]
            elif a["tipo"] == "file":
                r["file"] = [file(p) for p in a["file"][:30]]
            from tools import island
            r["scaffale"] = [] if solo else [file(p) for p in core.load_json(island.SHELF, []) if os.path.isfile(p)][:30]
        return r

    def pezzo(self, d, t, dati):
        """Un file a pezzi, in ordine. Finché non è finito resta nascosto."""
        k, da, tot = (d["id"], str(t.get("file"))), int(t.get("da", 0)), int(t.get("peso", 0))
        if not 0 <= da <= tot <= MASSIMO or da + len(dati) > tot or len(dati) > PEZZO:
            raise Rifiuto("pezzo")
        if da == 0:
            self.vecchi_carichi()
            os.makedirs(cartella(), exist_ok=True)
            if shutil.disk_usage(cartella()).free < tot + 512 * 1024 ** 2:
                return {"errore": trad("Sul PC non c'è abbastanza spazio")}
            fd, p = tempfile.mkstemp(prefix=".in-arrivo-", dir=cartella())
            os.close(fd)
            self.carichi[k] = {"p": p, "ha": 0, "tot": tot, "nome": str(t.get("nome", "")), "quando": time.time()}
        c = self.carichi.get(k)
        if not c or c["ha"] != da or c["tot"] != tot:
            return {"errore": trad("Il trasferimento si è interrotto: riprova")}
        with open(c["p"], "ab") as fh:
            fh.write(dati)
        c["ha"] += len(dati)
        c["quando"] = time.time()
        if c["ha"] == tot:
            del self.carichi[k]
            self.arriva_file(c["p"], c["nome"], str(t.get("tipo", "")), d["nome"])
        return {"ok": True, "ha": c["ha"]}

    def vecchi_carichi(self):
        for k, c in list(self.carichi.items()):
            if time.time() - c["quando"] > 600:
                self.carichi.pop(k, None)
                try:
                    os.remove(c["p"])
                except OSError:
                    pass

    # ---- arrivi
    def arriva_testo(self, testo, da):
        testo = testo.strip("\ufeff\r\n")
        if not testo.strip():
            return
        link = solo_link(testo)
        copia(link or testo)
        self.isola({"tipo": "link" if link else "testo", "testo": link or testo, "da": da})

    def arriva_file(self, p, nome, tipo, da):
        """Un file finito: se è testo o un link diventa appunti, altrimenti va in Scaricati › Dal telefono."""
        with open(p, "rb") as fh:
            inizio = fh.read(64)
        nome = nome_sicuro(nome)
        est = os.path.splitext(nome)[1].lower()
        peso = os.path.getsize(p)
        if peso <= 64 * 1024 and (est in (".url", ".webloc") or (not nome and not tipo_file(inizio)) or (est == ".txt" and peso < 4096)):
            try:
                t = open(p, "rb").read().decode("utf-8")
                if solo_link(t) or not nome:
                    os.remove(p)
                    return self.arriva_testo(t, da)
            except UnicodeDecodeError:
                pass
        if not est:
            e = tipo_file(inizio, tipo)
            nome = (nome or trad("Dal telefono") + time.strftime(" %Y-%m-%d %H.%M.%S")) + ("." + e if e else "")
        with self.lock:
            fine = posto(cartella(), nome)
            os.chmod(p, 0o644)
            os.rename(p, fine)
        self.arrivati.append(fine)
        with self.lock:                                       # dieci foto insieme: una scheda sola
            if self.timer:
                self.timer.cancel()
            self.timer = threading.Timer(1.5, self.annuncia, (da,))
            self.timer.daemon = True
            self.timer.start()

    def annuncia(self, da):
        with self.lock:
            f, self.arrivati = self.arrivati, []
        if f:
            self.isola({"tipo": "file", "file": f, "da": da})

    def isola(self, ev):
        """L'isola ascolta questo segnale e mostra la scheda."""
        try:
            from gi.repository import Gio, GLib
            if self.bus is None:
                self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            self.bus.emit_signal(None, "/org/mochaos/Ponte", "org.mochaos.Ponte", "Arrivo", GLib.Variant("(s)", (json.dumps(ev),)))
            self.bus.flush_sync(None)
        except Exception as e:
            print("ponte: isola:", type(e).__name__, flush=True)

    # ---- Comandi rapidi: indirizzo segreto, senza cifratura
    def dal_segreto(self, s, ip):
        import hmac
        d = next((d for d in self.conf["dispositivi"] if d.get("segreto") and hmac.compare_digest(d["segreto"].encode(), s.encode())), None)
        if not d or not self.conf["attivo"] or not self.rete_di_casa(ip):
            raise Rifiuto("segreto")
        return d

    def modulo(self, p, tipo, d):
        """Il corpo di una richiesta dei Comandi rapidi, qualunque forma abbia."""
        if "multipart/form-data" in tipo:
            parti = parti_modulo(p, tipo)
            campi = {c: (a, b) for c, n, _t, a, b in parti if n is None}
            leggi = lambda a, b: open_range(p, a, min(b, a + TESTO_MAX))
            testo = leggi(*campi["testo"]).decode("utf-8", "replace") if "testo" in campi else ""
            file = [x for x in parti if x[1] is not None and x[4] > x[3]]
            uguale = len(file) == 1 and file[0][4] - file[0][3] <= TESTO_MAX and testo.strip() \
                and open_range(p, *file[0][3:]).decode("utf-8", "replace").strip() == testo.strip()
            if solo_link(testo) or not file or uguale:                  # una pagina di Safari arriva come file E come link: vale il link
                self.arriva_testo(testo, d["nome"])
                return bool(testo.strip())
            for _c, nome, ct, a, b in file:
                fd, q = tempfile.mkstemp(prefix=".in-arrivo-", dir=cartella())
                with os.fdopen(fd, "wb") as fuori, open(p, "rb") as dentro:
                    dentro.seek(a)
                    resta = b - a
                    while resta:
                        x = dentro.read(min(resta, PEZZO))
                        fuori.write(x)
                        resta -= len(x)
                self.arriva_file(q, nome, ct, d["nome"])
            return True
        fd, q = tempfile.mkstemp(prefix=".in-arrivo-", dir=cartella())
        os.close(fd)
        os.replace(p, q)
        if tipo.startswith("application/json"):
            try:
                j = json.load(open(q))
                os.remove(q)
                self.arriva_testo(str(j.get("testo", "")) if isinstance(j, dict) else str(j), d["nome"])
                return True
            except ValueError:
                pass
        self.arriva_file(q, "", "" if "urlencoded" in tipo else tipo, d["nome"])
        return True

    # ---- Mocha TV e la finestra parlano da un socket locale, riga per riga
    def alla_tv(self, m):
        with self.lock:
            c = self.tv
        return bool(c and c.manda(m))

    def avvisa(self, m):
        for c in list(self.clienti):
            c.manda(m)

    def telefoni_alla_tv(self):
        self.alla_tv({"op": "telefoni", "ospiti": len(self.ospiti), "abbinati": len(self.conf["dispositivi"])})

    def tv_cambia(self, cliente, stato):
        with self.lock:
            self.tv, self.tv_stato = cliente, stato
            self.tv_n += 1
            if cliente is None:
                self.ospiti = {}
                self.codici = {k: v for k, v in self.codici.items() if not v["ospite"]}
                for i in [i for i in self.sessioni if not self.dispositivo(i)]:
                    del self.sessioni[i]
            self.tv_novita.notify_all()

    # ---- ascolto
    def aggiorna_rete(self):
        """Apre e chiude gli ascolti: solo le reti scelte, più quella di adesso finché Mocha TV mostra il codice."""
        with self.lock:
            self.reti_ora = reti()
            self.nome = nome_rete()
            vuole = {r["ip"] for r in self.reti_ora if (self.conf["attivo"] and any(x["uuid"] == r["uuid"] for x in self.conf["reti"]))
                     or (self.tv and (self.ospiti or any(c["ospite"] for c in self.codici.values())))}
            for ip in set(self.server) - vuole:
                s = self.server.pop(ip)
                threading.Thread(target=lambda s=s: (s.shutdown(), s.server_close()), daemon=True).start()
            for ip in vuole - set(self.server):
                try:
                    s = Server((ip, PORTA), self, next(r["rete"] for r in self.reti_ora if r["ip"] == ip))
                    threading.Thread(target=s.serve_forever, daemon=True).start()
                    self.server[ip] = s
                    print("ponte: ascolto su", ip, flush=True)
                except OSError as e:
                    print("ponte: non riesco ad ascoltare:", e.strerror, flush=True)

    def segui_rete(self):
        """Cambia Wi-Fi, il PC si risveglia, arriva un altro indirizzo: ci si adatta da soli, senza controllare in continuazione."""
        while True:
            p = subprocess.Popen(["ip", "-o", "monitor", "address", "link"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            for _riga in p.stdout:
                time.sleep(2)
                os.set_blocking(p.stdout.fileno(), False)
                try:
                    while p.stdout.read(4096):
                        pass
                except (OSError, TypeError):
                    pass
                os.set_blocking(p.stdout.fileno(), True)
                self.aggiorna_rete()
            p.wait()
            time.sleep(10)

    def stato(self):
        r = next(iter([r for r in self.reti_ora if r["ip"] in self.server]), None) or next(iter(self.reti_ora), None)
        return {"op": "stato", "attivo": self.conf["attivo"], "rete": r["nome"] if r else "", "qui": bool(r and r["ip"] in self.server),
                "scelta": bool(r and any(x["uuid"] == r["uuid"] for x in self.conf["reti"])), "reti": [x["nome"] for x in self.conf["reti"]],
                "telecomando": bool(self.conf.get("telecomando")), "chiede": self.chiedendo, "usa": self.mani.chi if self.mani else "", "mandati": len(self.mandati),
                "webcam": self.webcam_stato(),
                "porta": porta_aperta(r) if r else True, "indirizzo": self.nome or (r["ip"] if r else ""),
                "dispositivi": [{"id": d["id"], "nome": d["nome"], "quando": time.strftime(trad("%d/%m"), time.localtime(d["quando"])),
                                 "condividi": bool(d.get("segreto")), "comanda": bool(d.get("comanda", True) and self.conf.get("telecomando")),
                                 "fermo": bool(d.get("fermo")), "mandati": len(self.per(d)), "qui": time.time() - self.visti.get(d["id"], 0) < 30} for d in self.conf["dispositivi"]]}


def open_range(p, a, b):
    with open(p, "rb") as fh:
        fh.seek(a)
        return fh.read(b - a)


class Cliente:
    """Un programma di Mocha OS collegato al servizio (Mocha TV o la finestra del Ponte)."""
    def __init__(self, ponte, conn):
        self.p, self.c, self.lock = ponte, conn, threading.Lock()

    def manda(self, m):
        try:
            with self.lock:
                self.c.sendall((json.dumps(m, ensure_ascii=False) + "\n").encode())
            return True
        except OSError:
            return False

    def ascolta(self):
        p = self.p
        p.clienti.add(self)
        try:
            for riga in self.c.makefile("r", encoding="utf-8"):
                m = json.loads(riga)
                op = m.get("op")
                if op == "tv":
                    p.tv_cambia(self, m.get("stato", {}))
                elif op == "codice":                             # {ospite, numerico}
                    osp = bool(m.get("ospite"))
                    if osp and p.tv is not self:
                        continue
                    with p.lock:
                        p.codice(osp, "x", False)                # segna la richiesta, così l'ascolto si apre
                    p.aggiorna_rete()
                    url = p.codice(osp, None, bool(m.get("numerico")), m.get("comanda") is not False)
                    r = next((r for r in p.reti_ora if r["ip"] in p.server), None)
                    self.manda({"op": "codice", "url": url, "vale": CODICE_VALE, "porta": porta_aperta(r) if r else True, "rete": r["nome"] if r else ""})
                elif op == "stato":
                    p.reti_ora = reti()
                    self.manda(p.stato())
                elif op == "accendi":                            # la rete di adesso diventa «di casa»
                    with p.lock:
                        p.reti_ora = reti()
                        p.conf["attivo"] = True
                        for r in p.reti_ora:
                            if all(x["uuid"] != r["uuid"] for x in p.conf["reti"]):
                                p.conf["reti"].append({"uuid": r["uuid"], "nome": r["nome"]})
                        p.salva()
                    p.aggiorna_rete()
                    self.manda(p.stato())
                elif op == "webcam":                             # {camera, sfoca, ferma}
                    if m.get("ferma"):
                        p.webcam_ferma()
                    else:
                        p.webcam_scegli(m.get("camera"), m.get("sfoca"))
                    self.manda(p.stato())
                elif op == "webcam-codice":
                    self.manda({"op": "webcam-codice", "url": p.codice_webcam(str(m.get("id")), m.get("numerico") is True), "vale": CODICE_VALE})
                elif op == "spegni":
                    with p.lock:
                        p.conf["attivo"] = p.conf["telecomando"] = False
                        p.ritira()
                        p.salva()
                    p.telecomando(False)
                    p.webcam_ferma()
                    p.aggiorna_rete()
                    self.manda(p.stato())
                elif op == "telecomando":
                    threading.Thread(target=p.telecomando, args=(m.get("acceso") is True,), daemon=True).start()
                elif op == "comanda":
                    threading.Thread(target=p.comanda, args=(str(m.get("id")), m.get("si") is True), daemon=True).start()
                elif op == "scollega":
                    p.scollega()
                    self.manda(p.stato())
                elif op == "consenti":
                    p.consenti(str(m.get("id")))
                    self.manda(p.stato())
                elif op == "offri":
                    p.offri(m.get("file") if isinstance(m.get("file"), list) else [], str(m.get("a") or ""))
                elif op == "ritira":
                    p.ritira(str(m.get("a") or ""))
                    self.manda(p.stato())
                elif op == "togli":
                    p.togli(str(m.get("id")))
                    self.manda(p.stato())
        except (OSError, ValueError) as e:
            print("ponte: cliente:", type(e).__name__, flush=True)
        finally:
            p.clienti.discard(self)
            if p.tv is self:
                p.tv_cambia(None, {})
                p.aggiorna_rete()
            self.c.close()


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 16

    def __init__(self, dove, ponte, rete):
        self.ponte, self.rete = ponte, ipaddress.ip_network(rete)
        self.posti = threading.BoundedSemaphore(48)
        super().__init__(dove, Richiesta)

    def verify_request(self, request, client_address):
        return ipaddress.ip_address(client_address[0]) in self.rete

    def process_request(self, request, client_address):
        if not self.posti.acquire(blocking=False):                 # troppe connessioni insieme: si rifiuta, non si accumula
            self.shutdown_request(request)
            return
        super().process_request(request, client_address)

    def contesto(self):
        p, ip = self.ponte, self.server_address[0]
        with p.lock:
            if (ip, p.nome) not in p.tls:
                p.tls[ip, p.nome] = sicuro(p.nome, [ip])
            return p.tls[ip, p.nome]

    def process_request_thread(self, request, client_address):
        try:
            # Una porta sola per http e https, così il firewall non cambia: chi apre un collegamento sicuro comincia sempre con questo byte.
            try:
                request.settimeout(15)
                if request.recv(1, socket.MSG_PEEK) == b"\x16":
                    request = self.contesto().wrap_socket(request, server_side=True)
            except OSError:                                        # anche gli errori di ssl; la pagina che rifiuta il certificato passa di qui
                return self.shutdown_request(request)
            super().process_request_thread(request, client_address)
        finally:
            self.posti.release()

    def handle_error(self, request, client_address):
        pass


def segno_webcam():
    return os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/run/user/%d" % os.getuid()), "mochaglass-webcam")


def comando_pronto():
    """Il link iCloud del comando «Al PC» già fatto, uguale per tutti e senza indirizzi dentro. Vuoto: la pagina spiega come crearlo a mano."""
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "telefono", "comando.txt")) as fh:
            m = re.fullmatch(r"https://www\.icloud\.com/shortcuts/[0-9a-f]{32}", fh.read().strip())
            return m.group(0) if m else ""
    except OSError:
        return ""


PAGINA = {"/": ("pagina.html", "text/html; charset=utf-8"), "/ponte.js": ("ponte.js", "text/javascript; charset=utf-8"),
          "/webcam": ("webcam.html", "text/html; charset=utf-8"), "/webcam.js": ("webcam.js", "text/javascript; charset=utf-8"),
          "/cifra.js": ("cifra.js", "text/javascript; charset=utf-8"), "/ponte.css": ("ponte.css", "text/css; charset=utf-8"), "/icona.png": ("icona.png", "image/png")}


def pagina(via):
    """Il file da mandare al telefono, con i testi nella lingua di questo PC (elenco in lingue/telefono.json)."""
    with open(os.path.join(PAGINE, PAGINA[via][0]), "rb") as fh:
        b = fh.read()
    if LINGUA == "it" or not PAGINA[via][0].endswith((".html", ".js")) or via == "/cifra.js":
        return b
    return in_lingua(b.decode()).encode()


def in_lingua(s, lingua=None):
    """Cambia solo i testi interi, tra virgolette o tra due etichette: il resto della pagina non si tocca."""
    lingua = lingua or LINGUA
    testi = core.load_json(os.path.join(os.path.dirname(sys.modules["lingua"].__file__), "telefono.json"), {})
    def scambia(m):
        nuovo = testi.get(m.group(2), {}).get(lingua) or testi.get(m.group(2), {}).get("en")
        return m.group(0) if not nuovo else m.group(1) + (nuovo.replace('"', '\\"') if m.group(1) == '"' else nuovo) + m.group(3)
    s = re.sub('(")([^"\\n]*)(")', scambia, s)
    for it in sorted((k for k in testi if ">" + k + "<" in s or "/svg>" + k in s), key=len, reverse=True):
        nuovo = testi[it].get(lingua) or testi[it]["en"]
        s = s.replace(">" + it + "<", ">" + nuovo + "<").replace("/svg>" + it + "\n", "/svg>" + nuovo + "\n")
    codice = lingua.replace("_", "-")
    return s.replace('<html lang="it">', '<html lang="%s">' % codice).replace('toLocaleString("it"', 'toLocaleString("%s"' % codice).replace('Segmenter("it"', 'Segmenter("%s"' % codice)


class Richiesta(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "Mocha", ""
    timeout = 40

    def log_message(self, *a):                                      # negli indirizzi c'è il segreto: niente registri
        pass

    def fuori(self, codice, corpo=b"", tipo="text/plain; charset=utf-8", extra=()):
        self.send_response(codice)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; "
                         "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def ammesso(self):
        if host_ammesso(self.headers.get("Host"), [self.server.server_address[0]], self.server.ponte.nome):
            return True
        self.close_connection = True
        self.fuori(403)
        return False

    @property
    def mio_ip(self):
        return self.server.server_address[0]

    def do_GET(self):
        if not self.ammesso():
            return
        via = self.path.split("?")[0]
        if via in PAGINA:
            try:
                self.fuori(200, pagina(via), PAGINA[via][1])
            except OSError:
                self.fuori(404)
            return
        m = re.fullmatch(r"/p/([\w-]{32})", via)
        if not m:
            return self.fuori(404)
        try:
            self.server.ponte.dal_segreto(m.group(1), self.mio_ip)
        except Rifiuto:
            time.sleep(0.5)
            return self.fuori(403)
        a = appunti()                                                # «Prendi dal PC»
        if a["tipo"] == "testo":
            self.fuori(200, a["testo"].encode())
        elif a["tipo"] == "immagine":
            self.fuori(200, a["dati"], "image/png")
        elif a["tipo"] == "file" and os.path.getsize(a["file"][0]) <= 200 * 1024 ** 2:
            import mimetypes
            from urllib.parse import quote
            f = a["file"][0]
            with open(f, "rb") as fh:
                self.fuori(200, fh.read(), mimetypes.guess_type(f)[0] or "application/octet-stream",
                           [("Content-Disposition", "attachment; filename*=UTF-8''" + quote(os.path.basename(f)))])
        else:
            self.fuori(200, (trad("Sul PC è copiata una password: quella non la mando.") if a["tipo"] == "segreto" else trad("Sul PC non c'è niente di copiato.")).encode())

    def corpo(self, scrivi, massimo):
        """Legge il corpo, con lunghezza dichiarata o a pezzi. -> byte letti"""
        if "chunked" in (self.headers.get("Transfer-Encoding") or "").lower():
            tot = 0
            while True:
                n = int(self.rfile.readline(64).split(b";")[0] or b"0", 16)
                if n < 0 or tot + n > massimo:
                    raise Rifiuto("grande")
                resta = n
                while resta:
                    x = self.rfile.read(min(resta, 65536))
                    if not x:
                        raise Rifiuto("interrotto")
                    scrivi(x)
                    resta -= len(x)
                self.rfile.readline(8)
                tot += n
                if not n:
                    return tot
        n = int(self.headers.get("Content-Length") or 0)
        if n < 0 or n > massimo:
            raise Rifiuto("grande")
        resta = n
        while resta:
            x = self.rfile.read(min(resta, 1 << 20))
            if not x:
                raise Rifiuto("interrotto")
            scrivi(x)
            resta -= len(x)
        return n

    def do_POST(self):
        if not self.ammesso():
            return
        p = self.server.ponte
        try:
            if self.path == "/c":
                b = bytearray()
                self.corpo(b.extend, PEZZO + 65536)
                try:
                    return self.fuori(200, p.messaggio(bytes(b), self.headers.get("User-Agent", ""), self.mio_ip), "application/octet-stream")
                except Rifiuto as e:
                    time.sleep(0.3)
                    return self.fuori(410 if str(e) in ("sconosciuto", "codice", "tv") else 403)
            m = re.fullmatch(r"/p/([\w-]{32})", self.path)
            if not m:
                raise Rifiuto("via")
            d = p.dal_segreto(m.group(1), self.mio_ip)
            if self.headers.get("Expect", "").lower() == "100-continue":
                pass                                                  # già risposto da BaseHTTPRequestHandler
            os.makedirs(cartella(), exist_ok=True)
            libero = shutil.disk_usage(cartella()).free - 512 * 1024 ** 2
            fd, tmp = tempfile.mkstemp(prefix=".in-arrivo-", dir=cartella())
            try:
                with os.fdopen(fd, "wb") as fh:
                    n = self.corpo(fh.write, max(0, min(MASSIMO, libero // 2)))
                ok = n and p.modulo(tmp, self.headers.get("Content-Type", ""), d)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
            self.fuori(200, trad("Arrivato sul PC").encode() if ok else trad("Non c'era niente da mandare").encode())
        except Exception as e:                                         # richiesta storta: si chiude senza dare spiegazioni
            self.close_connection = True
            if not isinstance(e, (Rifiuto, OSError)):
                print("ponte: richiesta:", type(e).__name__, flush=True)
            try:
                self.fuori(403)
            except OSError:
                pass


def servizio():
    p = Ponte()
    via = sock_path()
    try:
        os.remove(via)
    except FileNotFoundError:
        pass
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(via)
    os.chmod(via, 0o600)
    s.listen(8)
    from tools import telecomando
    p.webcam_segno("")
    telecomando.via_segno()                                  # se il servizio era caduto mentre un telefono comandava
    p.aggiorna_rete()
    for vecchio in (os.listdir(cartella()) if os.path.isdir(cartella()) else []):      # resti di un trasferimento interrotto
        if vecchio.startswith(".in-arrivo-"):
            os.remove(os.path.join(cartella(), vecchio))
    threading.Thread(target=p.segui_rete, daemon=True).start()
    vuoto = time.time()
    s.settimeout(10)
    while True:
        try:
            c, _ = s.accept()
            c.settimeout(None)
            threading.Thread(target=Cliente(p, c).ascolta, daemon=True).start()
            vuoto = time.time()
        except socket.timeout:
            if p.conf["attivo"] or p.clienti:
                vuoto = time.time()
            elif time.time() - vuoto > 25:                              # spento e nessuno lo usa: se ne va
                return 0


# ------------------------------------------------------------------ chi parla col servizio (Mocha TV, la finestra)
class Filo:
    """Collegamento al servizio, che parte da solo se serve. `riceve` è chiamata da un altro thread."""
    def __init__(self, riceve, all_inizio=()):
        self.riceve, self.c, self.lock = riceve, None, threading.Lock()
        self.saluti = list(all_inizio)
        threading.Thread(target=self._giro, daemon=True).start()

    def _giro(self):
        attesa = 0.3
        while True:
            c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                c.connect(sock_path())
            except OSError:
                c.close()
                subprocess.run(["systemctl", "--user", "start", UNITA], capture_output=True)
                time.sleep(attesa)
                attesa = min(20, attesa * 1.6)
                continue
            attesa = 0.3
            with self.lock:
                self.c = c
            for m in self.saluti:
                self.manda(m)
            try:
                for riga in c.makefile("r", encoding="utf-8"):
                    self.riceve(json.loads(riga))
            except (OSError, ValueError):
                pass
            with self.lock:
                self.c = None
            c.close()
            self.riceve({"op": "caduto"})
            time.sleep(1)

    def manda(self, m):
        with self.lock:
            c = self.c
        try:
            if c:
                c.sendall((json.dumps(m, ensure_ascii=False) + "\n").encode())
                return True
        except OSError:
            pass
        return False


def scheda(ev):
    """L'arrivo, come scheda dell'isola."""
    from tools import island
    da = ev.get("da") or trad("Telefono")
    base = {"kind": "ponte", "color": "", "sempre": True, "durata": 9000}
    if ev["tipo"] == "abbinato":
        return dict(base, icon="smartphone", label=trad("%s collegato") % da, sub=trad("Ora può mandarti foto, link e testo"), detail="", actions=[], durata=5000)
    if ev["tipo"] == "telecomando":
        return dict(base, icon="smartphone", label=da + trad(" comanda il PC"), sub=trad("Mouse, tastiera e volume"), detail="",
                    actions=[{"id": "ponte-scollega", "label": trad("Scollega")}], durata=8000)
    if ev["tipo"] == "webcam":
        return dict(base, icon="camera-web", label=da + trad(" fa da webcam"), sub=trad("Le videochiamate vedono «Fotocamera di Mocha»"), detail="",
                    actions=[{"id": "ponte-webcam", "label": trad("Ferma")}], durata=8000)
    if ev["tipo"] == "consenti" and ev.get("icona"):
        return dict(base, icon="smartphone", label=da + trad(" vuole ricollegarsi"), sub=trad("Dall'icona sulla schermata Home"), detail="",
                    actions=[{"id": "ponte-consenti:" + ev["id"], "label": trad("Consenti")}], durata=15000)
    if ev["tipo"] == "consenti":
        return dict(base, icon="smartphone", label=da + trad(" vuole comandare il PC"), sub=trad("L'avevi scollegato"), detail="",
                    actions=[{"id": "ponte-consenti:" + ev["id"], "label": trad("Consenti")}], durata=15000)
    if ev["tipo"] == "link":
        return dict(base, icon="internet-services", label=trad("Link da ") + da, sub=re.sub(r"^https?://(www\.)?", "", ev["testo"])[:60], detail=ev["testo"],
                    actions=[{"id": "open", "label": trad("Apri")}])
    if ev["tipo"] == "testo":
        c = island.classify_clip(ev["testo"]) or {}
        una = " ".join(ev["testo"].split())
        return dict(base, icon="edit-paste", label=trad("Testo da ") + da, sub=trad("Copiato  ·  ") + una[:50] + ("…" if len(una) > 50 else ""),
                    detail=c.get("detail", ev["testo"]), result=c.get("result", ""), actions=c.get("actions", []))
    f = [x for x in ev["file"] if os.path.exists(x)]
    if not f:
        return None
    peso = island.peso(sum(os.path.getsize(x) for x in f))
    conv = [a for a in (island.classify_files(f) or {}).get("actions", []) if a["id"] in ("conv:jpg", "conv:unico", "conv:leggero")][:1]
    az = ([{"id": "open", "label": trad("Apri")}] if len(f) == 1 else []) + [{"id": "show", "label": trad("Mostra")}] + conv + [{"id": "shelf-add", "label": trad("Scaffale")}]
    return dict(base, icon=island.file_icon(f[0]), label=os.path.basename(f[0]) if len(f) == 1 else trad("%d file da %s") % (len(f), da),
                sub=((trad("Da %s  ·  ") % da) if len(f) == 1 else "") + peso, detail="\n".join(f), actions=az, durata=12000)


# ------------------------------------------------------------------ la finestra
def finestra(vista="", segno=""):
    from PySide6.QtCore import QObject, Signal, Slot
    from tools import telefono
    if telefono.gia_aperta(vista, segno):
        return 0
    # la finestra «Strumenti» è aperta su altro: ci pensa lei. Prima di telefono.crea, che prende il nome sul bus e le farebbe credere che sia già aperto
    import ospite
    if not getattr(core.run, "ospite", None) and not os.environ.get("MT_SHOT") and ospite.passa("telefono", sys.argv[2:]):
        return 0

    class Api(QObject):
        arrivo = Signal("QVariantMap")

        def __init__(self):
            super().__init__()
            self.filo = Filo(self.arrivo.emit, [{"op": "stato"}])

        @Slot(str)
        def chiedi(self, op):
            self.filo.manda({"op": op})

        @Slot(bool)
        def accendi(self, si):
            def giro():
                self.filo.manda({"op": "accendi" if si else "spegni"})
                subprocess.run(["systemctl", "--user", "enable" if si else "disable", UNITA], capture_output=True)
            threading.Thread(target=giro, daemon=True).start()

        @Slot()
        def apriPorta(self):
            def giro():
                ok, frase = apri_porta()
                self.arrivo.emit({"op": "porta", "ok": ok, "frase": frase})
                self.filo.manda({"op": "stato"})
            threading.Thread(target=giro, daemon=True).start()

        @Slot(bool)
        def codice(self, numerico):
            self.filo.manda({"op": "codice", "numerico": numerico})

        @Slot(bool, bool)
        def codicePer(self, numerico, comanda):
            self.filo.manda({"op": "codice", "numerico": numerico, "comanda": comanda})

        @Slot(str, bool)
        def comanda(self, ident, si):
            self.filo.manda({"op": "comanda", "id": ident, "si": si})

        @Slot()
        def scollega(self):
            self.filo.manda({"op": "scollega"})

        @Slot(str)
        def consenti(self, ident):
            self.filo.manda({"op": "consenti", "id": ident})

        @Slot("QVariantList", str)
        def manda(self, indirizzi, a):
            """File trascinati nella finestra, per quel telefono. Le cartelle no."""
            from PySide6.QtCore import QUrl
            p = [(x if isinstance(x, QUrl) else QUrl(str(x))).toLocalFile() for x in indirizzi]      # dal QML arrivano già QUrl
            f = [x for x in p if x and os.path.isfile(x)]
            if f:
                self.filo.manda({"op": "offri", "file": f, "a": a})
            self.arrivo.emit({"op": "scelti", "quanti": len(f), "cartelle": any(x and os.path.isdir(x) for x in p)})

        @Slot(str)
        def ritira(self, a):
            self.filo.manda({"op": "ritira", "a": a})

        @Slot(str)
        def scegli(self, a):
            """I file da mandare a quel telefono («»: il primo che apre Mocha)."""
            def giro():
                r = subprocess.run(["kdialog", "--title", trad("Manda al telefono"), "--multiple", "--separate-output", "--getopenfilename", core.HOME],
                                   capture_output=True, text=True)
                f = [x for x in r.stdout.splitlines() if x]
                if f:
                    self.filo.manda({"op": "offri", "file": f, "a": a})
                    self.arrivo.emit({"op": "scelti", "quanti": len(f)})
            threading.Thread(target=giro, daemon=True).start()

        @Slot()
        def foto(self):
            subprocess.Popen([sys.executable, os.path.join(core.HERE, "mt.py"), "foto-iphone"], start_new_session=True)

        @Slot(result=bool)
        def haSchermo(self):
            return os.path.exists(os.path.join(core.HOME, ".config/systemd/user", SCHERMO))

        @Slot()
        def schermo(self):
            subprocess.Popen(["systemctl", "--user", "start", SCHERMO])

        @Slot(bool)
        def telecomando(self, si):
            self.filo.manda({"op": "telecomando", "acceso": si})

        @Slot("QVariantMap")
        def webcam(self, m):
            self.filo.manda(dict(m, op="webcam"))

        @Slot()
        def installaWebcam(self):
            """Driver e pezzi per il video: chiede la password una volta."""
            def giro():
                r = subprocess.run(["pkexec", "bash", os.path.join(core.HOME, ".local/share/mochaglass-fixes/fotocamera.sh")], capture_output=True, text=True)
                print("webcam: installazione:", r.returncode, (r.stdout + r.stderr)[-1500:], flush=True)
                fine = (r.stdout.strip().splitlines() or [""])[-1][:160]
                if r.returncode == 0:
                    self.filo.manda({"op": "webcam"})            # toglie «mancano dei pezzi»
                self.arrivo.emit({"op": "webcam-installata", "ok": r.returncode == 0 and fine.startswith(trad("Pronto")), "frase":
                                  trad("Installazione annullata") if r.returncode in (126, 127) else fine if fine.endswith(".") else trad("Non è stata installata: riprova")})
            threading.Thread(target=giro, daemon=True).start()

        @Slot(str, bool)
        def webcamCodice(self, ident, numerico):
            self.filo.manda({"op": "webcam-codice", "id": ident, "numerico": numerico})

        @Slot(str)
        def togli(self, ident):
            self.filo.manda({"op": "togli", "id": ident})

        @Slot()
        def apriCartella(self):
            os.makedirs(cartella(), exist_ok=True)
            subprocess.Popen(["xdg-open", cartella()], start_new_session=True)

    tel = telefono.crea(vista, segno)

    def fine(esito):
        tel.chiudi()
        sys.stdout.flush()
        os._exit(esito or 0)                                  # un lavoro rimasto a metà non deve tenere viva una finestra che non si vede più
    return core.run("Telefono", Api(), props={"tel": tel}, fine=fine)


def chiedi_stato():
    """Com'è messo il servizio, o {} se non risponde."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
            c.settimeout(5)
            c.connect(sock_path())
            c.sendall(b'{"op": "stato"}\n')
            for riga in c.makefile("r", encoding="utf-8"):
                m = json.loads(riga)
                if m.get("op") == "stato":
                    return m
    except (OSError, ValueError):
        pass
    return {}


def ordina(m):
    """Un ordine dall'isola al servizio, con la conferma."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
            c.settimeout(5)
            c.connect(sock_path())
            c.sendall((json.dumps(m) + "\n").encode())
            c.recv(65536)                                    # la conferma: fatto
        return 0
    except OSError:
        return 1


def scegli_telefono(s):
    """A quale telefono: il suo id; "" se non c'è da scegliere; None se hai annullato. Quelli scollegati non contano."""
    d = [x for x in s.get("dispositivi") or [] if not x.get("fermo")]
    if len(d) < 2:
        return d[0]["id"] if d else ""
    r = subprocess.run([sys.executable, os.path.join(core.HERE, "mt.py"), "domanda", "--titolo", trad("Manda al telefono"), "--testo", trad("A quale?"),
                        "--icona", "mochaglass-ponte"] + ["%s=%s" % (x["id"], x["nome"]) for x in d], capture_output=True, text=True)
    k = r.stdout.strip()
    return k if k in [x["id"] for x in d] else None


def manda_file(f):
    """File da Dolphin o dalle Impostazioni rapide. Dice com'è andata: «pronti» solo se il telefono li può davvero prendere."""
    f = [x for x in f if os.path.isfile(x)]
    if not f:
        subprocess.run(["notify-send", "-a", trad("Telefono"), "-i", "mochaglass-ponte", trad("File non mandati"), trad("Posso mandare solo file, non cartelle.")])
        return 1
    s = chiedi_stato()
    puo = bool(s.get("attivo") and s.get("qui") and s.get("porta") and s.get("dispositivi"))
    a = scegli_telefono(s) if puo else ""
    if a is None:
        return 0
    e = ordina({"op": "offri", "file": f, "a": a}) if puo else 1
    subprocess.run(["notify-send", "-a", trad("Telefono"), "-i", "mochaglass-ponte", trad("File non mandati") if e else trad("File pronti") if len(f) > 1 else trad("File pronto"),
                    trad("Apri Mocha sul telefono.") if not e else trad("Accendi «File e telecomando» nella finestra «Telefono» e riprova.") if s.get("dispositivi") else
                    trad("Prima collega il telefono dalla finestra «Telefono».")])
    return e


def manda_scelti():
    """«Manda file» dalle Impostazioni rapide: scegli i file, poi aspettano il telefono."""
    r = subprocess.run(["kdialog", "--title", trad("Manda al telefono"), "--multiple", "--separate-output", "--getopenfilename", core.HOME], capture_output=True, text=True)
    f = [x for x in r.stdout.splitlines() if x]
    return manda_file(f) if f else 0


def main(cmd, args):
    if args and args[0] == "scollega":
        return ordina({"op": "scollega"})
    if len(args) > 1 and args[0] == "consenti":
        return ordina({"op": "consenti", "id": args[1]})
    if len(args) > 1 and args[0] == "manda":
        return manda_file([os.path.abspath(x) for x in args[1:]])
    if args and args[0] == "webcam-ferma":
        return ordina({"op": "webcam", "ferma": True})
    if args and args[0] == "servizio":
        return servizio()
    if args and args[0] == "scegli":
        return manda_scelti()
    segno = next((x.split("=", 1)[1] for x in args if x.startswith("--message=")), "")
    return finestra("messaggi" if segno else args[0] if args and args[0] in ("messaggi", "collega", "schermo") else "", segno)
