mkdir -p $T/casa/.local/share; D=$HOME/.local/share/color-schemes; dolphin_; sleep 1.6
js 'for(const w of di(/dolphin/)) w.frameGeometry={x:300,y:150,width:900,height:600}; workspace.activeWindow=di(/dolphin/)[0];'; foto tema-prima
sed 's/144,223,174/242,180,140/g' $T/cfg/kdeglobals >$T/k && cat $T/k >$T/cfg/kdeglobals
dbus-send --session --type=signal /KGlobalSettings org.kde.KGlobalSettings.notifyChange int32:0 int32:0
busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure; sleep .8; foto tema-dopo
