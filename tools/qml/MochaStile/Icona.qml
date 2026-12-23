import org.kde.kirigami as Kirigami

// Le icone d'azione prendono il colore della scritta; quelle delle app restano com'erano (diventerebbero una sagoma piena).
Kirigami.Icon {
    property string nome
    property int px: 18
    implicitWidth: px; implicitHeight: px
    source: nome
    isMask: !/^(mochaglass|btrfs|org\.|com\.|io\.|\/)/.test(nome)
}
