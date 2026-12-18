# Teshis (18 Ara, Merkez (a)): kapi j farkd6 (E(D_son - D_once), en buyuk) nereden geliyor. Ayni yerde (farkd6 en buyuk noktasi) zincir:
#   once (kapi kaynagi R) -> esleme girdisi I (renk_uyum oge kaydirmasi + kirpma) -> esleme hedefi T (rgb kirpmasindan once)
#   -> esleme cikisi O (kirpma sonrasi) -> son sayfa F (titresim + JPEG). Her halka icin E(D_b - D_a) (L*, sigma 6, cekirdek) en buyugu ve
#   farkd6 noktasindaki degeri; T ile O arasi kirpilan piksel orani (|L_O - L_T| > 0,5). Kirpimlar (2x): once R | son F | toplam fark haritasi (0-4 L*).
# Kullanim: teshis.py ONCE.png SON.jpg ALFA.npz [DOKUM.npz|-] CIKTI.json KIRPIM_KLASOR ETIKET
import sys, os, json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, os.environ['DE_YOL']); import doku_esle as de
ro, so, zp, dp, cj, od, et = sys.argv[1:8]
R_ = np.asarray(Image.open(ro).convert('RGB')); F_ = np.asarray(Image.open(so).convert('RGB'))
z = np.load(zp); K = {str(n): (int(x), int(y)) for (x, y), n in zip(z['_konum'], z['_ad'])}
Dm = np.load(dp) if dp != '-' else None; os.makedirs(od, exist_ok=True); S = {}; se = de.YEREL['se'][0]
Gb = de.girdi_beklenen(R_, z, K)[0] if hasattr(de, 'girdi_beklenen') else None   # 18 Ara (F1): esleme girdisi beklenen (formul)
for ad in ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2', 'tagline', 'cember'):
    if ad not in K: continue
    x, y = K[ad]; a8 = np.asarray(z[ad]); h, w = a8.shape; m = de.cekirdek(a8); mf = m.astype(np.float32)
    if m.sum() < 50: continue
    L = {'R': de._Lharita(R_[y:y + h, x:x + w])[..., 0], 'F': de._Lharita(F_[y:y + h, x:x + w])[..., 0]}
    if Gb is not None: L['G'] = de._Lharita(Gb[y:y + h, x:x + w])[..., 0]
    if Dm is not None and ad + '__I' in Dm.files:
        for k in 'ITO': L[k] = Dm[ad + '__' + k].astype(np.float32)
    D = {k: de._yerel_DL(v, a8)[0] for k, v in L.items()}
    zincir = [('toplam', 'R', 'F')] + ([('girdi', 'R', 'I'), ('esleme_ici', 'I', 'T'), ('kirpma', 'T', 'O'), ('sonrasi', 'O', 'F'), ('esle_cikis', 'R', 'O')] if 'I' in L else [])
    zincir += ([('toplam_F1', 'G', 'F')] if 'G' in L else []) + ([('girdi_beklenen_fark', 'G', 'I')] if ('G' in L and 'I' in L) else [])
    E = {n: de._enerji(D[b] - D[a], mf, se) for n, a, b in zincir}
    if 'G' in L and 'I' in L: S_gi = float(np.abs(L['G'] - L['I'])[m].max())
    else: S_gi = None
    Et = np.where(m, E['toplam'], -1); iy, ix = np.unravel_index(int(np.argmax(Et)), Et.shape)
    r = dict(nokta=[int(ix), int(iy)], dt=round(float(cv2.distanceTransform((a8 > 127).astype(np.uint8), cv2.DIST_L2, 5)[iy, ix]), 1),
             **{n: dict(en_buyuk=round(float(E[n][m].max()), 3), noktada=round(float(E[n][iy, ix]), 3)) for n in E})
    for k in L: r['L_' + k] = round(float(L[k][iy, ix]), 2)
    r['girdi_beklenen_L_en_buyuk_fark'] = None if S_gi is None else round(S_gi, 4)
    if 'O' in L:
        kp = np.abs(L['O'] - L['T']) > 0.5; r['kirpma_orani'] = round(float(kp[m].mean()), 4)
        yy, xx = np.mgrid[0:h, 0:w]; yak = ((yy - iy) ** 2 + (xx - ix) ** 2 <= 30 ** 2) & m; r['kirpma_orani_nokta30'] = round(float(kp[yak].mean()), 4) if yak.any() else None
        r['L_T_en_buyuk_cekirdek'] = round(float(L['T'][m].max()), 2)
    S[ad] = r
    y0, x0 = max(0, iy - 100), max(0, ix - 100); y1, x1 = min(h, iy + 100), min(w, ix + 100)
    par = [R_[y + y0:y + y1, x + x0:x + x1], F_[y + y0:y + y1, x + x0:x + x1]]
    hm = np.clip(E['toplam'][y0:y1, x0:x1] / 4.0 * 255, 0, 255).astype(np.uint8); hm = cv2.cvtColor(cv2.applyColorMap(hm, cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)
    kar = [par[0], par[1], hm]
    hh = max(p.shape[0] for p in kar); ww = sum(p.shape[1] + 6 for p in kar); C = np.full((hh, ww, 3), 255, np.uint8); xo = 0
    for p in kar: C[:p.shape[0], xo:xo + p.shape[1]] = p; xo += p.shape[1] + 6
    Image.fromarray(C).resize((C.shape[1] * 2, C.shape[0] * 2), Image.NEAREST).save(f'{od}/{et}_{ad}.png')
json.dump(S, open(cj, 'w'), indent=1); print(et, json.dumps({a: (v['toplam'], v.get('toplam_F1'), v.get('esleme_ici'), v.get('girdi_beklenen_fark'), v.get('girdi_beklenen_L_en_buyuk_fark')) for a, v in S.items()}))
