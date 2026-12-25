#!/bin/bash
# Mocha OS — azioni del menu di Dolphin (tasto destro > Mocha OS).
#   mgfile.sh sfondo  FILE          imposta come sfondo (l'accento si ricalcola da solo)
#   mgfile.sh converti FILE...      converte immagini in PNG/JPG/WebP/AVIF
#   mgfile.sh riduci  FILE...       copia leggera: lato lungo max 1920 px, qualita' 82
#   mgfile.sh testo   FILE          legge il testo nell'immagine e lo copia negli appunti
#   mgfile.sh condividi FILE...     invia al telefono (KDE Connect) o a un PC vicino (LocalSend)
set -u
act="$1"; shift
say() { notify-send -a "Mocha OS" -i "$1" "$2" "$3"; }
chiedi() {       # 1 = annullato; oltre = la scheda non si è aperta, e lo dico
    python3 "$HOME/.local/share/mochaglass-tools/mt.py" domanda "$@" 2>/dev/null; local r=$?
    [ $r -gt 1 ] && say dialog-warning "Non riesco ad aprire la domanda" "Prova «Ripristina Mocha OS» dal menu delle app." >/dev/null
    return $r
}

# scrivi FILE USCITA OPZIONI…: passa da un file provvisorio, perché nel nome di uscita magick legge %d come un numero.
# JPG non ha la trasparenza: senza fondo bianco diventerebbe nera. Di una GIF animata, dove non si muove, resta il primo fotogramma.
scrivi() {
    local f="$1" src="$1" out="$2" ext="${2##*.}" tmp fondo=(); shift 2
    tmp=$(mktemp -p "$(dirname -- "$out")" ".mocha-XXXXXX.$ext" 2>/dev/null) || return 1
    [ "$ext" = jpg ] && fondo=(-background white -alpha remove)
    case "$ext" in webp|gif) ;; *) f="$f[0]" ;; esac
    if magick "$f" "${fondo[@]}" "$@" "$tmp" 2>/dev/null; then chmod --reference="$src" "$tmp"; chmod u+w "$tmp"; mv -- "$tmp" "$out"; else rm -f -- "$tmp"; return 1; fi
}

case "$act" in
sfondo)
    python3 "$HOME/.local/share/mochaglass-studio/walls.py" metti "$1" >/dev/null 2>&1 \
        && say preferences-desktop-wallpaper "Nuovo sfondo" "L'accento si adatta tra un istante." \
        || say dialog-error "Sfondo non impostato" "$(basename -- "$1") non è un'immagine valida."
    ;;
converti)
    fmt=$(chiedi --titolo "Converti immagini" --testo "In quale formato? Gli originali restano." --icona image-x-generic --adesso webp webp=WebP jpg=JPG png=PNG avif=AVIF) || exit 0
    n=0; ko=0
    for f in "$@"; do
        out="${f%.*}.$fmt"; [ "$out" = "$f" ] && continue
        i=1; while [ -e "$out" ]; do out="${f%.*}-convertita$([ $i -gt 1 ] && echo "-$i").$fmt"; i=$((i + 1)); done
        scrivi "$f" "$out" -quality 90 && n=$((n + 1)) || ko=$((ko + 1))
    done
    [ "$n" = 0 ] && [ "$ko" -gt 0 ] && say dialog-warning "$([ "$ko" = 1 ] && echo "1 file non convertito" || echo "$ko file non convertiti")" "Non sono immagini, oppure nella cartella non si può scrivere."
    [ "$n" = 0 ] && { [ "$ko" = 0 ] && say dialog-information "Niente da convertire" "I file scelti sono già in ${fmt^^}."; exit 0; }
    say image-x-generic "Conversione finita" "$([ "$n" = 1 ] && echo "1 immagine" || echo "$n immagini") in ${fmt^^}$([ "$ko" -gt 0 ] && echo ". $([ "$ko" = 1 ] && echo "1 file saltato" || echo "$ko file saltati")")"
    ;;
riduci)
    n=0; ko=0; before=0; after=0
    for f in "$@"; do
        ext="${f##*.}"; case "${ext,,}" in png|webp|avif) ;; *) ext=jpg ;; esac
        out="${f%.*}-ridotta.$ext"
        i=2; while [ -e "$out" ]; do out="${f%.*}-ridotta-$i.$ext"; i=$((i + 1)); done
        scrivi "$f" "$out" -auto-orient -resize '1920x1920>' -strip -quality 82 || { ko=$((ko + 1)); continue; }
        before=$((before + $(stat -c %s "$f"))); after=$((after + $(stat -c %s "$out"))); n=$((n + 1))
    done
    [ "$n" = 0 ] && { say dialog-warning "Nessuna immagine ridotta" "I file scelti non sono immagini, oppure nella cartella non si può scrivere."; exit 1; }
    say image-x-generic "$([ "$n" = 1 ] && echo "Immagine ridotta" || echo "$n immagini ridotte")" "Da $((before / 1024)) KB a $((after / 1024)) KB$([ "$ko" -gt 0 ] && echo ". $([ "$ko" = 1 ] && echo "1 file saltato" || echo "$ko file saltati")")"
    ;;
testo)
    if ! command -v tesseract >/dev/null; then
        python3 "$HOME/.local/share/mochaglass-tools/mt.py" installa "Copiare il testo da un'immagine" tesseract tesseract-langpack-ita; exit 1
    fi
    txt=$(tesseract "$1" - -l ita+eng 2>/dev/null | sed -e :a -e '/^\n*$/{$d;N;ba' -e '}')
    if [ -n "$(echo "$txt" | tr -d '[:space:]')" ]; then
        printf '%s' "$txt" | wl-copy
        say edit-paste "Testo copiato" "${txt:0:140}$([ ${#txt} -gt 140 ] && echo …)"
    else
        say dialog-information "Nessun testo trovato" "$(basename -- "$1")"
    fi
    ;;
condividi)
    items=()
    while IFS= read -r line; do
        id="${line%% *}"; name="${line#* }"; [ -n "$id" ] && items+=("kc:$id=$name")
    done < <(kdeconnect-cli -a --id-name-only 2>/dev/null)
    flatpak info org.localsend.localsend_app >/dev/null 2>&1 && items+=("ls=PC o telefono vicino (LocalSend)")
    [ ${#items[@]} -eq 0 ] && { say dialog-warning "Nessun dispositivo" "Collega il telefono dall'app «Telefono», oppure installa LocalSend da Mocha Store."; exit 1; }
    pick=$(chiedi --titolo "Condividi" --testo "$([ $# = 1 ] && echo "A chi mando «$(basename -- "$1")»?" || echo "A chi mando $# file?")" --icona mochaglass-ponte "${items[@]}") || exit 0
    if [ "$pick" = ls ]; then
        flatpak run org.localsend.localsend_app "$@" >/dev/null 2>&1 &
    else
        n=0; for f in "$@"; do kdeconnect-cli -d "${pick#kc:}" --share "$f" >/dev/null 2>&1 && n=$((n + 1)); done
        [ "$n" = $# ] && say kdeconnect "Inviato" "$n file al telefono" || say dialog-warning "Non tutto è partito" "Inviati $n file su $#. Controlla che il telefono sia vicino e acceso."
    fi
    ;;
esac
