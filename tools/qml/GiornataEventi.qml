import QtQuick
import org.kde.plasma.workspace.calendar as PlasmaCalendar

// Il calendario di KDE per Giornata e per l'isola. Sta da solo perché è lento a caricarsi: la finestra si apre prima e gli impegni arrivano subito dopo.
Item {
    PlasmaCalendar.EventPluginsManager { id: plugins; enabledPlugins: ["pimevents", "holidaysevents"] }
    PlasmaCalendar.Calendar { id: cal; days: 7; weeks: 6; firstDayOfWeek: 1; today: new Date()
        Component.onCompleted: daysModel.setPluginsManager(plugins) }
    function mostra(giorno) {      // solo se cambia mese: rifare il mese costa
        const d = cal.displayedDate
        if (d.getMonth() !== giorno.getMonth() || d.getFullYear() !== giorno.getFullYear()) cal.displayedDate = giorno
    }
    function del(giorno) { return cal.daysModel.eventsForDate(giorno) || [] }
}
