"""Sessione live di Mocha OS: provare o installare. La apre mocha-live.sh, solo dalla ISO.

  mt.py live [primo]
"""
import subprocess

from PySide6.QtCore import QObject, Slot

import core

INSTALLA = "/usr/libexec/mocha-installa"


class Api(QObject):
    @Slot()
    def installa(self):
        subprocess.Popen(["setsid", "-f", INSTALLA], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main(cmd, args):
    if args and args[0] == "primo":        # all'accesso: prima la scrivania, poi la scelta
        core.aspetta_desktop()
    return core.run("Live", Api())
