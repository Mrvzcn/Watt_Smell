// TEMİZ 5: Adı benzeyen ama Android konum API'si olmayan bir metot (argümansız). Uyarı verilmemeli.
class KonumViewModel {
    fun requestLocationUpdates() { /* arayüze "konum yenileniyor" yazar */ }
}

class TL5_BaskaRequest(private val vm: KonumViewModel) {
    fun yenile() {
        vm.requestLocationUpdates()
    }
}
