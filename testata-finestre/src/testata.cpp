#include "testata.h"
#include <KConfigGroup>
#include <KDecoration3/DecorationShadow>
#include <KDecoration3/ScaleHelpers>
#include <KPluginFactory>
#include <KService>
#include <KSharedConfig>
#include <QFontDatabase>
#include <QFile>
#include <QFileSystemWatcher>
#include <QFontMetricsF>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMetaMethod>
#include <QPainter>
#include <QPainterPath>
#include <QStandardPaths>
#include <cmath>
#include <deque>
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

// Luce vera: dove cade la luce dello sfondo, in coordinate del desktop. La trova luce.py quando cambia lo sfondo.
// Senza file, o con uno sfondo che non ha una luce sola, l'ombra resta quella di sempre.
class Luce : public QObject
{
    Q_OBJECT
public:
    struct Punto {
        QRectF schermo;
        QPointF dove;
        QColor colore;
    };
    QList<Punto> punti;
    static Luce &una()
    {
        static Luce *l = new Luce; // mai distrutta: KWin può chiudere le finestre dopo le variabili statiche
        return *l;
    }
    const Punto *per(const QPointF &p) const
    {
        for (const Punto &x : punti) {
            if (x.schermo.contains(p)) {
                return &x;
            }
        }
        return nullptr;
    }
Q_SIGNALS:
    void cambiata();

private:
    Luce()
        : m_cartella(QStandardPaths::writableLocation(QStandardPaths::GenericStateLocation) + QStringLiteral("/mochaglass-luce"))
    {
        leggi();
        m_guardia.addPath(m_cartella);
        connect(&m_guardia, &QFileSystemWatcher::directoryChanged, this, [this] {
            leggi();
            Q_EMIT cambiata();
        });
    }
    void leggi()
    {
        punti.clear();
        QFile f(m_cartella + QStringLiteral("/luce.json"));
        if (!f.open(QIODevice::ReadOnly) || f.size() > 65536) {
            return;
        }
        const auto lista = QJsonDocument::fromJson(f.readAll()).object().value(QLatin1String("schermi")).toArray();
        for (const auto &v : lista) {
            const auto o = v.toObject();
            const auto s = o.value(QLatin1String("schermo")).toArray(), d = o.value(QLatin1String("luce")).toArray();
            const QColor c(o.value(QLatin1String("colore")).toString());
            if (s.size() == 4 && d.size() == 2 && c.isValid()) {
                punti << Punto{QRectF(s[0].toDouble(), s[1].toDouble(), s[2].toDouble(), s[3].toDouble()), QPointF(d[0].toDouble(), d[1].toDouble()), c};
            }
        }
    }
    QString m_cartella;
    QFileSystemWatcher m_guardia;
};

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
    // KDecoration3 non dice dove sta la finestra; la finestra di KWin è il genitore della decorazione e lo sa
    if (auto f = parent()) {
        const auto mia = metaObject()->method(metaObject()->indexOfMethod("spostata()"));
        for (int i = 0; i < f->metaObject()->methodCount(); ++i) {
            const auto m = f->metaObject()->method(i);
            if (m.methodType() == QMetaMethod::Signal && m.name() == "frameGeometryChanged") {
                connect(f, m, this, mia);
                break;
            }
        }
    }
    connect(&Luce::una(), &Luce::cambiata, this, &Testata::spostata);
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

void Testata::spostata()
{
    if (!m_ombra.isEmpty()) { // vuota: la finestra è a tutto schermo e non ha ombra
        ombra();
    }
}

void Testata::ombra()
{
    if (pieno()) {
        m_ombra.clear();
        setShadow(nullptr);
        return;
    }
    constexpr int Giro = 72, Giu = 10, Meta = int(Angolo) + 40, Lato = 2 * Meta + 1, Tot = Lato + 2 * Giro;
    const BorderRadius a = angoli();
    const bool att = window()->isActive();
    const int forma = (a.topLeft() > 0) | (a.topRight() > 0) << 1 | (a.bottomRight() > 0) << 2 | (a.bottomLeft() > 0) << 3;

    // Da che parte va l'ombra: dalla parte opposta alla luce, più lunga se è lontana. Passi interi, così si rifà di rado.
    QPoint via(0, Giu);
    int lume = 0; // quanto è acceso il filo di luce, 0-4
    QColor colore;
    const QVariant x = parent() ? parent()->property("x") : QVariant(), y = parent() ? parent()->property("y") : QVariant();
    if (x.isValid() && y.isValid()) {
        const QPointF mezzo = QPointF(x.toReal(), y.toReal()) + QPointF(size().width(), size().height()) / 2;
        if (auto l = Luce::una().per(mezzo)) {
            const QPointF v = mezzo - l->dove;
            const qreal d = std::hypot(v.x(), v.y()), lungo = std::min(32.0, d / 20);
            via = d < 1 ? QPoint() : QPoint(qRound(v.x() / d * lungo), qRound(v.y() / d * lungo));
            lume = std::clamp(qRound(4.6 - d / 700), 2, 4);
            colore = l->colore;
        }
    }
    const QString chiave = QStringLiteral("%1 %2 %3 %4 %5 %6").arg(forma).arg(att).arg(via.x()).arg(via.y()).arg(lume).arg(lume ? colore.rgb() : 0);
    if (chiave == m_ombra) {
        return;
    }
    m_ombra = chiave;
    // condivise fra le finestre; oltre a quelle in uso si tengono solo le ultime
    static std::map<QString, std::weak_ptr<DecorationShadow>> pronte;
    static std::deque<std::shared_ptr<DecorationShadow>> ultime;
    auto s = pronte[chiave].lock();
    if (!s) {
        const QRectF box(Giro, Giro, Lato, Lato);
        const QPainterPath contorno = sagoma(box, a, true);
        static std::map<int, std::vector<float>> sfocate; // la parte lenta si fa una volta per forma, poi si sposta soltanto
        auto &v = sfocate[forma];
        if (v.empty()) {
            QImage nero(Tot, Tot, QImage::Format_ARGB32_Premultiplied);
            nero.fill(Qt::transparent);
            QPainter p(&nero);
            p.setRenderHint(QPainter::Antialiasing);
            p.fillPath(contorno, Qt::black);
            p.end();
            v.resize(Tot * Tot);
            for (int j = 0; j < Tot; ++j) {
                for (int i = 0; i < Tot; ++i) {
                    v[j * Tot + i] = qAlpha(reinterpret_cast<const QRgb *>(nero.constScanLine(j))[i]) / 255.0f;
                }
            }
            sfoca(v, Tot, Tot, 11);
        }
        QImage img(Tot, Tot, QImage::Format_ARGB32_Premultiplied);
        const float forza = (att ? 0.55f : 0.36f) + (lume ? 0.07f : 0.0f);
        for (int j = 0; j < Tot; ++j) {
            auto riga = reinterpret_cast<QRgb *>(img.scanLine(j));
            const int sj = j - via.y();
            for (int i = 0; i < Tot; ++i) {
                const int si = i - via.x();
                riga[i] = si < 0 || sj < 0 || si >= Tot || sj >= Tot ? 0 : qRgba(0, 0, 0, qRound(v[sj * Tot + si] * forza * 255));
            }
        }
        const qreal lungo = std::hypot(via.x(), via.y()), verso = std::min(1.0, lungo / 8), k = lume / 4.0 * (att ? 1 : 0.6);
        const QPointF n = lungo > 0 ? QPointF(via) / lungo : QPointF();
        if (lume) { // un alone tenue dal lato della luce: sugli sfondi scuri l'ombra non si vede, questo sì
            const QPoint su(qRound(-n.x() * 7), qRound(-n.y() * 7));
            const float cr = colore.redF(), cg = colore.greenF(), cb = colore.blueF(), quanto = float(k * 0.26);
            const float nx = float(n.x() * verso / (Meta + 1)), ny = float(n.y() * verso / (Meta + 1)), base = 0.35f * float(1 - verso);
            for (int j = std::max(0, su.y()); j < std::min(Tot, Tot + su.y()); ++j) {
                auto riga = reinterpret_cast<QRgb *>(img.scanLine(j));
                const int da = (j - su.y()) * Tot - su.x(); // da solo può essere negativo: si legge solo sommato a i
                const float inizio = base - (j - Tot / 2) * ny + (Tot / 2) * nx;
                for (int i = std::max(0, su.x()); i < std::min(Tot, Tot + su.x()); ++i) {
                    // da che parte sta questo punto: 1 verso la luce, 0 di lato e dietro
                    const float peso = std::min(1.0f, inizio - i * nx), a = v[da + i] * quanto * peso;
                    if (a < 0.002f) {
                        continue;
                    }
                    const float resta = 1 - a;
                    riga[i] = qRgba(int(a * cr * 255 + qRed(riga[i]) * resta + 0.5f), int(a * cg * 255 + qGreen(riga[i]) * resta + 0.5f),
                                    int(a * cb * 255 + qBlue(riga[i]) * resta + 0.5f), int(a * 255 + qAlpha(riga[i]) * resta + 0.5f));
                }
            }
        }
        QPainter q(&img);
        q.setRenderHint(QPainter::Antialiasing);
        if (lume) { // il filo di luce, sul lato che la guarda: sta appena fuori dal bordo, quindi non costa niente alla finestra
            const QPointF c = box.center();
            QColor si = colore, no = colore;
            si.setAlphaF(k * (0.50 + 0.42 * verso));
            no.setAlphaF(k * 0.45 * (1 - verso));
            QLinearGradient g(c - n * Meta * 1.1, c + n * Meta * 0.35);
            g.setColorAt(0, si);
            g.setColorAt(1, no);
            q.setPen(QPen(lungo > 0 ? QBrush(g) : QBrush(si), 4)); // metà della penna finisce sotto la finestra e si toglie qui sotto
            q.setBrush(Qt::NoBrush);
            q.drawPath(contorno);
            q.setPen(Qt::NoPen);
        }
        q.setCompositionMode(QPainter::CompositionMode_DestinationOut); // sotto la finestra niente ombra: il vetro è trasparente
        q.fillPath(contorno, Qt::black);
        q.end();
        s = std::make_shared<DecorationShadow>();
        s->setPadding(QMarginsF(Giro, Giro, Giro, Giro));
        s->setInnerShadowRect(QRectF(Giro + Meta, Giro + Meta, 1, 1));
        s->setShadow(img);
        std::erase_if(pronte, [](const auto &e) { return e.second.expired(); });
        pronte[chiave] = s;
        ultime.push_back(s);
        if (ultime.size() > 12) {
            ultime.pop_front();
        }
    }
    setShadow(s);
}
} // namespace Mocha

#include "testata.moc"
