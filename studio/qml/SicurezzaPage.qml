import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Mocha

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
        return d.toLocaleDateString(Qt.locale("it_IT"), "d MMMM")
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
                                 text: good ? "Protetto" : "Da guardare"; color: good ? Theme.green : Theme.yellow }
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
        contentWidth: availableWidth
        ColumnLayout {
            width: Math.min(parent.width - 48, 900)
            x: 24
            spacing: 16
            Item { implicitHeight: 8 }
            QQC2.Label { text: "Sicurezza e rete"; font.family: "Inter Display"; font.pixelSize: 28; font.weight: Font.Bold; color: Theme.text }
            Note { text: "Le protezioni del PC in un posto solo. Ogni cambio chiede la password di sistema, poi per qualche minuto non la richiede." }

            // ---- attivazione (una volta sola)
            Rectangle {
                visible: !page.pronto && st.adblock !== undefined
                Layout.fillWidth: true
                implicitHeight: actCol.implicitHeight + 28
                radius: 16; color: Qt.alpha(page.accent, 0.10); border.color: Qt.alpha(page.accent, 0.4)
                ColumnLayout {
                    id: actCol
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
                    Note { text: !sic.amministra ? "Qui vedi lo stato. Per cambiare qualcosa chiedi a chi amministra questo PC." : "Per poter cambiare queste impostazioni da qui, lancia una volta questo comando nel terminale (ti chiederà la password). Intanto vedi già lo stato attuale." }
                    RowLayout {
                        visible: sic.amministra
                        Layout.fillWidth: true
                        QQC2.TextField { Layout.fillWidth: true; readOnly: true; text: sic.setupCmd; font.family: "JetBrains Mono"; font.pixelSize: 12 }
                        QQC2.Button { text: "Copia"; icon.name: "edit-copy"; onClicked: sic.copy(sic.setupCmd) }
                        QQC2.Button { text: "Fatto, ricontrolla"; icon.name: "view-refresh"; onClicked: sic.refresh() }
                    }
                }
            }

            // ---- blocco pubblicita'
            Card {
                title: "Blocco pubblicità e siti dannosi"; icon: "security-high"
                good: !!(st.adblock && st.adblock.on)
                Toggle {
                    label: "Blocca pubblicità, tracciamento e siti pericolosi"
                    hint: st.adblock && st.adblock.on
                          ? Number(st.adblock.domini).toLocaleString(Qt.locale("it_IT"), "f", 0) + " siti bloccati in tutto il sistema · elenco del " + page.giorno(st.adblock.data) + ", si aggiorna da solo ogni settimana"
                          : "Spento: ogni sito si apre, anche quelli di pubblicità e malware."
                    value: !!(st.adblock && st.adblock.on); cosa: "adblock"
                }
                RowLayout {
                    visible: !!(st.adblock && st.adblock.on)
                    QQC2.Button { text: "Aggiorna l'elenco ora"; icon.name: "view-refresh"; enabled: page.pronto && page.libero
                                  onClicked: sic.imposta("adblock", "aggiorna") }
                    QQC2.Button { text: consCol.visible ? "Chiudi siti consentiti" : "Siti consentiti (" + (st.consentiti || []).length + ")"
                                  icon.name: "list-add"; flat: true; onClicked: consCol.visible = !consCol.visible }
                }
                ColumnLayout {
                    id: consCol
                    visible: false
                    Layout.fillWidth: true
                    Note { text: "Un sito non funziona per colpa del blocco? Scrivilo qui (uno per riga, ad es. esempio.it) e salva."; font.pointSize: 9 }
                    QQC2.TextArea {
                        id: consText
                        Layout.fillWidth: true; Layout.preferredHeight: 110
                        text: (st.consentiti || []).join("\n")
                        placeholderText: "esempio.it"
                        font.family: "JetBrains Mono"; font.pixelSize: 13
                    }
                    RowLayout {
                        QQC2.Button { text: "Salva"; icon.name: "document-save"; highlighted: true; enabled: page.pronto && page.libero
                                      onClicked: { const bad = sic.consenti(consText.text); scarti.text = bad ? "Non validi, scartati: " + bad : "" } }
                        QQC2.Label { id: scarti; color: Theme.yellow; Layout.fillWidth: true; wrapMode: Text.Wrap }
                    }
                }
            }

            // ---- firewall
            Card {
                title: "Firewall"; icon: "network-firewall"
                good: !!(st.firewall && st.firewall.on)
                Toggle {
                    label: "Firewall acceso"
                    hint: st.firewall && st.firewall.on ? "Dall'esterno si raggiunge solo quello che apri qui sotto." : "Spento: il PC è esposto a chiunque sia sulla tua stessa rete."
                    value: !!(st.firewall && st.firewall.on); cosa: "firewall"
                }
                Toggle {
                    label: "Telefono"; hint: "Notifiche, file e appunti col telefono."
                    value: !!(st.firewall && st.firewall.telefono); cosa: "telefono"
                }
                Toggle {
                    label: "AirPlay verso il PC"; hint: "Per mandare video e schermo dall'iPhone al PC."
                    value: !!(st.firewall && st.firewall.airplay); cosa: "airplay"
                }
            }

            // ---- accesso remoto
            Card {
                title: "Accesso remoto (SSH)"; icon: "network-connect"
                good: !st.ssh
                Toggle {
                    label: "Permetti di comandare il PC da un altro computer"
                    hint: st.ssh ? "Acceso: chi conosce la tua password può entrare dalla rete. Spegnilo quando non serve."
                                 : "Spento (consigliato se non lo usi)."
                    value: !!st.ssh; cosa: "ssh"
                }
            }

            // ---- opzioni avanzate
            RowLayout {
                Layout.fillWidth: true
                QQC2.Button {
                    flat: true; icon.name: page.avanzate ? "go-down" : "go-next"
                    text: "Opzioni avanzate"; onClicked: page.avanzate = !page.avanzate
                }
                Item { Layout.fillWidth: true }
            }
            Card {
                visible: page.avanzate
                title: "Aggiornamenti di sicurezza automatici"; icon: "update-high"
                good: !!(st.aggiornamenti && st.aggiornamenti.on)
                Toggle {
                    label: "Installa da solo gli aggiornamenti di sicurezza"
                    hint: "Solo le correzioni di sicurezza, ogni giorno in sottofondo. Il PC non si riavvia mai da solo; il resto lo aggiorni tu da Mocha Store."
                    value: !!(st.aggiornamenti && st.aggiornamenti.on); cosa: "aggiornamenti"
                }
            }
            Card {
                visible: page.avanzate
                title: "Backup dei tuoi file"; icon: "folder-sync"
                good: !!(st.backup && st.backup.periodico)
                Note {
                    text: !(st.backup && st.backup.installato) ? "Déjà Dup non è ancora installato: lo installa il comando di attivazione qui sopra."
                        : st.backup.periodico ? "Backup automatico acceso" + (st.backup.ultimo ? " · ultimo il " + page.giorno(st.backup.ultimo) : " · nessun backup ancora fatto") + "."
                        : "Non configurato: se il disco si rompe, foto e documenti sono persi. Bastano un disco esterno o Google Drive."
                }
                RowLayout {
                    visible: !!(st.backup && st.backup.installato)
                    QQC2.Button { text: st.backup && st.backup.periodico ? "Impostazioni del backup" : "Configura il backup"
                                  icon.name: "configure"; highlighted: !(st.backup && st.backup.periodico); onClicked: sic.apriBackup() }
                    QQC2.Button { visible: !!(st.backup && st.backup.periodico); text: "Fai un backup ora"; icon.name: "document-save-all"
                                  onClicked: sic.backupOra() }
                }
                Note { text: "Il backup è dei file della tua cartella personale. Il sistema ha già le sue snapshot (pagina Store e avvio)."; font.pointSize: 9 }
            }
            Note {
                visible: page.avanzate
                font.pointSize: 9
                text: "Da sapere: il disco non è cifrato (si sistema reinstallando, con Mocha OS) e Secure Boot è spento (si accende dal BIOS)."
            }

            QQC2.Label { visible: sic.msg !== ""; text: sic.msg; color: page.accent; Layout.fillWidth: true; wrapMode: Text.Wrap }
            Item { implicitHeight: 16 }
        }
    }
}
