# Mocha OS

Un desktop Linux di vetro costruito su **Fedora** e **KDE Plasma 6**: barra a capsule con un'isola dinamica al centro, menu che cambia col momento della giornata, widget che danno consigli, strumenti propri (contagocce, mixer, «Perché è lento?», Mocha TV…), un assistente IA e un pannello unico per personalizzare tutto, **Mocha Studio**.

> Stato: progetto personale in evoluzione (v0.4). Oggi si installa copiando i componenti nella propria home; un'immagine ISO installabile è prevista più avanti.

## Cosa c'è

La pagina [docs/index.html](docs/index.html) elenca tutte le funzioni (con ricerca e filtri) e il registro delle modifiche. In breve:

| Area | Cartelle |
|---|---|
| Aspetto e Studio | `studio/`, `accent/`, `plasma/desktoptheme`, `plasma/look-and-feel` |
| Barra, menu, isola | `plasma/plasmoids/org.cristiano.*`, `tools/` (isola) |
| Widget | `widgets/` |
| Strumenti | `tools/` (`mt.py`), `applications/` |
| Mocha AI | `ai/` |
| Automatismi | `auto/`, `modes/`, `guard/` |
| Finestre ed effetti | `kwin/` |
| Sistema | `store/`, `checkup/`, `setup/` (script da lanciare con sudo) |
| Avvio, accesso, blocco | `lockscreen/`, `login/`, `osd/` |

Il registro completo delle modifiche è in [CHANGELOG.md](CHANGELOG.md).

## Requisiti

Fedora 45 con KDE Plasma 6.8, Python 3 con PySide6, PyGObject (polkit), Qt 6 / LayerShellQt.

## Installazione

Vedi [INSTALL.md](INSTALL.md).

## Crediti

Basato su KDE Plasma, Fedora e la palette Catppuccin Mocha. I file sotto `login/greeter/` derivano dai componenti Breeze di KDE (LGPL-2.0-or-later) e mantengono i loro crediti.

## Licenza

Mocha OS è software libero, distribuito con licenza **GNU GPL versione 3 o successiva** (GPL-3.0-or-later): il testo completo è in [LICENSE](LICENSE).

In breve: chiunque può usarlo, studiarlo, modificarlo e ridistribuirlo, anche a pagamento, purché chi distribuisce versioni modificate le rilasci con la stessa licenza e ne renda disponibile il codice. Non c'è alcuna garanzia.

I file che derivano da lavori di altri mantengono la loro licenza originale: i componenti del login presi da Breeze (LGPL-2.0-or-later) e i colori Catppuccin (MIT).
