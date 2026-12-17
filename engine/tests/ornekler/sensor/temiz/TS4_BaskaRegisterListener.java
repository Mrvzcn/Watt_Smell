// TEMİZ 4: Sensörle ilgisi olmayan bir registerListener (olay yolu). Uyarı verilmemeli.
public class TS4_BaskaRegisterListener {
    interface Dinleyici { void olay(String s); }
    static class OlayYolu { void registerListener(Dinleyici d) { } }

    private final OlayYolu yol = new OlayYolu();

    void baslat() {
        yol.registerListener(s -> System.out.println(s));
    }
}
