#!/usr/bin/env python3
"""Mocha OS: sceglie i pacchetti della ISO con lo stesso codice di Anaconda, senza installare nulla.
   risolvi.py [CARTELLA_CON_IL_PACCHETTO_DI_MOCHA_OS]    esce con 1 se Anaconda si fermerebbe."""
import logging, os, sys, tempfile
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != QUI]      # calamares/ e simili non sono moduli
logging.disable(logging.CRITICAL)
from pykickstart.parser import KickstartParser
from pykickstart.version import makeVersion
from pyanaconda.core.constants import URL_TYPE_BASEURL, URL_TYPE_METALINK, URL_TYPE_MIRRORLIST
from pyanaconda.modules.common.structures.payload import RepoConfigurationData
from pyanaconda.modules.payloads.payload.dnf import dnf_manager as D


def main():
    tmp = Path(tempfile.mkdtemp(prefix="mocha-risolvi-", dir="/var/tmp"))
    D.DNF_CACHE_DIR, D.DNF_PLUGINCONF_DIR = str(tmp / "cache"), str(tmp / "plug")
    registro = D.libdnf5.logger.create_file_logger
    def nel_tmp(base, nome):        # quello vero sta in /tmp e può essere di root
        base.get_config().logdir = str(tmp)
        return registro(base, nome)
    D.libdnf5.logger.create_file_logger = nel_tmp
    h = makeVersion("F45")
    KickstartParser(h).readKickstart(str(QUI / "mocha-os.ks"))
    m = D.DNFManager()
    c = m._base.get_config()
    c.installroot, c.logdir = str(tmp / "radice"), str(tmp)
    m.configure_substitution("1")
    m.setup_base()
    m.read_system_repositories()

    def fonte(nome, r):
        d = RepoConfigurationData()
        d.name = nome
        d.type, d.url = next((t, u) for t, u in ((URL_TYPE_METALINK, r.metalink), (URL_TYPE_MIRRORLIST, r.mirrorlist),
                                                 (URL_TYPE_BASEURL, getattr(r, "baseurl", "") or getattr(r, "url", ""))) if u)
        if d.url.startswith("file:") and len(sys.argv) > 1:
            d.url = "file://" + os.path.abspath(sys.argv[1])
        if getattr(r, "cost", None):
            d.cost = r.cost
        m.add_repository(d)
        return nome

    nomi = [fonte("anaconda", h.url)] + [fonte(r.name, r) for r in h.repo.repoList]
    spente = sorted(set(nomi) - set(m.enabled_repositories))
    m.load_repositories()
    p = h.packages
    dentro = ["@core"] + (["@" + p.environment] if p.environment else []) + ["@" + g.name for g in p.groupList] + p.packageList
    m.apply_specs(dentro + ["kernel"], p.excludedList + ["@" + g.name for g in p.excludedGroupList])
    r = m.resolve_selection()
    guai = ["fonte spenta: " + s for s in spente] + list(r.error_messages) + list(r.warning_messages)
    for g in guai:
        print(g)
    if not guai:
        t = m._transaction.get_transaction_packages()
        print("%d pacchetti, %s da scaricare, %s installati" % (len(t), m.get_download_size(), m.get_installation_size()))
        if "--elenco" in sys.argv:
            print("\n".join(sorted(x.get_package().get_nevra() for x in t)))
    m.reset_base()
    __import__("shutil").rmtree(tmp, ignore_errors=True)
    return 1 if guai else 0


if __name__ == "__main__":
    sys.exit(main())
