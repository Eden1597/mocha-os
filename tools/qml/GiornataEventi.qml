import QtQuick
import org.kde.plasma.workspace.calendar as PlasmaCalendar

// Il calendario di KDE per Giornata. Sta da solo perché è lento a caricarsi: la finestra si apre prima e gli impegni arrivano subito dopo.
Item {
    PlasmaCalendar.EventPluginsManager { id: plugins; enabledPlugins: ["pimevents", "holidaysevents"] }
    PlasmaCalendar.Calendar { id: cal; days: 7; weeks: 6; firstDayOfWeek: 1; today: new Date()
        Component.onCompleted: daysModel.setPluginsManager(plugins) }
    function del(giorno) { return cal.daysModel.eventsForDate(giorno) || [] }
}
