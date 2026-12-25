#include "testata.h"
#include <KConfigGroup>
#include <KDecoration3/DecorationShadow>
#include <KDecoration3/ScaleHelpers>
#include <KPluginFactory>
#include <KService>
#include <KSharedConfig>
#include <QFontDatabase>
#include <QFontMetricsF>
#include <QPainter>
#include <QPainterPath>
#include <cmath>
#include <map>

using namespace KDecoration3;
K_PLUGIN_FACTORY_WITH_JSON(MochaTestataFactory, "testata.json", registerPlugin<Mocha::Testata>();)

namespace Mocha
{
// I colori e la velocità delle animazioni valgono per tutte le finestre: si rileggono quando cambia il tema.
struct Stile {
    QColor accento{0xf2, 0xb4, 0x8c};
    qreal passo = 1;
    int opacita = 74; // la stessa delle barre degli strumenti di Darkly, così le due superfici sembrano una sola
    void leggi()
    {
        KConfig g(QStringLiteral("kdeglobals"), KConfig::FullConfig);
        accento = g.group(QStringLiteral("Colors:Window")).readEntry("DecorationFocus", accento);
        passo = std::max(0.0, g.group(QStringLiteral("KDE")).readEntry("AnimationDurationFactor", 1.0));
        KConfig d(QStringLiteral("darklyrc"), KConfig::NoGlobals);
        opacita = std::clamp(d.group(QStringLiteral("Style")).readEntry("ToolBarOpacity", 74), 40, 100);
    }
};
static Stile &stile()
{
    static Stile s = [] {
        Stile n;
        n.leggi();
        return n;
    }();
    return s;
}

QColor Testata::accento() { return stile().accento; }
int Testata::durata(int ms) { return qRound(ms * stile().passo); }

Testata::Testata(QObject *parent, const QVariantList &args)
    : Decoration(parent, args)
{
}
Testata::~Testata() = default;

bool Testata::init()
{
    auto w = window();
    auto s = settings();
    m_attiva = w->isActive() ? 1 : 0;

    creaPulsanti();
    auto rifai = [this] {
        creaPulsanti();
        disponi();
        update();
    };
    connect(s.get(), &DecorationSettings::decorationButtonsLeftChanged, this, rifai);
    connect(s.get(), &DecorationSettings::decorationButtonsRightChanged, this, rifai);

    m_anima.setStartValue(0.0);
    m_anima.setEndValue(1.0);
    connect(&m_anima, &QVariantAnimation::valueChanged, this, [this](const QVariant &v) {
        m_attiva = v.toReal();
        update();
    });
    connect(w, &DecoratedWindow::activeChanged, this, [this](bool attiva) {
        ombra();
        const int ms = durata(180);
        if (ms <= 0) {
            m_attiva = attiva;
            update();
            return;
        }
        m_anima.setDuration(ms);
        m_anima.setDirection(attiva ? QAbstractAnimation::Forward : QAbstractAnimation::Backward);
        if (m_anima.state() != QAbstractAnimation::Running) {
            m_anima.start();
        }
    });
    auto titolo = [this] {
        separaTitolo();
        update(titleBar());
    };
    connect(w, &DecoratedWindow::captionChanged, this, titolo);
    connect(w, &DecoratedWindow::paletteChanged, this, [this] {
        stile().leggi();
        update();
    });
    connect(w, &DecoratedWindow::iconChanged, this, titolo); // con l'icona arriva anche il nome vero dell'app
    auto rimisura = [this] { misura(); };
    connect(w, &DecoratedWindow::widthChanged, this, rimisura);
    connect(w, &DecoratedWindow::maximizedChanged, this, rimisura);
    connect(w, &DecoratedWindow::maximizedHorizontallyChanged, this, rimisura);
    connect(w, &DecoratedWindow::maximizedVerticallyChanged, this, rimisura);
    connect(w, &DecoratedWindow::adjacentScreenEdgesChanged, this, rimisura);
    connect(w, &DecoratedWindow::shadedChanged, this, rimisura);
    connect(w, &DecoratedWindow::nextScaleChanged, this, rimisura);
    connect(w, &DecoratedWindow::scaleChanged, this, rimisura);
    connect(s.get(), &DecorationSettings::reconfigured, this, [this] {
        stile().leggi();
        misura();
        update();
    });
    // KWin ritaglia la sfocatura con i bordi che ha in quel momento: quando cambiano dal vivo va ridata, o resta una striscia nitida
    connect(this, &Decoration::bordersChanged, this, [this] {
        setBlurRegion(QRegion());
        sfocatura();
    }, Qt::QueuedConnection);
    separaTitolo();
    misura();
    return true;
}

void Testata::creaPulsanti()
{
    for (auto b : m_sinistra + m_destra) {
        b->deleteLater();
    }
    m_sinistra.clear();
    m_destra.clear();
    const auto a = settings()->decorationButtonsLeft(), z = settings()->decorationButtonsRight();
    // l'icona dell'app è sempre la prima a sinistra e apre il menu della finestra
    if (!a.contains(DecorationButtonType::Menu) && !z.contains(DecorationButtonType::Menu)) {
        m_sinistra << new Pulsante(DecorationButtonType::Menu, this, this);
    }
    for (auto t : a) {
        if (t != DecorationButtonType::Spacer) {
            m_sinistra << new Pulsante(t, this, this);
        }
    }
    for (auto t : z) {
        if (t != DecorationButtonType::Spacer) {
            m_destra << new Pulsante(t, this, this);
        }
    }
    for (auto b : m_sinistra + m_destra) { // chi compare o sparisce sposta gli altri
        connect(b, &DecorationButton::visibilityChanged, this, [this] {
            disponi();
            update();
        });
    }
}

bool Testata::pieno() const { return window()->isMaximized(); }

BorderRadius Testata::angoli() const
{
    // una finestra affiancata è squadrata dove tocca il bordo dello schermo
    const auto e = window()->adjacentScreenEdges();
    const bool so = window()->isMaximizedVertically(), or_ = window()->isMaximizedHorizontally();
    const bool su = so || (e & Qt::TopEdge), giu = so || (e & Qt::BottomEdge), sx = or_ || (e & Qt::LeftEdge), dx = or_ || (e & Qt::RightEdge);
    const qreal r = pieno() ? 0 : Angolo;
    return BorderRadius(su || sx ? 0 : r, su || dx ? 0 : r, giu || dx ? 0 : r, giu || sx ? 0 : r);
}

static QPainterPath sagoma(const QRectF &r, const BorderRadius &a, bool sotto)
{
    QPainterPath p;
    const qreal tl = a.topLeft(), tr = a.topRight(), br = sotto ? a.bottomRight() : 0, bl = sotto ? a.bottomLeft() : 0;
    p.moveTo(r.left() + tl, r.top());
    p.lineTo(r.right() - tr, r.top());
    p.arcTo(r.right() - 2 * tr, r.top(), 2 * tr, 2 * tr, 90, -90);
    p.lineTo(r.right(), r.bottom() - br);
    p.arcTo(r.right() - 2 * br, r.bottom() - 2 * br, 2 * br, 2 * br, 0, -90);
    p.lineTo(r.left() + bl, r.bottom());
    p.arcTo(r.left(), r.bottom() - 2 * bl, 2 * bl, 2 * bl, 270, -90);
    p.lineTo(r.left(), r.top() + tl);
    p.arcTo(r.left(), r.top(), 2 * tl, 2 * tl, 180, -90);
    p.closeSubpath();
    return p;
}

// borderTop() resta quello vecchio finché KWin non applica lo stato nuovo: per disegnare si usa questa
qreal Testata::alto() const { return snapToPixelGrid(Altezza, window()->nextScale()); }

void Testata::misura()
{
    const qreal scala = window()->nextScale();
    const qreal alto = this->alto();
    setBorders(QMarginsF(0, alto, 0, 0));
    const qreal presa = settings()->largeSpacing();
    setResizeOnlyBorders(QMarginsF(window()->isMaximizedHorizontally() ? 0 : presa, 0, window()->isMaximizedHorizontally() ? 0 : presa, window()->isMaximizedVertically() || window()->isShaded() ? 0 : presa));
    setTitleBar(QRectF(0, 0, size().width(), alto));
    const BorderRadius a = angoli();
    // gli angoli in alto li disegna la testata; quelli in basso sono dell'app e li taglia KWin
    setBorderRadius(window()->isShaded() ? BorderRadius() : BorderRadius(0, 0, a.bottomRight(), a.bottomLeft()));
    if (pieno()) {
        setBorderOutline(BorderOutline());
    } else {
        setBorderOutline(BorderOutline(std::max(pixelSize(scala), snapToPixelGrid(1, scala)), QColor(255, 255, 255, 20), a));
    }
    setOpaque(pieno() && stile().opacita >= 100);
    sfocatura();
    ombra();
    disponi();
    update();
}

void Testata::sfocatura()
{
    const QRectF r(0, 0, size().width(), alto());
    setBlurRegion(stile().opacita >= 100 ? QRegion() : QRegion(sagoma(r, angoli(), window()->isShaded()).toFillPolygon().toPolygon()));
}

void Testata::disponi()
{
    const qreal alto = this->alto();
    auto metti = [&](QList<Pulsante *> lista, bool destra) {
        qreal x = destra ? size().width() - Margine : Margine;
        if (destra) {
            std::reverse(lista.begin(), lista.end());
        }
        for (auto b : lista) {
            if (!b->isVisible()) {
                continue;
            }
            const qreal lato = b->type() == DecorationButtonType::Menu ? Icona : Cerchio;
            const qreal px = destra ? x - lato : x;
            b->setGeometry(QRectF(snapToPixelGrid(px, window()->scale()), snapToPixelGrid((alto - lato) / 2, window()->scale()), lato, lato));
            x += (destra ? -1 : 1) * (lato + Passo - Cerchio);
        }
    };
    metti(m_sinistra, false);
    metti(m_destra, true);
}

// «Home — Dolphin» diventa nome «Dolphin» e titolo «Home». Se il nome dell'app non si sa, resta il solo titolo.
void Testata::separaTitolo()
{
    static std::map<QString, QString> nomi;
    const QString classe = window()->windowClass().section(QLatin1Char(' '), -1);
    auto it = nomi.find(classe);
    if (it == nomi.end()) {
        QString n;
        if (!classe.isEmpty()) {
            auto sv = KService::serviceByDesktopName(classe);
            if (!sv) {
                sv = KService::serviceByDesktopName(classe.toLower());
            }
            if (sv) {
                n = sv->name();
            }
        }
        it = nomi.emplace(classe, n).first;
    }
    QString nome = it->second, t = window()->caption().trimmed();
    static const QStringList stacchi{QStringLiteral(" — "), QStringLiteral(" – "), QStringLiteral(" - ")};
    for (const QString &s : stacchi) {
        const int i = t.lastIndexOf(s);
        if (i <= 0) {
            continue;
        }
        const QString coda = t.mid(i + s.size()).trimmed();
        if (nome.isEmpty() && s != stacchi.last()) {
            nome = coda;
        }
        if (!nome.isEmpty() && (coda.compare(nome, Qt::CaseInsensitive) == 0 || nome.contains(coda, Qt::CaseInsensitive) || coda.contains(nome, Qt::CaseInsensitive))) {
            t = t.left(i).trimmed();
        }
        break;
    }
    if (nome.isEmpty()) {
        nome = t;
        t.clear();
    } else if (t.compare(nome, Qt::CaseInsensitive) == 0) {
        t.clear();
    }
    m_nome = nome;
    m_titolo = t;
}

QColor Testata::testo(qreal opacita) const
{
    QColor c = window()->color(ColorGroup::Active, ColorRole::Foreground);
    c.setAlphaF(std::clamp(opacita, 0.0, 1.0));
    return c;
}

void Testata::paint(QPainter *p, const QRectF &area)
{
    const QRectF r(0, 0, size().width(), alto());
    p->save();
    p->setRenderHint(QPainter::Antialiasing);
    p->setPen(Qt::NoPen);
    const QPainterPath forma = sagoma(r, angoli(), window()->isShaded());
    QColor vetro = window()->color(ColorGroup::Active, ColorRole::TitleBar);
    vetro.setAlphaF(stile().opacita / 100.0);
    p->fillPath(forma, vetro);
    if (m_attiva > 0) { // l'accento di Glass, che sfuma a zero dove comincia l'app
        QColor su = accento(), giu = accento();
        su.setAlphaF(0.10 * m_attiva);
        giu.setAlphaF(0);
        QLinearGradient g(r.topLeft(), r.bottomLeft());
        g.setColorAt(0, su);
        g.setColorAt(1, giu);
        p->fillPath(forma, g);
    }

    // testi, fra i due gruppi di pulsanti
    qreal da = Margine, a = r.width() - Margine;
    for (auto b : std::as_const(m_sinistra)) {
        if (b->isVisible()) {
            da = std::max(da, b->geometry().right() + MargineTesto);
        }
    }
    for (auto b : std::as_const(m_destra)) {
        if (b->isVisible()) {
            a = std::min(a, b->geometry().left() - MargineTesto);
        }
    }
    const qreal largo = a - da;
    if (largo >= 48) {
        static const bool display = QFontDatabase::families().contains(QStringLiteral("Inter Display"));
        QFont fn = settings()->font(), ft = settings()->font();
        if (display) {
            fn.setFamily(QStringLiteral("Inter Display"));
        }
        fn.setPixelSize(16);
        fn.setWeight(QFont::Bold);
        ft.setPixelSize(12);
        ft.setWeight(QFont::Normal);
        const bool due = !m_titolo.isEmpty();
        p->setFont(fn);
        p->setPen(testo(0.82 + 0.18 * m_attiva));
        p->drawText(QRectF(da, due ? 8 : 0, largo, due ? 22 : r.height()), Qt::AlignVCenter | Qt::AlignLeft | Qt::TextSingleLine,
                    QFontMetricsF(fn).elidedText(m_nome, Qt::ElideRight, largo));
        if (due) {
            p->setFont(ft);
            p->setPen(testo(0.80 + 0.15 * m_attiva));
            p->drawText(QRectF(da, 28, largo, 17), Qt::AlignVCenter | Qt::AlignLeft | Qt::TextSingleLine,
                        QFontMetricsF(ft).elidedText(m_titolo, Qt::ElideMiddle, largo));
        }
    }
    p->restore();
    for (auto b : m_sinistra + m_destra) {
        b->paint(p, area);
    }
}

// ---------------------------------------------------------------- ombra
static void sfoca(std::vector<float> &v, int w, int h, int raggio)
{
    std::vector<float> t(v.size());
    for (int giro = 0; giro < 3; ++giro) {
        for (int asse = 0; asse < 2; ++asse) {
            const int n = asse ? h : w, m = asse ? w : h, passo = asse ? w : 1, riga = asse ? 1 : w;
            for (int j = 0; j < m; ++j) {
                float somma = 0;
                for (int i = -raggio; i < n; ++i) {
                    if (i + raggio < n) {
                        somma += v[j * riga + (i + raggio) * passo];
                    }
                    if (i - raggio - 1 >= 0) {
                        somma -= v[j * riga + (i - raggio - 1) * passo];
                    }
                    if (i >= 0) {
                        t[j * riga + i * passo] = somma / (2 * raggio + 1);
                    }
                }
            }
            v.swap(t);
        }
    }
}

void Testata::ombra()
{
    if (pieno()) {
        setShadow(nullptr);
        return;
    }
    const BorderRadius a = angoli();
    const bool att = window()->isActive();
    const int chiave = (a.topLeft() > 0) | (a.topRight() > 0) << 1 | (a.bottomRight() > 0) << 2 | (a.bottomLeft() > 0) << 3 | att << 4;
    static std::map<int, std::shared_ptr<DecorationShadow>> pronte; // una per forma, condivisa fra le finestre
    auto &s = pronte[chiave];
    if (!s) {
        constexpr int Giro = 48, Giu = 10, Meta = int(Angolo) + 40, Lato = 2 * Meta + 1, Tot = Lato + 2 * Giro;
        const QRectF box(Giro, Giro, Lato, Lato);
        const QPainterPath forma = sagoma(box, a, true);
        QImage nero(Tot, Tot, QImage::Format_ARGB32_Premultiplied);
        nero.fill(Qt::transparent);
        QPainter p(&nero);
        p.setRenderHint(QPainter::Antialiasing);
        p.fillPath(forma.translated(0, Giu), Qt::black);
        p.end();
        std::vector<float> v(Tot * Tot);
        for (int y = 0; y < Tot; ++y) {
            for (int x = 0; x < Tot; ++x) {
                v[y * Tot + x] = qAlpha(reinterpret_cast<const QRgb *>(nero.constScanLine(y))[x]) / 255.0f;
            }
        }
        sfoca(v, Tot, Tot, 11);
        const float forza = att ? 0.55f : 0.36f;
        for (int y = 0; y < Tot; ++y) {
            auto riga = reinterpret_cast<QRgb *>(nero.scanLine(y));
            for (int x = 0; x < Tot; ++x) {
                riga[x] = qRgba(0, 0, 0, qRound(v[y * Tot + x] * forza * 255));
            }
        }
        QPainter q(&nero); // sotto la finestra niente ombra: il vetro è trasparente
        q.setRenderHint(QPainter::Antialiasing);
        q.setCompositionMode(QPainter::CompositionMode_DestinationOut);
        q.fillPath(forma, Qt::black);
        q.end();
        s = std::make_shared<DecorationShadow>();
        s->setPadding(QMarginsF(Giro, Giro, Giro, Giro));
        s->setInnerShadowRect(QRectF(Giro + Meta, Giro + Meta, 1, 1));
        s->setShadow(nero);
    }
    setShadow(s);
}
}
#include "testata.moc"
