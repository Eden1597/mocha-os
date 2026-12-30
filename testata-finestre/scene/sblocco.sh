for c in kscreenlockerrc plasmarc plasmashellrc; do cp ~/.config/$c "$T/cfg/" 2>/dev/null; done
kwriteconfig6 --file $T/cfg/kdeglobals --group KDE --key AnimationDurationFactor 12
XDG_DATA_HOME=$CASABLOCCO:/usr/share XDG_DATA_DIRS=$CASABLOCCO:$HOME/.local/share:/usr/local/share:/usr/share
export XDG_DATA_DIRS; XDG_DATA_HOME=$CASABLOCCO /usr/libexec/kscreenlocker_greet --testing & G=$!
t0=$(date +%s%N); a(){ while [ $(( ($(date +%s%N)-t0)/1000000 )) -lt $1 ]; do sleep .05; done; }
for m in 1500 2500 4000 6200 12500 14800 15800 16700 17600 18500; do a $m; foto sb-$m; done; kill $G
