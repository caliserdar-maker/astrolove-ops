"""burc12 kaynak_kes ciktisinin temas sayfasi + acik zemin olcumu (PR #104 kapi duzeltmesi, Merkez 9-10 Ara; yalniz PR deneme isi).
Girdi: kaynak_kes --cikti klasoru (tek_isaret/ ve tek_isaret_DUR/, OLCUM.json). Cikti (--hedef): TEMAS_lacivert.png, TEMAS_beyaz.png
(12 isaret; ust satir ham katman, alt satir degistir.py acik zemin temizligi), ACIK_ZEMIN.json. Log'a yalniz sayi.
Acik zemin olcumu (burc12 urunu: Pure White, Champagne Ivory, Warm Parchment; PLAN.md 37-39, 78): katman 2000 olcege (Etsy gorsel
olcegi, kaynak_kes S) premultiplied kucultulur, beyaz (255) zemine bindirilir; cekirdek disinda (alfa <= 0,9 bolgesi, cekirdek 2 px
genisletilmis haric) zeminden belirgin koyu piksel (luminans < 200) sayisi ve en koyu luminans (p1) = "koyu kenar"; 0,02 < alfa < 0,35
piksel sayisi = "noktali parlama" (degistir.py e = 0,35 esigi altindaki gurultu). Ayni olcum degistir.py hazirla(acik) temizligi
SONRASI da yapilir. hazirla() scripts/galeri_yeni_altin/degistir.py:176-205'in DEGISTIRILMEMIS kopyasi (o dosya import'ta argparse
kosar)."""
import argparse, json, os
import numpy as np, cv2
from PIL import Image, ImageDraw

S = 2000 / 7200
SIRA = ['ARIES', 'TAURUS', 'GEMINI', 'CANCER', 'LEO', 'VIRGO', 'LIBRA', 'SCORPIO', 'SAGITTARIUS', 'CAPRICORN', 'AQUARIUS', 'PISCES']
LACIVERT, BEYAZ = (18, 24, 52), (255, 255, 255)


def hazirla(L, zemin, ince=False):
    """degistir.py:176-205 kopyasi (degistirilmedi)."""
    A = np.asarray(L).astype(np.float32)
    a = A[..., 3] / 255
    e = 0.12 if zemin == 'koyu' else 0.35
    a2 = np.clip((a - e) / (1 - e), 0, 1)
    rgb = A[..., :3]
    if zemin == 'acik':
        if ince:
            Lh = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
            Lref = float(np.percentile(Lh[a > 0.9], 70))
            a2 = a2 * np.clip(Lh / (0.8 * Lref), 0, 1)
            ic = ((a > 0.9) & (Lh > 0.6 * Lref)).astype(np.float32)
        else:
            ic = cv2.erode((a > 0.9).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
        sg = 6.0 if ince else 2.0
        nrm = cv2.GaussianBlur(ic, (0, 0), sg)
        yay = np.stack([cv2.GaussianBlur(rgb[..., c] * ic, (0, 0), sg) / np.maximum(nrm, 1e-4) for c in range(3)], -1)
        if ince:
            yay = np.where((nrm > 1e-3)[..., None], yay, np.median(rgb[ic > 0], 0))
            nrm = np.maximum(nrm, 1.0)
        rgb = np.where((ic > 0)[..., None], rgb, np.where((nrm > 1e-3)[..., None], yay, rgb))
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a2 * 255]).astype(np.uint8), 'RGBA')


def kucult(im, s):
    w, h = max(1, round(im.width * s)), max(1, round(im.height * s))
    return im.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')


def bindir(im, zemin):
    z = Image.new('RGBA', im.size, zemin + (255,)); z.alpha_composite(im); return z.convert('RGB')


def acik_olc(im2000):
    A = np.asarray(im2000).astype(np.float32); a = A[..., 3] / 255
    c = np.asarray(bindir(im2000, BEYAZ)).astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
    cekirdek = cv2.dilate((a > 0.9).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    dis = ~cekirdek & (a > 0.004)
    koyu = dis & (c < 200)
    return dict(koyu_kenar_px=int(koyu.sum()), koyu_kenar_lum_p1=round(float(np.percentile(c[dis], 1)), 1) if dis.any() else None,
                noktali_parlama_px=int(((a > 0.02) & (a < 0.35)).sum()), isaret_px=int((a > 0.5).sum()))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cikti', required=True); ap.add_argument('--hedef', required=True)
    a = ap.parse_args(); os.makedirs(a.hedef, exist_ok=True)
    olc = json.load(open(os.path.join(a.cikti, 'OLCUM.json'), encoding='utf-8'))['tek_isaret']
    ham, tem, sonuc = {}, {}, {}
    for b in SIRA:
        v = olc.get(b, {}); y = v.get('yazilan')
        if not y:
            print(b, 'CIKTI YOK', v.get('kapi'), flush=True); continue
        L = Image.open(os.path.join(a.cikti, y)).convert('RGBA')
        ham[b] = kucult(L, S); tem[b] = kucult(hazirla(L, 'acik'), S)
        sonuc[b] = dict(kapi=v.get('kapi'), ham=acik_olc(ham[b]), temiz=acik_olc(tem[b]))
        print(b, v.get('kapi'), 'ham', sonuc[b]['ham'], 'temiz', sonuc[b]['temiz'], flush=True)
    json.dump(sonuc, open(os.path.join(a.hedef, 'ACIK_ZEMIN.json'), 'w'), indent=1)
    if not ham:
        return 1
    cw = max(i.width for i in ham.values()) + 20; ch = max(i.height for i in ham.values()) + 50
    for ad, zemin, satirlar in (('lacivert', LACIVERT, [ham]), ('beyaz', BEYAZ, [ham, tem])):
        sayfa = Image.new('RGB', (6 * cw + 20, 2 * ch * len(satirlar) + 20), zemin); d = ImageDraw.Draw(sayfa)
        yazi = (230, 230, 230) if zemin == LACIVERT else (0, 0, 0)
        for si, grup in enumerate(satirlar):
            for k, b in enumerate(SIRA):
                if b not in grup: continue
                x = 10 + (k % 6) * cw; y0 = 10 + (si * 2 + k // 6) * ch
                v = olc[b]
                d.text((x, y0), f"{b} {v.get('kapi')} {'ham' if si == 0 else 'degistir.py acik'}", fill=yazi)
                d.text((x, y0 + 12), f"kat {v.get('iou_katman')} dE {v.get('dE2000')} kutu {v.get('kutu_fark')} ken {v.get('kenar_alfa')}", fill=yazi)
                sayfa.paste(grup[b], (x, y0 + 30), grup[b])
        sayfa.save(os.path.join(a.hedef, f'TEMAS_{ad}.png'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
