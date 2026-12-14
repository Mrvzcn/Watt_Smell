# Literatür Notları: Enerji Kokuları

Sorumlu: Meral (K1) · Görev 5

Bu dosya rapordaki "Literatür ve tespit yöntemi" bölümünün (Görev 28) temelidir.

## Genel çerçeve

Android'de varsayılan durum uykudur. Bir uygulama işlemciyi, konum servisini ya da bir sensörü açık tutmak istiyorsa bunu açıkça ister. İşi bitince de aynı açıklıkla kapatması gerekir. Açılıp kapatılmayan kaynak, uygulama kullanılmasa bile pili tüketmeye devam eder. Literatürde bu hatalar "energy bug", "no-sleep bug" ya da "resource leak" (kaynak sızıntısı) olarak geçer. Bizim projede ele aldığımız üç koku da bu "aç ama kapatma" kalıbının örnekleridir.

## Koku 1: Bırakılmayan WakeLock (no-sleep)

**Tanım:** `PowerManager.WakeLock.acquire()` çağrılır ama bazı yollarda `release()` çağrılmaz. Telefon uykuya geçemez, işlemci açık kalır.

**Kaynaklar:**
- Pathak, Jindal, Hu, Midkiff. *What is keeping my phone awake? Characterizing and detecting no-sleep energy bugs in smartphone apps.* MobiSys 2012.
  - No-sleep hatalarını sistematik olarak inceleyen ilk çalışmadır. WakeLock API'si kullanan 187 Android uygulamasını incelemişlerdir.
  - Tespit için "reaching definitions" veri akışı analizi kullanmışlardır. Bu, bizim tree-sitter yaklaşımımızdan daha derin bir analizdir.
  - Araçları bilinen hataların hepsini bulmuş, ayrıca yeni hatalar da bulmuştur.
- Liu, Xu, Cheung, Lu. *GreenDroid: Automated Diagnosis of Energy Inefficiency for Smartphone Applications.* IEEE TSE, 40(9), 2014.
  - 173 açık kaynak ve 229 ticari uygulamayı incelemişlerdir. En yaygın iki nedenden biri sensörlerin veya WakeLock'ların kapatılmamasıdır.

**Not:** Android Lint'in kendi WakeLock kontrolü zaten var. Bizim kuralımız onun kaçırdığı durumlara odaklanmalı (örneğin `release()` yalnızca bazı dallarda çağrılıyorsa ya da `try/finally` kullanılmamışsa).

## Koku 2: Kapatılmayan konum takibi

**Tanım:** `requestLocationUpdates(...)` ile konum güncellemeleri başlatılır ama `removeUpdates(...)` (LocationManager) veya `removeLocationUpdates(...)` (FusedLocationProviderClient) çağrılmaz. GPS ve ağ konumu sürekli çalışır.

**Kaynaklar:**
- Liu ve ark. *GreenDroid* (TSE 2014). Kapatılmayan sensörler sınıfında konum dinleyicisini de inceler. Ayrıca konum verisinin alınıp kullanılmamasını ("sensory data underutilization") ikinci bir enerji sorunu olarak tanımlar.
- Liu, Xu, Cheung. *Where Has My Battery Gone? Finding Sensor Related Energy Black Holes in Smartphone Applications.* PerCom 2013. GreenDroid'in ilk sürümüdür. Sensör dinleyicisinin yanlış kullanımını ("sensor listener misusage") tanımlar.
- Cruz, Abreu. *Catalog of Energy Patterns for Mobile Applications.* Empirical Software Engineering, 24(4), 2019, s. 2209–2235.
  - 1027 Android ve 756 iOS uygulamasındaki enerji odaklı değişikliklerden 22 enerji kalıbı çıkarmışlardır. Kullanılmayan kaynakları kapatma ve konum doğruluğunu düşürme gibi kalıplar, bizim düzeltme önerilerimiz için dayanak olur.

## Koku 3: Kayıttan çıkarılmayan sensör dinleyicisi

**Tanım:** `SensorManager.registerListener(...)` ile ivmeölçer, jiroskop gibi bir sensör dinlenir ama `unregisterListener(...)` çağrılmaz. Sensör ve onu işleyen kod sürekli çalışır.

**Kaynaklar:**
- Liu ve ark. *GreenDroid* (TSE 2014) ve *PerCom 2013*. Sensör dinleyicisini kayıttan çıkarmamak, inceledikleri en yaygın enerji hatalarından biridir.
- Guo, Zhang, Yan, Zhang, Zhang. *Characterizing and Detecting Resource Leaks in Android Applications.* ASE 2013, s. 389–398. DOI: 10.1109/ASE.2013.6693097.
  - Kamera, medya oynatıcı ve sensör gibi açıkça bırakılması gereken kaynakları inceler. Bu kaynakların bırakılmamasına "resource leak" der.
  - **Relda** adlı hafif bir statik analiz aracı önerir. Bizim yaklaşımımıza en yakın çalışmadır.

## Kaynak sızıntısı üzerine genel çalışmalar

- Liu, Wei, Xu, Cheung. *DroidLeaks: Benchmarking Resource Leak Bugs for Android Applications.* arXiv:1611.08079, 2016.
  - 34 açık kaynak uygulamanın kod geçmişinden düzeltilmiş 298 kaynak sızıntısı toplamışlardır. Görev 24'te (açık kaynak tarama) uygulama seçerken ve sonuçlarımızı karşılaştırırken kullanılabilir.
- Bhatt, Furia. *Automated Repair of Resource Leaks in Android Applications* (PlumbDroid). arXiv:2003.03201.
  - Sızıntıları hem bulur hem otomatik düzeltir. Bizim düzeltme ve geri alma özelliğimizle (Görev 20) karşılaştırılabilir.

## Bizim yaklaşımımızın yeri ve sınırlılığı

| Çalışma | Yöntem | Bizimle farkı |
|---|---|---|
| Pathak 2012 | Veri akışı analizi (statik) | Daha derin. Biz yalnızca söz dizimine bakıyoruz |
| GreenDroid 2014 | Uygulamayı çalıştırarak (dinamik) | Biz kodu çalıştırmıyoruz |
| Relda 2013 | Hafif statik analiz | En yakın çalışma |
| PlumbDroid | Statik tespit ve otomatik düzeltme | Biz de düzeltme öneriyoruz, ayrıca pil tüketimini telefonda ölçüyoruz |

**Sınırlılık (raporda yazılacak):** tree-sitter kodun söz dizimini okur ama türleri çözmez. Kaynak başka bir dosyada ya da başka bir sınıfta kapatılıyorsa yanlış uyarı verebiliriz. Aynı şekilde, kaynak yalnızca bazı yollarda kapatılıyorsa bu durumu kaçırabiliriz.

## Kaynakça

1. A. Pathak, A. Jindal, Y. C. Hu, S. P. Midkiff. What is keeping my phone awake? Characterizing and detecting no-sleep energy bugs in smartphone apps. MobiSys 2012.
2. Y. Liu, C. Xu, S. C. Cheung, J. Lu. GreenDroid: Automated Diagnosis of Energy Inefficiency for Smartphone Applications. IEEE Transactions on Software Engineering, 40(9):911–940, 2014.
3. Y. Liu, C. Xu, S. C. Cheung. Where Has My Battery Gone? Finding Sensor Related Energy Black Holes in Smartphone Applications. IEEE PerCom 2013.
4. L. Cruz, R. Abreu. Catalog of Energy Patterns for Mobile Applications. Empirical Software Engineering, 24(4):2209–2235, 2019.
5. C. Guo, J. Zhang, J. Yan, Z. Zhang, Y. Zhang. Characterizing and Detecting Resource Leaks in Android Applications. ASE 2013, pp. 389–398.
6. Y. Liu, L. Wei, C. Xu, S. C. Cheung. DroidLeaks: Benchmarking Resource Leak Bugs for Android Applications. arXiv:1611.08079, 2016.
7. B. N. Bhatt, C. A. Furia. Automated Repair of Resource Leaks in Android Applications. arXiv:2003.03201.
