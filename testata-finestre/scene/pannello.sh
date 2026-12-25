# pannello rapido dentro plasmawindowed. SOLO Tab: Invio e clic sui riquadri agirebbero su rete e volume veri
M(){ python3 "$Q/mouse.py" "$@"; }
for c in plasmarc plasmashellrc; do cp ~/.config/$c "$T/cfg/" 2>/dev/null; done
plasmawindowed org.cristiano.quicktoggles & P=$!; sleep 5; foto pan0
js 'for(const w of W) print(w.resourceClass, JSON.stringify(w.frameGeometry));'
[ -n "$CLIC" ] && M clic:$CLIC aspetta:1.5; foto pan1
[ -n "$CLIC" ] && { M tasto:15 aspetta:0.4; foto pan2; M tasto:15 tasto:15 tasto:15 tasto:15 tasto:15 aspetta:0.4; foto pan3; M tasto:15 tasto:15 tasto:15 tasto:15 tasto:15 aspetta:0.4; foto pan4; }
kill $P
