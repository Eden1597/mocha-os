# schermata di blocco vera (greet in prova: non blocca niente), solo da guardare. Mai premere Invio: conterebbe come password sbagliata vera
for c in kscreenlockerrc plasmarc plasmashellrc ksplashrc; do cp ~/.config/$c "$T/cfg/" 2>/dev/null; done
M(){ python3 "$Q/mouse.py" "$@"; }
XDG_DATA_HOME=${CASABLOCCO:-$HOME/.local/share} /usr/libexec/kscreenlocker_greet --testing & G=$!; sleep 3.5
M sposta:800,500 aspetta:0.2 sposta:820,520 aspetta:1.2; foto blocco-2
M tasto:58 aspetta:1; foto blocco-3; M tasto:58 aspetta:0.2
kill $G
