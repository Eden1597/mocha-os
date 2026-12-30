// Mocha OS: la testata delle app normali, della stessa famiglia di Testata.qml (icona, nome, titolo, pulsanti tondi).
#pragma once
#include <KDecoration3/DecoratedWindow>
#include <KDecoration3/Decoration>
#include <KDecoration3/DecorationButton>
#include <KDecoration3/DecorationSettings>
#include <QColor>
#include <QVariantAnimation>

namespace Mocha
{
// Misure della guida di stile, in pixel logici
constexpr qreal Altezza = 54, Angolo = 24, Icona = 34, Margine = 14, Cerchio = 32, Passo = 40, MargineTesto = 12;

class Pulsante;
class Testata : public KDecoration3::Decoration
{
    Q_OBJECT
public:
    explicit Testata(QObject *parent = nullptr, const QVariantList &args = QVariantList());
    ~Testata() override;
    bool init() override;
    void paint(QPainter *painter, const QRectF &repaintArea) override;

    qreal attiva() const { return m_attiva; } // 0 in secondo piano, 1 attiva
    QColor testo(qreal opacita) const;
    static QColor accento();
    static int durata(int ms); // segue «Lentezza animazioni»

private:
    qreal alto() const;
    void misura(); // bordi, angoli, sfocatura, ombra
    void sfocatura();
    void ombra();
    Q_INVOKABLE void spostata(); // la finestra si è mossa: la luce arriva da un'altra parte
    void disponi(); // posto dei pulsanti
    void separaTitolo();
    bool pieno() const; // a tutto schermo: niente angoli
    KDecoration3::BorderRadius angoli() const;

    void creaPulsanti();
    QList<Pulsante *> m_sinistra, m_destra; // i gruppi di KDecoration allineano in alto: qui si centra
    QVariantAnimation m_anima;
    qreal m_attiva = 1;
    QString m_ombra; // quale ombra ha adesso
    QString m_nome, m_titolo;
};

class Pulsante : public KDecoration3::DecorationButton
{
    Q_OBJECT
public:
    Pulsante(KDecoration3::DecorationButtonType tipo, Testata *testata, QObject *parent);
    void paint(QPainter *painter, const QRectF &repaintArea) override;

private:
    void segno(QPainter *p, const QColor &c) const;
    Testata *m_testata;
    QVariantAnimation m_anima;
    qreal m_sopra = 0;
};
}
