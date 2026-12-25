# menu Mocha dentro plasmawindowed: solo frecce e Tab, mai Invio (aprirebbe app vere)
M(){ python3 "$Q/mouse.py" "$@"; }
for c in plasmarc plasmashellrc; do cp ~/.config/$c "$T/cfg/" 2>/dev/null; done
plasmawindowed org.cristiano.mochamenu & P=$!; sleep 5
M clic:800,527 aspetta:2; foto men1
M tasto:108 aspetta:0.3 tasto:106 tasto:106 aspetta:0.4; foto men2
M tasto:15 aspetta:0.6 tasto:108 tasto:108 tasto:108 tasto:108 tasto:108 aspetta:0.6; foto men3
M tasto:42+15 aspetta:0.5; foto men4
M tasto:1 aspetta:0.6; foto men5
M tasto:15 aspetta:0.5 tasto:42+15 tasto:28 aspetta:0.6 tasto:108 aspetta:0.4; foto men6
M tasto:42+15 tasto:42+15 tasto:42+15 aspetta:0.4; foto men7
kill $P
