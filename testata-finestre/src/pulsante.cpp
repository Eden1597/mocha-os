#include "testata.h"
#include <QIcon>
#include <QPainterPath>
#include <QPainter>

using namespace KDecoration3;
namespace Mocha
{
static const QColor Rosso(0xf3, 0x8b, 0xa8);

Pulsante::Pulsante(DecorationButtonType tipo, Testata *testata, QObject *parent)
    : DecorationButton(tipo, testata, parent)
    , m_testata(testata)
{
    const qreal lato = tipo == DecorationButtonType::Menu ? Icona : Cerchio;
    setGeometry(QRectF(0, 0, lato, lato));
    m_anima.setStartValue(0.0);
    m_anima.setEndValue(1.0);
    connect(&m_anima, &QVariantAnimation::valueChanged, this, [this](const QVariant &v) {
        m_sopra = v.toReal();
        update();
    });
    connect(this, &DecorationButton::hoveredChanged, this, [this](bool sopra) {
        const int ms = Testata::durata(120);
        if (ms <= 0) {
            m_sopra = sopra ? 1 : 0;
            update();
            return;
        }
        m_anima.setDuration(ms);
        m_anima.setDirection(sopra ? QAbstractAnimation::Forward : QAbstractAnimation::Backward);
        if (m_anima.state() != QAbstractAnimation::Running) {
            m_anima.start();
        }
    });
    auto w = testata->window();
    switch (tipo) { // un pulsante che la finestra non può usare non si vede
    case DecorationButtonType::Close:
        setVisible(w->isCloseable());
        connect(w, &DecoratedWindow::closeableChanged, this, &Pulsante::setVisible);
        break;
    case DecorationButtonType::Maximize:
        setVisible(w->isMaximizeable());
        connect(w, &DecoratedWindow::maximizeableChanged, this, &Pulsante::setVisible);
        break;
    case DecorationButtonType::Minimize:
        setVisible(w->isMinimizeable());
        connect(w, &DecoratedWindow::minimizeableChanged, this, &Pulsante::setVisible);
        break;
    case DecorationButtonType::ContextHelp:
        setVisible(w->providesContextHelp());
        connect(w, &DecoratedWindow::providesContextHelpChanged, this, &Pulsante::setVisible);
        break;
    case DecorationButtonType::Shade:
        setVisible(w->isShadeable());
        connect(w, &DecoratedWindow::shadeableChanged, this, &Pulsante::setVisible);
        break;
    case DecorationButtonType::Menu:
        connect(w, &DecoratedWindow::iconChanged, this, [this] { update(); });
        break;
    default:
        break;
    }
}

void Pulsante::segno(QPainter *p, const QColor &c) const
{
    p->setPen(QPen(c, 1.9, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
    p->setBrush(Qt::NoBrush);
    switch (type()) {
    case DecorationButtonType::Close:
        p->drawLine(QPointF(-4.5, -4.5), QPointF(4.5, 4.5));
        p->drawLine(QPointF(4.5, -4.5), QPointF(-4.5, 4.5));
        break;
    case DecorationButtonType::Minimize:
        p->drawLine(QPointF(-5, 0), QPointF(5, 0));
        break;
    case DecorationButtonType::Maximize:
        if (isChecked()) { // due riquadri: torna alla misura di prima
            p->drawRoundedRect(QRectF(-5, -2.2, 7.4, 7.4), 2.2, 2.2);
            QPainterPath l(QPointF(-1.8, -5.2));
            l.lineTo(3, -5.2);
            l.quadTo(5.2, -5.2, 5.2, -3);
            l.lineTo(5.2, 1.8);
            p->drawPath(l);
        } else {
            p->drawRoundedRect(QRectF(-4.6, -4.6, 9.2, 9.2), 2.6, 2.6);
        }
        break;
    case DecorationButtonType::KeepAbove:
        p->drawPolyline(QPolygonF{{-4, 0}, {0, -4}, {4, 0}});
        p->drawPolyline(QPolygonF{{-4, 5}, {0, 1}, {4, 5}});
        break;
    case DecorationButtonType::KeepBelow:
        p->drawPolyline(QPolygonF{{-4, 0}, {0, 4}, {4, 0}});
        p->drawPolyline(QPolygonF{{-4, -5}, {0, -1}, {4, -5}});
        break;
    case DecorationButtonType::Shade:
        p->drawLine(QPointF(-5, -4), QPointF(5, -4));
        p->drawPolyline(isChecked() ? QPolygonF{{-4, 0}, {0, 4}, {4, 0}} : QPolygonF{{-4, 4}, {0, 0}, {4, 4}});
        break;
    case DecorationButtonType::OnAllDesktops:
        p->setBrush(c);
        p->drawEllipse(QPointF(0, 0), isChecked() ? 3.4 : 1.6, isChecked() ? 3.4 : 1.6);
        break;
    case DecorationButtonType::ApplicationMenu:
        for (int y : {-4, 0, 4}) {
            p->drawLine(QPointF(-5, y), QPointF(5, y));
        }
        break;
    case DecorationButtonType::ContextHelp: {
        QFont f = p->font();
        f.setPixelSize(15);
        f.setWeight(QFont::DemiBold);
        p->setFont(f);
        p->drawText(QRectF(-10, -10, 20, 20), Qt::AlignCenter, QStringLiteral("?"));
        break;
    }
    default:
        break;
    }
}

void Pulsante::paint(QPainter *p, const QRectF &area)
{
    if (!isVisible() || !geometry().intersects(area)) {
        return;
    }
    const QRectF g = geometry();
    const qreal att = m_testata->attiva();
    p->save();
    p->setRenderHints(QPainter::Antialiasing | QPainter::SmoothPixmapTransform);
    if (type() == DecorationButtonType::Menu) {
        p->setOpacity(0.6 + 0.4 * att);
        m_testata->window()->icon().paint(p, g.toRect());
        p->restore();
        return;
    }
    const bool chiudi = type() == DecorationButtonType::Close;
    p->translate(g.center());
    if (isPressed()) {
        p->scale(0.94, 0.94);
    }
    // a riposo bianco 0.06 (solo se la finestra è attiva), col mouse 0.12, «Chiudi» rosso 0.22 come Chiudi.qml
    p->setPen(Qt::NoPen);
    QColor fondo(255, 255, 255);
    fondo.setAlphaF(0.06 * att * (chiudi ? 1 - m_sopra : 1) + (chiudi ? 0 : (0.12 - 0.06 * att) * m_sopra));
    p->setBrush(fondo);
    p->drawEllipse(QPointF(0, 0), Cerchio / 2, Cerchio / 2);
    if (chiudi && m_sopra > 0) {
        QColor r = Rosso;
        r.setAlphaF(0.22 * m_sopra);
        p->setBrush(r);
        p->drawEllipse(QPointF(0, 0), Cerchio / 2, Cerchio / 2);
    }
    QColor c = m_testata->testo(0.82 + 0.18 * std::max(att, m_sopra));
    if ((type() == DecorationButtonType::KeepAbove || type() == DecorationButtonType::KeepBelow || type() == DecorationButtonType::OnAllDesktops) && isChecked()) {
        c = Testata::accento();
    }
    segno(p, c);
    if (chiudi && m_sopra > 0) {
        QColor r = Rosso;
        r.setAlphaF(m_sopra);
        segno(p, r);
    }
    p->restore();
}
}
