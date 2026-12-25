kitty_ prova & python3 "$Q/cattura.py" $B/foto/apre.png 40 34; js 'workspace.activeWindow=di(/kitty/)[0];' .3
(python3 "$Q/cattura.py" $B/foto/chiude.png 26 34 &); sleep .5; js 'di(/kitty/)[0].closeWindow();' 1.2
