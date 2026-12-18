# İlk elle ölçüm: sensör uygulaması (Görev 13)

Sorumlu: Merve (K3). **Bu belge ölçüm yapılınca doldurulacak; aşağıdaki boşlar telefondan gelen veriyle yazılır.**

## Neden ilk deneme yeniden yapıldı
- Ölçülen uygulama WakeLock'tu; görev sensör uygulamasını ölçmekti.
- Her sürüm yalnızca 1 kez ölçülmüştü, karşılaştırma ve gözlem yoktu.
- CSV başlığı satırlarla uyuşmuyordu; betik WakeLock'a ve Doze'u kapatmaya bağlıydı.
- Eski senaryo (servisi çalışır bırak) iki sürümde de aynı davranır: `unregisterListener()` yalnızca `onDestroy()` içinde olduğundan, servis hiç durdurulmazsa sızıntı oluşmaz.

## Düzeltilen senaryo
Aç → "Sensoru baslat" → "Servisi durdur" → ana ekran → ekran kapat → 300 sn bekle.
Kokulu sürümde dinleyici bırakılmaz; temiz sürümde bırakılır. Kontrol grubunda servis açık kalır (iki sürüm aynı çıkmalı).

## Ortam
Telefon modeli: ___ · Android: ___ · Tarih: ___ · Parlaklık/ağ sabit: ___

## Sonuç (medyan, tahmini mAh)
| Sürüm | Tekrar | Tahmini mAh | Sensör mAh | Sensör sn | Ekran kapalıyken sensör açık? |
|---|---|---|---|---|---|
| smelly (durdur) | | | | | |
| clean (durdur) | | | | | |
| smelly (açık, kontrol) | | | | | |
| clean (açık, kontrol) | | | | | |

## Gözlemler
- Fark görünüyor mu? ___
- Görünmüyorsa: Android 9+ arka plandaki uygulamaya sensör olayı göndermez; servis durunca süreç arka plana düşer. Bu durumda sorunlu sürümde ön plan servisi sürmeli (ör. `stopForeground` yerine servis çalışırken dinleyici sızdırılmalı) ve senaryo buna göre değiştirilmeli. Karar: ___
