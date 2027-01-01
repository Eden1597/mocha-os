import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha
import "Lingua.js" as Lingua

// Pagina «Sicurezza e rete»: blocco pubblicità, firewall, accesso remoto; nelle opzioni avanzate
// aggiornamenti di sicurezza automatici e backup dei file. Ogni cambio chiede la password di sistema
// (finestra di Plasma), poi per 5 minuti non la richiede.
Item {
    id: page
    readonly property color accent: win.accentNow
    readonly property color glass: Qt.rgba(1, 1, 1, 0.05)
    readonly property color line: Qt.rgba(1, 1, 1, 0.08)
    readonly property var st: sic.stato
    readonly property bool pronto: !!st.pronto
    readonly property bool libero: sic.busy === ""
    property bool avanzate: false
    onVisibleChanged: if (visible) sic.refresh()

    function giorno(iso) {
        if (!iso) return ""
        const d = new Date(iso + "T12:00:00")
        return d.toLocaleDateString(Qt.locale(Lingua.regione()), Lingua.t("d MMMM"))
    }

    component Card: Rectangle {
        default property alias content: col.data
        property string title
        property string icon
        property bool good: true
        Layout.fillWidth: true
        implicitHeight: col.implicitHeight + 32
        radius: 16; color: page.glass; border.color: page.line
        ColumnLayout {
            id: col
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
            spacing: 10
            RowLayout {
                spacing: 10
                Kirigami.Icon { source: icon; implicitWidth: 22; implicitHeight: 22 }
                QQC2.Label { font.pixelSize: 16; font.weight: Font.Bold; color: Theme.text; text: title; Layout.fillWidth: true }
                Rectangle {
                    implicitWidth: stLbl.implicitWidth + 18; implicitHeight: 22; radius: 11
                    color: good ? Qt.alpha(Theme.green, 0.16) : Qt.alpha(Theme.yellow, 0.16)
                    QQC2.Label { id: stLbl; anchors.centerIn: parent; font.pointSize: 9
                                 text: good ? Lingua.t("Protetto") : Lingua.t("Da guardare"); color: good ? Theme.green : Theme.yellow }
                }
            }
        }
    }
    component Note: QQC2.Label { Layout.fillWidth: true; wrapMode: Text.Wrap; opacity: 0.8 }
    // riga con interruttore: il valore torna sempre a quello vero del sistema (anche se annulli la password)
    component Toggle: RowLayout {
        id: tg
        property string label
        property string hint
        property bool value
        property string cosa
        Layout.fillWidth: true
        ColumnLayout { Layout.maximumWidth: 9999;
            Layout.fillWidth: true; spacing: 2
            QQC2.Label { text: tg.label }
            Note { visible: tg.hint !== ""; text: tg.hint; font.pointSize: 9 }
        }
        QQC2.BusyIndicator { visible: sic.busy === tg.cosa; running: visible; implicitWidth: 22; implicitHeight: 22 }
        QQC2.Switch {
            checked: tg.value
            enabled: page.pronto && page.libero
            onToggled: { sic.imposta(tg.cosa, checked ? "on" : "off"); checked = Qt.binding(() => tg.value) }
        }
    }

    QQC2.ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth; rightPadding: 0
        ColumnLayout {
            width: parent.width - 44
            x: 22
            spacing: 16

            // ---- attivazione (una volta sola)
            Rectangle {
                visible: !page.pronto && st.adblock !== undefined
                Layout.fillWidth: true
                implicitHeight: actCol.implicitHeight + 28
                radius: 16; color: Qt.alpha(page.accent, 0.10); border.color: Qt.alpha(page.accent, 0.4)
                ColumnLayout {
                    id: actCol
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
                    Note { text: !sic.amministra ? Lingua.t("Qui vedi lo stato. Per cambiare qualcosa chiedi a chi amministra questo PC.") : Lingua.t("Per poter cambiare queste impostazioni da qui, lancia una volta questo comando nel terminale (ti chiederà la password). Intanto vedi già lo stato attuale.") }
                    RowLayout {
                        visible: sic.amministra
                        Layout.fillWidth: true
                        QQC2.TextField { Layout.fillWidth: true; readOnly: true; text: sic.setupCmd; font.family: "JetBrains Mono"; font.pixelSize: 12 }
                        QQC2.Button { text: Lingua.t("Copia"); icon.name: "edit-copy"; onClicked: sic.copy(sic.setupCmd) }
                        QQC2.Button { text: Lingua.t("Fatto, ricontrolla"); icon.name: "view-refresh"; onClicked: sic.refresh() }
                    }
                }
            }

            // ---- blocco pubblicita'
            Card {
                title: Lingua.t("Blocco pubblicità e siti dannosi"); icon: "security-high"
                good: !!(st.adblock && st.adblock.on)
                Toggle {
                    label: Lingua.t("Blocca pubblicità, tracciamento e siti pericolosi")
                    hint: st.adblock && st.adblock.on
                          ? Lingua.t("%1 siti bloccati in tutto il sistema · elenco del %2, si aggiorna da solo ogni settimana", Number(st.adblock.domini).toLocaleString(Qt.locale(Lingua.regione()), "f", 0), page.giorno(st.adblock.data))
                          : Lingua.t("Spento: ogni sito si apre, anche quelli di pubblicità e malware.")
                    value: !!(st.adblock && st.adblock.on); cosa: "adblock"
                }
                RowLayout {
                    visible: !!(st.adblock && st.adblock.on)
                    QQC2.Button { text: Lingua.t("Aggiorna l'elenco ora"); icon.name: "view-refresh"; enabled: page.pronto && page.libero
                                  onClicked: sic.imposta("adblock", "aggiorna") }
                    QQC2.Button { text: consCol.visible ? Lingua.t("Chiudi siti consentiti") : Lingua.t("Siti consentiti (%1)", (st.consentiti || []).length)
                                  icon.name: "list-add"; flat: true; onClicked: consCol.visible = !consCol.visible }
                }
                ColumnLayout {
                    id: consCol
                    visible: false
                    Layout.fillWidth: true
                    Note { text: Lingua.t("Un sito non funziona per colpa del blocco? Scrivilo qui (uno per riga, ad es. esempio.it) e salva."); font.pointSize: 9 }
                    QQC2.TextArea {
                        id: consText
                        Layout.fillWidth: true; Layout.preferredHeight: 110
                        text: (st.consentiti || []).join("\n")
                        placeholderText: "esempio.it"
                        font.family: "JetBrains Mono"; font.pixelSize: 13
                    }
                    RowLayout {
                        QQC2.Button { text: Lingua.t("Salva"); icon.name: "document-save"; highlighted: true; enabled: page.pronto && page.libero
                                      onClicked: { const bad = sic.consenti(consText.text); scarti.text = bad ? Lingua.t("Non validi, scartati: %1", bad) : "" } }
                        QQC2.Label { id: scarti; color: Theme.yellow; Layout.fillWidth: true; wrapMode: Text.Wrap }
                    }
                }
            }

            // ---- firewall
            Card {
                title: Lingua.t("Firewall"); icon: "network-firewall"
                good: !!(st.firewall && st.firewall.on)
                Toggle {
                    label: Lingua.t("Firewall acceso")
                    hint: st.firewall && st.firewall.on ? Lingua.t("Dall'esterno si raggiunge solo quello che apri qui sotto.") : Lingua.t("Spento: il PC è esposto a chiunque sia sulla tua stessa rete.")
                    value: !!(st.firewall && st.firewall.on); cosa: "firewall"
                }
                Toggle {
                    label: Lingua.t("Telefono"); hint: Lingua.t("Notifiche, file e appunti col telefono.")
                    value: !!(st.firewall && st.firewall.telefono); cosa: "telefono"
                }
                Toggle {
                    label: Lingua.t("AirPlay verso il PC"); hint: Lingua.t("Per mandare video e schermo dall'iPhone al PC.")
                    value: !!(st.firewall && st.firewall.airplay); cosa: "airplay"
                }
            }

            // ---- accesso remoto
            Card {
                title: Lingua.t("Accesso remoto (SSH)"); icon: "network-connect"
                good: !st.ssh
                Toggle {
                    label: Lingua.t("Permetti di comandare il PC da un altro computer")
                    hint: st.ssh ? Lingua.t("Acceso: chi conosce la tua password può entrare dalla rete. Spegnilo quando non serve.")
                                 : Lingua.t("Spento (consigliato se non lo usi).")
                    value: !!st.ssh; cosa: "ssh"
                }
            }

            // ---- opzioni avanzate
            RowLayout {
                Layout.fillWidth: true
                QQC2.Button {
                    flat: true; icon.name: page.avanzate ? "go-down" : "go-next"
                    text: Lingua.t("Opzioni avanzate"); onClicked: page.avanzate = !page.avanzate
                }
                Item { Layout.fillWidth: true }
            }
            Card {
                visible: page.avanzate
                title: Lingua.t("Aggiornamenti di sicurezza automatici"); icon: "update-high"
                good: !!(st.aggiornamenti && st.aggiornamenti.on)
                Toggle {
                    label: Lingua.t("Installa da solo gli aggiornamenti di sicurezza")
                    hint: Lingua.t("Solo le correzioni di sicurezza, ogni giorno in sottofondo. Il PC non si riavvia mai da solo; il resto lo aggiorni tu da Mocha Store.")
                    value: !!(st.aggiornamenti && st.aggiornamenti.on); cosa: "aggiornamenti"
                }
            }
            Card {
                visible: page.avanzate
                title: Lingua.t("Backup dei tuoi file"); icon: "folder-sync"
                good: !!(st.backup && st.backup.periodico)
                Note {
                    text: !(st.backup && st.backup.installato) ? Lingua.t("Déjà Dup non è ancora installato: lo installa il comando di attivazione qui sopra.")
                        : st.backup.periodico ? (st.backup.ultimo ? Lingua.t("Backup automatico acceso · ultimo il %1.", page.giorno(st.backup.ultimo)) : Lingua.t("Backup automatico acceso · nessun backup ancora fatto."))
                        : Lingua.t("Non configurato: se il disco si rompe, foto e documenti sono persi. Bastano un disco esterno o Google Drive.")
                }
                RowLayout {
                    visible: !!(st.backup && st.backup.installato)
                    QQC2.Button { text: st.backup && st.backup.periodico ? Lingua.t("Impostazioni del backup") : Lingua.t("Configura il backup")
                                  icon.name: "configure"; highlighted: !(st.backup && st.backup.periodico); onClicked: sic.apriBackup() }
                    QQC2.Button { visible: !!(st.backup && st.backup.periodico); text: Lingua.t("Fai un backup ora"); icon.name: "document-save-all"
                                  onClicked: sic.backupOra() }
                }
                Note { text: Lingua.t("Il backup è dei file della tua cartella personale. Il sistema ha già le sue snapshot (pagina Store e avvio)."); font.pointSize: 9 }
            }
            Note {
                visible: page.avanzate
                font.pointSize: 9
                text: Lingua.t("Da sapere: il disco non è cifrato (si sistema reinstallando, con Mocha OS) e Secure Boot è spento (si accende dal BIOS).")
            }

            QQC2.Label { visible: sic.msg !== ""; text: sic.msg; color: page.accent; Layout.fillWidth: true; wrapMode: Text.Wrap }
            Item { implicitHeight: 16 }
        }
    }
}
