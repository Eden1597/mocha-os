# Skill esterne: quale per cosa

Installate in `~/.claude/skills/` il 22/12/2026, copiate a una versione fissa: non si aggiornano da sole. **Se una dice una cosa diversa da [guida.md](guida.md), vince la guida.** Se non risultano installate, vai avanti senza.

| Serve | Skill | In Mocha OS attenzione a |
|---|---|---|
| Scrivere o correggere QML | `qt-qml` | `qsTr()` non si usa: i testi sono in italiano. Durate con `Theme.ms()`, non numeri |
| Cercare difetti nel QML | `qt-qml-review` | Il suo controllo: `python3 ~/.claude/skills/qt-qml-review/references/lint-scripts/qt_qml_lint.py --summary FILE`. Sopra le 1.500 righe propone più agenti: lavora invece a gruppi di file |
| Finestra lenta, scatti | `qt-qml-profiler` | Serve `qmlprofiler`, che manca (pacchetto `qt6-qtdeclarative-devel`). La procedura è per programmi C++: con le finestre in Python non è stata provata |
| Struttura, gerarchia, tastiera | `qt-ui-design` | Scala dei caratteri e tempi: quelli della guida. Niente tema chiaro |
| Creare un'animazione | `animate`; più elementi insieme `choreograph` | Esempi in CSS: prendi il principio, scrivi in QML |
| Trascinare, scorrere | `gestures` | idem |
| Animazione che salta o blocca i clic | `interrupt-ui` | idem |
| Giudicare le animazioni esistenti | `improve-animations`, `find-animation-opportunities`, `remove-animations` | L'animazione di avvio è una firma: non si toglie e non si accorcia |
| Giudicare una singola modifica | `review-animations` | Parte solo se la scrive Cristiano; altrimenti leggi il suo `STANDARDS.md` |
| Principi stile macOS, vetro, molle | `apple-design` | Il vetro ha già misure sue |
| Fluidità in generale, nomi degli effetti | `emil-design-eng`, `animation-performance`, `animation-vocabulary` | Le regole sul browser non valgono in QML |
| App o pannello in stile KDE, nomi delle icone Breeze | `kde-gui` | Vieta colori e misure fissi, `Text` e lo stile Basic: per Mocha OS **non vale**. Progetto giovane, esempi mai compilati: verifica i nomi delle API |
| Pagine web (non finestre QML) | `web-design-guidelines`, `frontend-design` | Maiuscole all'inglese (Ogni Parola) e virgolette “ ”: no, valgono le regole italiane |

Usane una o due per lavoro, non tutte.

## Conversione dal web al QML

`cubic-bezier(a, b, c, d)` → `easing.type: Easing.BezierSpline; easing.bezierCurve: [a, b, c, d, 1, 1]` · `transition` → `Behavior` · `@keyframes` → `SequentialAnimation` · `transform-origin` → `transformOrigin` · `prefers-reduced-motion` → `Theme.ms()`, che già segue l'impostazione del sistema.

## Provenienza

| Origine | Versione | Licenza |
|---|---|---|
| github.com/emilkowalski/skills | 82d613b | MIT |
| github.com/TheQtCompanyRnD/agent-skills | 6b14b70 | BSD-3-Clause |
| github.com/hanthor/kde-gui-spec | b4080de | Apache-2.0 (testi KDE: CC-BY-SA-4.0) |
| github.com/vercel-labs/agent-skills | 18e8440 | MIT (dal README) |

Lasciate fuori: `design-taste-frontend` (Leon Lin: esegue da sola un comando a ogni fine risposta, 120 MB, solo siti); di Emil quelle per iPhone, React, telefono e siti; di Qt quelle per C++, CMake, Figma, prove automatiche e `qt-canvas2d` (vuole un pacchetto che manca).
