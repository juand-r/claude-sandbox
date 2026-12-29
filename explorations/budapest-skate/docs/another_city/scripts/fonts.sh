# The typefaces of the game, all under the SIL Open Font License 1.1.   mkdir -p RAW/fonts; cd RAW/fonts; bash fonts.sh
G=https://raw.githubusercontent.com/google/fonts/main/ofl
get() { curl -g -f -sS -A budapest-game-data/1.0 -o "$2" "$G/$1" || echo "failed: $1"; sleep 0.3; }
mkdir -p names
for w in SemiBold Bold Medium; do get barlow/Barlow-$w.ttf Barlow-$w.ttf; done
for w in Bold SemiBold; do get barlowcondensed/BarlowCondensed-$w.ttf BarlowCondensed-$w.ttf; done
get abrilfatface/AbrilFatface-Regular.ttf AbrilFatface-Regular.ttf; get barlow/OFL.txt barlow_OFL.txt; get abrilfatface/OFL.txt abrilfatface_OFL.txt
while read -r folder file name; do get "$folder/$file" "names/$name.ttf"; get "$folder/OFL.txt" "names/${folder}_OFL.txt"; done <<'LIST'
archivo Archivo%5Bwdth,wght%5D.ttf Archivo
oswald Oswald%5Bwght%5D.ttf Oswald
playfairdisplay PlayfairDisplay%5Bwght%5D.ttf PlayfairDisplay
lobster Lobster-Regular.ttf Lobster
archivoblack ArchivoBlack-Regular.ttf ArchivoBlack
limelight Limelight-Regular.ttf Limelight
notoemoji NotoEmoji%5Bwght%5D.ttf NotoEmoji
besley Besley%5Bwght%5D.ttf Besley
LIST
