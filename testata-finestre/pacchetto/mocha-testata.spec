# Mocha OS: testata delle app (decorazione di KWin). Si costruisce con pacchetto/costruisci.sh, dentro il contenitore.
# La versione di libkdecorations NON è una dipendenza: se KDE la cambia, l'aggiornamento del sistema non si blocca,
# KWin salta la testata e «mocha-barra controlla» rimette la barra di prima finché il pacchetto non viene rifatto.
%global __requires_exclude ^libkdecorations.*$
%global debug_package %{nil}
Name:           mocha-testata
Version:        1.0
Release:        1%{?dist}
Summary:        Testata di Mocha OS per le finestre delle app
License:        GPL-3.0-or-later
Source0:        mocha-testata-%{version}.tar.gz
BuildRequires:  gcc-c++ cmake extra-cmake-modules qt6-qtbase-devel kdecoration-devel kf6-kcoreaddons-devel kf6-kconfig-devel kf6-kservice-devel
Requires:       kwin kf6-kconfig systemd libnotify

%description
La barra in alto delle app nello stile di Mocha OS: icona, nome, titolo e pulsanti tondi, su un vetro che continua nell'app.
«mocha-barra darkly» rimette la barra di prima, «mocha-barra mocha» la testata.

%prep
%autosetup

%build
%cmake -S src -DBUILD_TESTING=OFF -DCMAKE_MODULE_LINKER_FLAGS="%{build_ldflags} -Wl,-z,now"
%cmake_build

%install
%cmake_install
install -Dm755 pacchetto/mocha-barra %{buildroot}%{_bindir}/mocha-barra
install -Dm644 pacchetto/mocha-barra-controlla.desktop %{buildroot}%{_sysconfdir}/xdg/autostart/mocha-barra-controlla.desktop

%files
%{_bindir}/mocha-barra
%{_sysconfdir}/xdg/autostart/mocha-barra-controlla.desktop
%{_qt6_plugindir}/org.kde.kdecoration3/org.mochaos.testata.so
