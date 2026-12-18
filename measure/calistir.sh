#!/usr/bin/env bash
# WattSmell ölçüm yardımcısı: telefonu kendi bulur, sırayla ölçer.
# Kullanım (depo kökünden):
#   bash measure/calistir.sh deneme    # 2 x 60 sn, kısa sınama
#   bash measure/calistir.sh tam       # 6 x 300 sn, karışık sıra (~40 dk)
#   bash measure/calistir.sh kontrol-kisa  # servis açık bırakılır, 2 x 60 sn
#   bash measure/calistir.sh kontrol   # servis açık bırakılır, 2 x 300 sn
set -u
MOD="${1:-deneme}"
ADB="${ADB:-$HOME/Library/Android/sdk/platform-tools/adb}"
[ -x "$ADB" ] || ADB="$(command -v adb || true)"
[ -n "$ADB" ] || { echo "adb bulunamadı."; exit 1; }
export ADB
cd "$(dirname "$0")/.." || exit 1

CIHAZ="$("$ADB" devices | awk 'NR>1 && $2=="device"{print $1; exit}')"
[ -n "$CIHAZ" ] || { echo "Bağlı telefon yok. Kablosuz hata ayıklamayı kontrol et."; "$ADB" devices; exit 1; }
echo "Telefon: $CIHAZ"

case "$MOD" in
  deneme)  SURE=60;  BEKLE=20;  SENARYO=durdur; SIRA="smelly clean" ;;
  tam)     SURE=300; BEKLE=120; SENARYO=durdur; SIRA="smelly clean clean smelly smelly clean" ;;
  kontrol-kisa) SURE=60; BEKLE=20; SENARYO=acik; SIRA="smelly clean" ;;
  kontrol) SURE=300; BEKLE=120; SENARYO=acik;   SIRA="smelly clean" ;;
  *) echo "Mod: deneme | tam | kontrol | kontrol-kisa"; exit 1 ;;
esac

CSV="measure/sensor_ilk_olcum.csv"
sayac() { ek="${CSV%.csv}.ek.csv"; if [ -f "$ek" ]; then n=$(grep -c ",$1,[0-9]*,$SENARYO," "$ek" || true); echo "${n:-0}"; else echo 0; fi; }

SAR=""; command -v caffeinate >/dev/null && SAR="caffeinate -i"
ilk=1
for S in $SIRA; do
  [ $ilk -eq 0 ] && { echo "--- $BEKLE sn dinlenme ---"; sleep "$BEKLE"; }
  ilk=0
  N=$(( $(sayac "$S") + 1 ))
  echo "=== $S, senaryo=$SENARYO, tekrar=$N ==="
  $SAR python3 measure/olcum.py --cihaz "$CIHAZ" --surum "$S" --senaryo "$SENARYO" \
      --sure "$SURE" --tekrar "$N" || { echo "Ölçüm hata verdi, duruyorum."; exit 1; }
done
echo "Bitti. Sonuçlar: $CSV ve ${CSV%.csv}.ek.csv"
