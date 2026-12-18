"""SET_FIYAT.json -> rapor tablolari (markdown). Kullanim: python rapor_tablo.py SET_FIYAT.json"""
import json, sys

d = json.load(open(sys.argv[1], encoding='utf-8'))
CM = {'8x10': '20x25', '11x14': '28x36', '12x16': '30x41', '12x18': '30x46', '16x20': '41x51',
      '16x24': '41x61', '18x24': '46x61', '24x36': '61x91', 'A4': '21x30', 'A3': '30x42', 'A2': '42x59'}


def ad(b):
    return f'{b} / {CM[b]} cm' if b.startswith('A') else f'{b} in / {CM[b]} cm'


def f(x):
    return f'{x:.2f}'.replace('.', ',')


for set_ad, satirlar in d['set'].items():
    print(f'\n### {set_ad}: sade tablo\n')
    print('| Boy | Fiyat (USD) | ABD kalan | Avrupa kalan | Diğer kalan |')
    print('|---|---|---|---|---|')
    for r in satirlar:
        b = r['bolge']
        print(f"| {ad(r['boy'])} | {f(r['fiyat'])} | {f(b['ABD']['kalan_ucretli'])} | {f(b['Avrupa']['kalan_ucretli'])} | {f(b['Diger']['kalan_ucretli'])} |")
for set_ad, satirlar in d['set'].items():
    print(f'\n### {set_ad}: ayrıntı (kalan / Offsite satışında kalan / %20 kuponla kalan / başa baş ROAS; üretici)\n')
    bolgeler = list(satirlar[0]['bolge'].keys())
    print('| Boy | Fiyat | ' + ' | '.join(bolgeler) + ' |')
    print('|---|---|' + '---|' * len(bolgeler))
    for r in satirlar:
        h = []
        for g in bolgeler:
            x = r['bolge'][g]
            h.append(f"{f(x['kalan_ucretli'])} / {f(x['kalan_offsite_ucretli'])} / {f(x['kalan_kupon20_ucretli'])} / {x['basabas_roas_ucretli']} ({x['pp_ad']}; üretim {f(x['uretim'])}, kargo {f(x['kargo'])}, alıcı kargo {x['kargo_ucreti']})")
        print(f"| {r['boy']} | {f(r['fiyat'])} | " + ' | '.join(h) + ' |')
print('\nKargo ücreti önerisi:', d['kargo_ucreti_onerisi'])
