"""W06 "ZATEN YENI" SALT OKUMA OLCUSU (Merkez 5 Ara, PR #93 karari 1): canlida yeni altin W06 karti olan ilanlar icin yeniden uretim YOK; canli
kartin bilinen uretim dosyasi oldugu ve o dosyanin bugunku kapilardan gectigi olculur. Etsy yok (canli = galeri-v11-yedek-indir kopyasi),
Drive yalniz okunur (yazim is akisinda, OFIS/GALERI_YENI_ALTIN/W06_YENI/ZATEN_<kosu>/). Kapi kodu ithal edilir; esik / tanim degismez.
Cift dizini D (is akisi indirir):
  D/g/<C>_W06_GENEL.jpg                                galeri girdisi (V11; eski)
  D/uretim/<kosu>/IS.json, yeni/OLCUM_TUM.json, yeni/<C>_W06_GENEL_YENI_TUM_ALTIN.jpg    uretim kaydi ve dosyasi
  D/canli/r<sira>_<id>.jpg                             canli galeri yedegi (r6 = W06)
Olcu (hepsi PASS ise ZATEN_YENI, biri FAIL ise DUR):
  1) canli: hazirla.canli_fark yumusak (p99.9 <= 25, max <= 60) uretim dosyasiyla GECER ve galeri girdisiyle GECMEZ (denetim ESLESME_YENI tanimi);
  2) kapi a-d: denetim.kosu_kapilari (cikti_kapi + yazi_merkez --w06-sablon; +0.4 sikilastirma) hata yok;
  3) doku: altin_doku.py (degismeyen + renk araligi, en az 60 referans) PASS;
  4) yazi kaydirma bilinen FAIL: w06_yazi_kaydir.py PASS (kapi kaydirmayi yakaliyor).
--canli-yok: canli olcusu yapilmaz (uretimi yeni olup canliya yazilmamis kart; durum URETIM_PASS / DUR).
Kullanim: python w06_zaten.py --cift C --kosu K --dizin D --ref DIR --istisna J --rapor R.json [--canli-yok]
"""
import argparse, contextlib, io, json, os, sys, tempfile
from pathlib import Path
from PIL import Image

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
import altin_doku  # noqa: E402
import denetim  # noqa: E402
import hazirla  # noqa: E402
import w06_yazi_kaydir  # noqa: E402

RANK = 6


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ('--cift', '--kosu', '--dizin', '--ref', '--istisna', '--rapor'):
        ap.add_argument(k, required=True)
    ap.add_argument('--canli-yok', action='store_true')
    a = ap.parse_args(argv)
    D, C, K = Path(a.dizin), a.cift, a.kosu
    f = f'{C}_W06_GENEL.jpg'
    kd = D / 'uretim' / K
    yeni, gal = kd / 'yeni' / f.replace('.jpg', '_YENI_TUM_ALTIN.jpg'), D / 'g' / f
    r, hata = dict(cift=C, kosu=K, dosya=f), []
    eksik = [str(p) for p in (yeni, gal, kd / 'IS.json', kd / 'yeni' / 'OLCUM_TUM.json') if not p.is_file()]
    if eksik:
        hata.append(f'girdi yok: {eksik}')
    else:
        # 1) canli
        if not a.canli_yok:
            ck = hazirla.canli_kopya(str(D / 'canli'))
            if RANK not in ck:
                hata.append(f'canli r{RANK} yok (sira {sorted(ck)})')
            else:
                cu = hazirla.canli_fark(Image.open(yeni), ck[RANK]); cg = hazirla.canli_fark(Image.open(gal), ck[RANK])
                r['canli'] = dict(dosya=os.path.basename(ck[RANK]), uretim=cu, galeri=cg)
                if not cu['gecti'] or cg['gecti']:
                    hata.append(f"canli r{RANK} = uretim dosyasi degil (uretim {cu['yumusak_p999']} / {cu['yumusak_max']} gecti {cu['gecti']}; "
                                f"galeri {cg['yumusak_p999']} / {cg['yumusak_max']} gecti {cg['gecti']})")
        with tempfile.TemporaryDirectory() as t:
            T = Path(t)
            # 2) kapi a-d (denetim ile ayni yol)
            with contextlib.redirect_stdout(io.StringIO()):
                S = denetim.kosu_kapilari(D, C, K, [f], a.istisna, T)[f]
            r['kapi'] = dict(cikti=S['cikti'], istisna=S['istisna'], hata=S['hata'], olcum=S['cikti_olcum'])
            if S['cikti'] or S['hata'] or not S['cikti_olcum']:
                hata.append(f"kapi a-d: {(S['cikti'] + S['hata'])[:3]}")
            elif 'k3_galeri_halka' not in S['cikti_olcum']:
                hata.append('k3 galeri sablon bandiyla olculmedi (beklenen: normal yol halka bulamaz)')
            # 3) doku
            isw = T / 'IS_W06.json'; isw.write_text(json.dumps({f: json.load(open(kd / 'IS.json'))[f]}), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()):
                rc = altin_doku.main(['--eski', str(D / 'g'), '--yeni', str(kd / 'yeni'), '--ref', a.ref, '--is', str(isw), '--rapor', str(T / 'DOKU.json')])
            Dk = json.load(open(T / 'DOKU.json'))
            r['doku'] = dict(durum=Dk['durum'], hata=Dk['hata'], referans_n=len(Dk['referans'].get(f, [])),
                             oge={f'k{j + 1}': {o: dict(degismeyen=v['degismeyen'], ref_aralikta=v['ref_aralikta']) for o, v in k.items()}
                                  for j, k in enumerate(Dk['dosyalar'].get(f, []))})
            if rc:
                hata.append(f"doku: {Dk['hata'][:3]}")
            # 4) yazi kaydirma bilinen FAIL (kosu_kapilari'nin yazi_merkez ciktilari)
            yc, yg = T / f'{K}_YC.json', T / f'{K}_YG.json'
            with contextlib.redirect_stdout(io.StringIO()):
                rc = w06_yazi_kaydir.main(['--yeni', str(kd / 'yeni'), '--is', str(isw), '--olcum', str(kd / 'yeni' / 'OLCUM_TUM.json'),
                                           '--yazi-cikti', str(yc), '--yazi-galeri', str(yg), '--istisna', a.istisna, '--rapor', str(T / 'KAY.json')])
            Kj = json.load(open(T / 'KAY.json'))
            r['kaydirma'] = dict(durum=Kj['durum'], ozet=Kj['ozet'], deneme=[(x['kayma'], x['fark'], x['kapi']) for x in Kj['deneme']])
            if rc or not Kj['deneme']:
                hata.append(f"kaydirma: {Kj['hata'][:3] or 'deneme yok'}")
    r['hata'] = hata
    r['durum'] = ('URETIM_PASS' if a.canli_yok else 'ZATEN_YENI') if not hata else 'DUR'
    json.dump(r, open(a.rapor, 'w'), indent=1, ensure_ascii=False)
    print('W06_ZATEN', C, r['durum'], hata[:3], flush=True)
    return 0 if not hata else 1


if __name__ == '__main__':
    sys.exit(main())
