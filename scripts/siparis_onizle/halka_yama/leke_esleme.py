# Leke kontrolu, doku eslemesi kolu (18 Ara 2026, Merkez karari L (b'); yalniz DOKU_ESLE=1, kapi_db_pw L kapisinin ikinci kolu).
# leke_kontrol.py (motor, 8 Eki) ile AYNI olcu ve esik: oge ici (alfa > 127, kenardan 3 px iceride) |r| > 6 bagli kume (8 komsuluk), en buyuk
# kume alani > 0.5 * kalinlik^2 ise FAIL. Tek fark: r = L*(sonra) - f(L*(once)). leke_kontrol'de f = ortanca kaydirma (sabit); burada f oge basina
# eslemenin TEK DUZE ton egrisi (ortanca kaydirmanin genellemesi): esleme oge L* dagilimini ana sembole cektigi icin (P10 / P90 4-15 L*)
# sabit kaydirma her eslemeli sayfada genis bolgeyi > 6 yapar; amaclanan ton degisimi cikar, YEREL leke kalir.
#   f: once L* esit sayili kutular (kutu basina en az KUTU_MIN piksel; az pikselli oge daha az kutu = komsu birlesir), kutu ortancasi -> sonra
#      ortancasi; tek duze (azalmaz) ve egim kutu arasi [0, EGIM_MAX] ile sinirli (birikimli kurulur, sonra ortanca r = 0 olacak sekilde
#      sabit); kutu merkezleri arasi dogrusal. Rapora: kutu sayisi, kutu basina piksel, f egimi en buyuk, f'in kimlikten en buyuk sapmasi.
#   Eslemesiz sayfada (sonra = once + sabit) f = kimlik + sabit: olcu leke_kontrol ile ayni (test_halka_yama birim testi).
# Kullanim: python leke_esleme.py ONCE_JPG SONRA_JPG ALFA_NPZ [--json CIKTI]   (once = ayni sayfanin esleme oncesi hali, renk_uyum girdisi)
import sys, json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
KUTU, KUTU_MIN, EGIM_MAX = 32, 400, 8.0


def ton_egrisi(Lo, Ls):
    """Lo, Ls: oge ici piksellerin once / sonra L*'si (1 boyut). Doner (x kutu merkezleri, y f degerleri, bilgi)."""
    n = len(Lo); k = int(max(2, min(KUTU, n // KUTU_MIN)))
    kenar = np.percentile(Lo, np.linspace(0, 100, k + 1)); ix = np.clip(np.searchsorted(kenar, Lo, side='right') - 1, 0, k - 1)
    x, y, say = [], [], []
    for b in range(k):
        s = ix == b
        if s.sum() == 0: continue
        if x and np.median(Lo[s]) <= x[-1] + 1e-6:              # ayni once degerine dusen kutu (duz bolge) komsuyla birlesir
            s = s | (ix == b - 1); x[-1] = float(np.median(Lo[s])); y[-1] = float(np.median(Ls[s])); say[-1] = int(s.sum()); continue
        x.append(float(np.median(Lo[s]))); y.append(float(np.median(Ls[s]))); say.append(int(s.sum()))
    x, y = np.array(x), np.array(y)
    if len(x) < 2:
        return x, y, dict(kutu=int(len(x)), kutu_px_min=int(min(say) if say else 0), egim_max=None, kimlik_sapma=None)
    dy = np.clip(np.diff(y), 0.0, EGIM_MAX * np.diff(x))       # tek duze + egim siniri (birikimli)
    f = np.concatenate([[0.0], np.cumsum(dy)])
    f += float(np.median(Ls - np.interp(Lo, x, f)))             # ortanca r = 0 (leke_kontrol'deki ortanca kaydirmanin karsiligi)
    eg = np.diff(f) / np.maximum(np.diff(x), 1e-6)
    return x, f, dict(kutu=int(len(x)), kutu_px_min=int(min(say)), egim_max=round(float(eg.max()), 3),
                      kimlik_sapma=round(float(np.abs(f - x - np.median(f - x)).max()), 2))


def olc(once_L, sonra_L, al):
    m = al > 127
    kal = float(np.median(cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)[m])) * 2
    ic = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) > 3
    if ic.sum() < 50: return dict(PASS=False, hata='oge ici < 50 piksel')
    x, f, bilgi = ton_egrisi(once_L[ic], sonra_L[ic])
    if len(x) < 2: return dict(PASS=False, hata='ton egrisi kurulamadi', **bilgi)
    r = sonra_L - np.interp(once_L, x, f)
    n, _, st, _ = cv2.connectedComponentsWithStats(((np.abs(r) > 6) & ic).astype(np.uint8), 8)
    kume = int(st[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0
    esik = int(0.5 * kal * kal)
    return dict(kalan_std=round(float(r[ic].std()), 2), kume_px=kume, esik_px=esik, kalinlik=round(kal, 1), **bilgi, PASS=bool(kume <= esik))


if __name__ == '__main__':
    ONCE, SONRA, ALFA = sys.argv[1:4]
    JS = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
    z = np.load(ALFA); A, B = Image.open(ONCE), Image.open(SONRA)
    def L_(im, kutu): return cv2.cvtColor(np.asarray(im.crop(kutu).convert('RGB')).astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[..., 0]
    sonuc = {}
    for (x, y), ad in zip(z['_konum'], z['_ad']):
        ad = str(ad); al = z[ad]; h, w = al.shape; x, y = int(x), int(y)
        sonuc[ad] = olc(L_(A, (x, y, x + w, y + h)), L_(B, (x, y, x + w, y + h)), al)
    sonuc['PASS'] = bool(all(v['PASS'] for v in sonuc.values()))
    print(json.dumps(sonuc, ensure_ascii=False))
    if JS: json.dump(sonuc, open(JS, 'w'), indent=1, ensure_ascii=False)
    sys.exit(0 if sonuc['PASS'] else 1)
