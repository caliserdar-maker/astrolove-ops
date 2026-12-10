"""#113 mutasyon: galeri78.py gecici bozulur, _arac/k4_yeniden.py kosar (cikis != 0 beklenir); dosya ve MANIFEST geri yuklenir."""
import hashlib, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
D = Path('<KOK>/yeni_urun_plan/galeri_cam_std')
F = D / 'galeri78.py'; MAN = D / 'galeri78' / 'MANIFEST.json'; ESKI = D / 'galeri78' / 'MANIFEST_k4eski.json'
ham, man, eski = F.read_bytes(), MAN.read_bytes(), ESKI.read_bytes()
h0 = hashlib.sha256(ham).hexdigest()
s0 = ham.decode('utf-8')
M = [
    ('bos olcum kontrolu + sahne kumesi kaldir', "    if set(olc) != set(pilot_olc):", "    if False:"),
    ('olcum yok -> atla', "            hata.append(f'{ad} olcum yok'); continue", "            continue"),
    ('anahtar kumesi kaldir', "        if set(v) != set(P):", "        if False:"),
    ('tasarim_disari kaldir', "        if v['tasarim_disari_px'] != 0: hata", "        if False: hata"),
    ('jpg kontrolu kaldir', "if klasor is not None and not jpg_saglam(klasor + ad + '.jpg'):", "if False:"),
    ('jpg yalniz varlik (eski)', "if klasor is not None and not jpg_saglam(klasor + ad + '.jpg'):", "if klasor is not None and not os.path.isfile(klasor + ad + '.jpg'):"),
    ('jpg load kaldir', "            im.load()\n", "            pass\n"),
    ('jpg format kaldir', "            return im.format == 'JPEG'", "            return True"),
    ('jpg istisna -> True', "    except Exception:\n        return False\n\n\ndef k4_kontrol", "    except Exception:\n        return True\n\n\ndef k4_kontrol"),
    ('geometri esitligi kaldir', "            if v[key] != ref: hata.append(f'{ad}.{key}')", "            pass"),
    ('cift_sonuc K4 kaldir', "v['K2'] == 'PASS' and v.get('K4') == 'PASS' and", "v['K2'] == 'PASS' and"),
    ('cift_sonuc K3 sahne kumesi kaldir', "and set(k3) == set(Y.CAM + Y.STD) \\", "and True \\"),
    ('cift_sonuc K3 PASS kaldir', "and all(x.get('sonuc') == 'PASS' for x in k3.values())", "and True"),
    ('K2 esik 19', "min(pay.values()) >= K2_MIN", "min(pay.values()) >= K2_MIN - 1"),
]
sonuc = []
try:
    for ad, a, b in M:
        a_, b_ = a.replace('\n', '\r\n'), b.replace('\n', '\r\n')
        n = s0.count(a_)
        if n != 1:
            sonuc.append((ad, f'DESEN {n}')); print('??', ad, n, flush=True); continue
        F.write_bytes(s0.replace(a_, b_).encode('utf-8'))
        r = subprocess.run([sys.executable, '-I', str(D / '_arac' / 'k4_yeniden.py')], capture_output=True, text=True, encoding='utf-8', errors='replace')
        y = 'YAKALANDI' if r.returncode != 0 else 'KACTI'
        sonuc.append((ad, y)); print(y, r.returncode, '|', ad, '|', (r.stdout.splitlines() or [''])[-1][:150], flush=True)
        MAN.write_bytes(man); ESKI.write_bytes(eski)
finally:
    F.write_bytes(ham); MAN.write_bytes(man); ESKI.write_bytes(eski)
    assert hashlib.sha256(F.read_bytes()).hexdigest() == h0
kac = [a for a, y in sonuc if y != 'YAKALANDI']
print(f'OZET {len(sonuc) - len(kac)}/{len(sonuc)} yakalandi; kacan {kac}')
sys.exit(1 if kac else 0)
