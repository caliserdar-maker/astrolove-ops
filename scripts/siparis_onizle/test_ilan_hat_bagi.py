#!/usr/bin/env python3
"""Ilan-hat bagi testi (4 Ara 2026, Siparis-Hatti-Tamamlama E; KARARLAR_20261204_171). AG YOK (socket kapali; dosya okuma).
Kaynak: data/pod/etsy_varyasyon_adlari.json (envanter-oku mod=hat salt okuma kosusu 47238527815; varyasyon_adlari_kur.py) + kart metni
(scripts/kart_standart/kartlar.py C1_SATIR). Musteri verisi yok.
YONTEM (inceleme E YUKSEK 1-2 sonrasi, ISLEVSEL): Etsy'deki her (Format, Color, Size) uclusu ve her ciftin alan adlari icin sahte siparis
okumasi (KISISEL.json bicimi) kurulur ve GERCEK hat kodundan gecirilir:
  siparis_v2 (KARAR, Serdar 4 Ara Secenek A: MIDNIGHT_BLUE her format, PURE_WHITE yalniz baski): siparis-yardimci.yml siparis_v2 isinin
  "Girdi (KISISEL.json) + maske" adimi BASH ile TAMAMEN kosulur (O4 D1-D2, RAPOR_HAT_TAMAMLAMA §4 YUKSEK 1-2; O4 inceleme 1. tur):
  run betigi PyYAML ile okunur; GitHub'in varsayilan kabugu `bash -e` ile, adimin env eslemesiyle (FMT, RK, MOD, CO, ID_, GH) kosar.
  Betikte tek degisiklik yol tasimasi: /tmp/g -> kosuya ozel klasor, /tmp/vo/bin/python -> testi kosan python (YOL_TASI).
  Drive okumasi sahte rclone ile: yalniz beklenen yolda (gdrive:ASTROLOVE/SIPARIS/<sahte receipt>/<en yeni OKUMA>/) sahte KISISEL.json verir.
  Kabul = cikis 0 (siparis_v2_girdi.py dahil, gercek betik); ciktilar betigin GITHUB_ENV'e yazdiklari (TESLIM_TUR, FMT, RENK, CIFT, OLCU,
  ISIM_DUZEN). Karar tablosu (V2_KARAR + BASKI, Serdar 4 Ara) yalniz beklenen deger; bash sonucuyla ve kesit_olcum siniflamasiyla
  karsilastirilir (metin ayristirma karar icin kullanilmaz). Her cift (78) hattin CO kapisindan ve kendi alan adlariyla kosar.
  Bash kosusunda ag YOK: curl / wget / gh / git / ssh / nc sahte (cagri = FAIL), alt surec python'unda socket kapali (sitecustomize).
  O4 tur 4 (KARARLAR_20261204_227), fail-closed uc kural:
  1. Davranis: yml'deki her ret kurali icin bilinen KOTU girdi (kotu_girdiler: hedef, receipt, tani, mod, format, renk, isim_duzen, OKUMA /
     KISISEL yok ya da bos, receipt_id, dispatch ile Etsy Format / Color / Size / ilan uyusmazligi) RET olmali; sir bos VE dolu kosar.
  2. GITHUB_ENV yazma kapisi: girdi adimi disinda GITHUB_ENV / GITHUB_OUTPUT / GITHUB_PATH / BASH_ENV gecen her satir IZINLI_YAZIM'da
     birebir olmali (metin aramasi; heredoc, cat, tee, degisken fark etmez); uses yalniz IZINLI_USES ve girdi adimindan once.
  3. Dondurma (KARARLAR_232): siparis_v2 isinin TAMAMI + workflow env / defaults / permissions / concurrency SHA256 = ONAYLI_OZET;
     is metnindeki her degisiklik FAIL ("ozet guncellenmeli, yeniden inceleme gerekli"). siparis_v2 modlariyla kosan baska is ya da
     kosulsuz is FAIL. 5 Ara 2026 (Siparis-Hatti-Kusursuz) genisletme: ozete siparis_v2_on_denetim isinin tamami (R-84-2), workflow_dispatch
     girdilerinin aciklama disi tanimi (default / required / type / options; R-78-2) ve siparis_v2 ailesinin cagirdigi betiklerin kapanisinin
     (cagrilan_betikler: run metnindeki scripts/... yollari + yerel import + bindir.sh kopyalari + pod78_ids.csv) SHA256'si (R-78-1) girer;
     ayrica betik listesi ONAYLI_BETIKLER ile birebir ve her betikte runner ortam / yol dosyasi yazim aramasi (YASAK_YAZIM) FAIL verir.
  github_env_oku: \\r, bos heredoc siniri, bos ad FAIL (dosya bayt olarak okunur). Sahte rclone birden cok OKUMA verir, en yeniyi ister.
  Eski yol (diger renkler ve PW dijital): siparis-giris.yml renk ve olcu secenekleri (yalniz secenek denetimi; eski yolun kapi seti farkli).
Siparis okumasindaki ozellik adlari: envanter "Primary color" -> siparis "Color" (VARSAYIM, SIPARIS_AD; kanit: siparis_v2 renk kapisi "Color"
okur ve gercek siparisler bu kapidan geciyor; okuma kodu scripts/etsy/siparis_kisisel.py formatted_name'i aynen yazar).
Kart (C1_SATIR) format basliklari Etsy formatlariyla iki yonlu ayni olmali. kupa / yd: veride aile yoksa BILGI satiri basilir (denetlenmedi).
SINIR: Etsy panelinden SONRADAN yapilan degisikligi YAKALAMAZ (veri kosu aninin fotografidir; yeni envanter kosusu + yeni veri gerekir)."""
import ast
import atexit
import contextlib
import copy
import csv
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
import kesit_olcum as KO  # noqa: E402
import siparis_v2_girdi as G  # noqa: E402
import yaml  # noqa: E402

VERI = KOK / "data" / "pod" / "etsy_varyasyon_adlari.json"
BURCLAR = {"ARIES", "TAURUS", "GEMINI", "CANCER", "LEO", "VIRGO", "LIBRA", "SCORPIO", "SAGITTARIUS", "CAPRICORN", "AQUARIUS", "PISCES"}


def sabitler(yol, *adlar):
    """Modulu calistirmadan (AST) basit sabitleri okur: ad = "x" | ad1, ad2 = "x", "y" | ad = re.compile(r"...", ...)."""
    d = {}
    for n in ast.parse(Path(yol).read_text(encoding="utf-8")).body:
        if not isinstance(n, ast.Assign):
            continue
        for h in n.targets:
            if isinstance(h, ast.Name) and h.id in adlar:
                v = n.value
                if isinstance(v, ast.Call) and getattr(v.func, "attr", "") == "compile":
                    v = v.args[0]
                d[h.id] = ast.literal_eval(v)
            elif isinstance(h, ast.Tuple) and isinstance(n.value, ast.Tuple):
                for e, v in zip(h.elts, n.value.elts):
                    if isinstance(e, ast.Name) and e.id in adlar:
                        d[e.id] = ast.literal_eval(v)
    eksik = set(adlar) - set(d)
    assert not eksik, f"{yol}: sabit okunamadi {eksik}"
    return d


def yml_renk_secenek(yol, girdi="renk"):
    m = re.search(girdi + r":\s*\n(?:\s+\w+:.*\n)*?\s+options:\s*\[([^\]]+)\]", Path(yol).read_text(encoding="utf-8"))
    assert m, f"siparis-giris {girdi} secenekleri okunamadi"
    return {x.strip().strip('"') for x in m.group(1).split(",")}


YML = KOK / ".github" / "workflows" / "siparis-yardimci.yml"
ADIM = "Girdi (KISISEL.json) + maske"                                  # siparis_v2 isinin girdi adimi (format + renk + girdi kapisi)
YOL_TASI = (("/tmp/vo/bin/python", '"$O4_PY"'), ("/tmp/g", '"$O4_TG"'))   # betikte TEK metin degisikligi: sabit yollar kosuya ozel yola
SAHTE_RECEIPT = "9000000001"                                           # CLAUDE.md test receipt bicimi (900000000N)
SAHTE_ARAC = ("curl", "wget", "gh", "git", "ssh", "nc")                # cagri = ag denemesi (FAIL)
CIKTI = ("TESLIM_TUR", "FMT", "RENK", "CIFT", "OLCU", "ISIM_DUZEN")    # betigin GITHUB_ENV'e yazdigi, testin denetledigi ciktilar
IFADE = re.compile(r"\$\{\{(.*?)\}\}", re.S)
GITHUB_SAHTE = {"run_id": "1", "run_number": "1", "run_attempt": "1", "repository": "sahte/depo", "event_name": "workflow_dispatch",
                "workflow": "siparis-yardimci", "ref": "refs/heads/main", "sha": "0" * 40}
SAHTE_SIR = "sahte-sir-degeri-0123456789"                             # sir kurali dolu VE bos sirla kosar (KARARLAR_20261204_227)
SAHTE_OKUMA = "OKUMA_2/\nOKUMA_10/\nOKUMA_9/"                         # sahte rclone lsf: en yeni (sort -V) OKUMA_10; yml baskasini kopyalarsa ret
IZINLI_YAZIM = {                                                       # girdi adimi DISINDA GITHUB_ENV / GITHUB_OUTPUT / GITHUB_PATH / BASH_ENV izinli satirlar (birebir)
    'echo "SYS_PY=$(command -v python3)" >> "$GITHUB_ENV"',   # siparis-yardimci.yml siparis_v2 rclone adimi
    'grep -qE \'^[[:space:]]*client_id[[:space:]]*=[[:space:]]*\\S\' ~/.config/rclone/rclone.conf && echo "RCLONE_CONFIG_GDRIVE_CLIENT_SECRET=$GOOGLE_CLIENT_SECRET" >> "$GITHUB_ENV" || true; fi',   # siparis-yardimci.yml siparis_v2 rclone.conf adimi
    'echo "HALKA_RC=${HRC}${PRC}" >> "$GITHUB_ENV"                       # 2 Ara: HAM cikis kodlari (HALKA_KAPI_ATLA oncesi); YALNIZ_KONTROL "00" ister',   # siparis-yardimci.yml siparis_v2 Kapilar adimi
    'echo "KAPI_SINIF=$SINIF" >> "$GITHUB_ENV"',   # siparis-yardimci.yml siparis_v2 Kapilar adimi (6 Ara KARARLAR_20261206_93; deger TEMIZ / UYARI / ENGEL, kabukta sabit)
    'echo "TUM_RC=$TR" >> "$GITHUB_ENV"',   # siparis-yardimci.yml siparis_v2 Kapilar adimi (6 Ara; TR kabukta sayisal hesap)
}
IZINLI_USES = ("actions/checkout@v4", "actions/setup-python@v5")      # yalniz girdi adimindan ONCE
ONAYLI_OZET = "f17b5fb4cf83cd8ea5dce9c0f6cbd549976644025151eef333e06ab74d48a85b"   # 19 Ara PR #200 (Merkez; DOKU_ESLE, varsayilan KAPALI; POSIX yol ayiriciyla, ayni yontem): doku_esle (X 0,6, farkd6 / uc3 F1 referansi, kaydirma_ri) + renk_uyum (R -> I kaydirma kontrolu, esleme oncesi) + siparis_kapi (j: kaydirma_ri ENGEL) + kapi_db_pw (bindir, PW L iki kol) + bindir / TABAN SHA; bagimsiz inceleme + Merkez Merge bekler. Onceki abb4ca89...: 18 Ara PR #200 inceleme (DOKU_ESLE, varsayilan KAPALI; POSIX yol ayiriciyla, ayni yontem): doku_esle (yerel artik siniri, leke_yerel, kaydirma) + siparis_kapi (j yerel leke ENGEL, kaydirma UYARI) + kapi_sinif (j engel -> ENGEL) SHA; bagimsiz inceleme + Merkez Merge bekler. Onceki d80015d5...: 18 Ara B1 leke (DOKU_ESLE, varsayilan KAPALI; POSIX yol ayiriciyla, ayni yontem): yalniz doku_esle + siparis_kapi SHA (j leke orani, kaynak sayfa yoksa sebep = ENGEL); bagimsiz inceleme + Merkez Merge bekler. Onceki de031267...: 18 Ara PR #196 (DOKU_ESLE, varsayilan KAPALI; POSIX yol ayiriciyla, ayni yontem; yontem main ozeti 9cf3bbe7 ile birebir dogrulandi): cagrilan betik SHA (kapi_sinif j sebep ENGEL, halka_yama renk_uyum / siparis_kapi / kapi_a / bindir + doku_esle.py); siparis_v2 is metni degismedi; bagimsiz inceleme + Merkez Merge bekler. Onceki 9cf3bbe7...: 10 Ara #126 inceleme madde 7 (Merkez; ayni yontem, POSIX yol ayiriciyla; yontem onceki ozet 0fe27346... ile birebir dogrulandi): yalniz kesit_olcum SHA (alan_tekrarli: eski + yeni isim etiketi karisik her durumda FAIL); bagimsiz inceleme + Merkez Merge bekler. Onceki 0fe27346...: 10 Ara madde 43 (PR #125; POSIX yol ayiriciyla, ayni yontem, HEAD ozeti CI f695ef18 ile birebir dogrulandi): poster kutu etiketi "Name Under <Burc>" + eski etiketler (kesit_olcum isim_etiketi_kanonik / alan_tekrarli, siparis_v2_girdi alan_tekrar_yok, sahte_ornek_girdi, sahte_senaryo G04a); bagimsiz inceleme + Merkez Merge bekler. Onceki b9c7545c...: 10 Ara #108 takip (Merkez karari; POSIX yol ayiriciyla, ayni yontem): motor aed20f78 (= d05dccb0 + amp_beklenen olcum adimi fail-closed: bos ic / dis bolge FAIL, cokme yok), mg ref + gpt_ref + notice aed20f78, TABAN_aed20f78 (yalniz amp_beklenen SHA degisti), bindir.sh aciklama satiri. Onceki bf281195...: 10 Ara gece #108 5. tur (Merkez karari; POSIX yol ayiriciyla hesaplandi, ayni yontem): motor d05dccb0 (= 98383b69 + isimsiz siparis z dict'te f blogu ('tagline' in z) + DUSUK_PAY 0.25 -> 0.125 sikilastirma + q100 bagimliligi yazili), mg ref + gpt_ref + notice d05dccb0, TABAN_d05dccb0 (siparis_kapi + amp_beklenen SHA), halka_yama siparis_kapi ('tagline' in z) + bindir SHA. Onceki 05c39524...: 10 Ara aksam #108 4. tur (Merkez karari; POSIX yol ayiriciyla hesaplandi, yontem onceki ozeti bdf12406 ile birebir verdi): motor 98383b69 (= 0121b844 + amp_beklenen sikilastirma: yaygin fark, D > 4 kume, dis halka 12 px, tagline kaydirmasi, acik FAIL dali, connectivity=8), mg ref + gpt_ref + notice 98383b69, TABAN_98383b69 (siparis_kapi + amp_beklenen SHA), halka_yama siparis_kapi (tagline argumani) + bindir SHA. Onceki bdf12406...: 10 Ara #108 yeniden tasarim (Merkez karari): motor 0121b844 (= ed3c7dfe + amp_beklenen: & kapisi beklenen goruntu kosulu dE76 > 8 kume, fail-closed; mevcut kosullar aynen), mg ref + gpt_ref + notice 98383b69, TABAN_98383b69 (amp_beklenen.py SHA dahil), halka_yama siparis_kapi + bindir SHA. Onceki fcde21ce...: 10 Ara #108 inceleme duzeltmesi (Merkez karari): motor ed3c7dfe (= 0176da28 + amp_siluet renk sapmasi kosulu, dik uzaklik < 0.22; esik 0.90 aynen), TABAN amp_siluet.py SHA dahil. Onceki 16636416...: 9 Ara & kapisi doku siluet (Merkez onayi; esik 0.90 aynen): motor 0176da28 (= d2b414ee + amp_siluet: beklenen AMP_YUZEY dokusuna izdusum, ayrisamayan piksel olcumden cikar, mask yarisindan fazlasi olculemezse bos siluet = FAIL), mg ref + gpt_ref + notice ed3c7dfe, TABAN_ed3c7dfe, halka_yama siparis_kapi + bindir SHA. Onceki edd960e1...03a9 (main 1e7968cc): 9 Ara A4 senaryo G04b PASS / G04c-d karisik FAIL + K1 kesit artik yakalanir (sahte_senaryo, sahte_kusur SHA). Onceki 29916e0f...2d27: 9 Ara Saglik testi A1 / A2 / A4 (Merkez onayi): kanonik Format (dijital ilan, "Printed"), dijital78_ids.csv, farkli burcta Left / Right; kesit_olcum + siparis_v2_girdi SHA, VERI_SABIT + dijital78_ids.csv. Onceki d8df8399...d501: 9 Ara Saglik testi: kesit_olcum mesaj merkezi yildiz kumesi suzgecli olculur (esik 0.15 aynen; Serdar "evet" Merkez araciligiyla); yalniz kesit_olcum SHA degisti. Onceki d9e2e115...5a0c: 6 Ara Siparis-Uyari-Kapisi (KARARLAR_20261206_93): Kapilar + yazim adimi ENGEL / UYARI siniflamasi (kapi_sinif.py); BAGIMSIZ INCELEME BEKLER (oturumda alt ajan yok talimati), Serdar Merge onayi. Onceki 0eebe8fd...160e: 5 Ara Siparis-Otomasyon (PR #94): #92 kalanlari (sahte_kisisel tek satir base64 kapisi + set -f, iki adim); bagimsiz inceleme 1. tur bu degisiklikte bulgu vermedi; Serdar Merge onayi bekler. Onceki b68ea1b3...4a62. dondurma_ozeti: siparis_v2 + siparis_v2_on_denetim isleri, girdi tanimlari (aciklama disi), cagrilan betik SHA256'lari; 5 Ara 2026 Siparis-Test-Kosusu C (sahte_kisisel girdisi, olay dosyasindan maskeli okuma + SK kurali; main 984e4ed uzerine, onceki c32ea020...6b93 = #88 format adlari). Yeni ozet bagimsiz inceleme + Serdar Merge onayi ister
ON_IS = "siparis_v2_on_denetim"                                        # 5 Ara R-84-2: siparis_v2 ailesinin ilk isi (needs); Drive sirri YOK
ONAYLI_BETIKLER = {                                                   # cagrilan_betikler() -> SHA256 (R-78-1); 5 Ara 2026
    "data/pod/dijital78_ids.csv": "1a22c26487c5f483eb3e34e400b5521b7e800020732c2c2714af71652360ef3f",
    "data/pod/etsy_varyasyon_adlari.json": "e4253fb0cb55db9650764839e21412585c766f7c988c1668e69dd6f5efa4a2ee",
    "data/pod/pod78_ids.csv": "457e9f0f6e988fa083ee7c6333dd70aab522c2280326ed6be24fe035ff6b46e4",
    "data/pod/sahte_kusur.json": "d7f17ca29b2761bd51e5b303a653bf7de9494fc8c50453ecdd104b181cee2972",
    "data/pod/sahte_senaryo.json": "215a8ba41aa8626b07507f360dac728a230c6cdd2b8cb638c20acb1bfa75479e",
    "scripts/siparis_onizle/kapi_sinif.py": "2965e760cd22d70cd6ceb5285b9e26ba30aff9c5cb1839bf860a2e713c160b18",   # 6 Ara KARARLAR_20261206_93; 18 Ara j yerel leke (engel) -> ENGEL (PR #200 inceleme, Merkez); 18 Ara j olculemedi (sebep) -> ENGEL (PR #196 inceleme D1)
    "scripts/rclone_kur.sh": "4a92a378a9223280011585eb7ef80d4d6eef560aa7121e287f123f232ed9441a",
    "scripts/siparis_onizle/halka_kapi.py": "a30a863950abe7abd7a8e57ec441025f4760770bf4b13750eed7be0c0c08ef48",
    "scripts/siparis_onizle/halka_yama/TABAN_aed20f78.sha256": "9edfd0af7625888a0734a50ce4d6b6012a6efc48e8f265e52f19cbe38112c059",
    "scripts/siparis_onizle/halka_yama/bindir.sh": "35121dd1d595ea00f87d0afd10462f49fbd04c1f8bbe233e6ebb45850a97fb68",
    "scripts/siparis_onizle/halka_yama/doku_esle.py": "dd434ae557cf96627e07caa1dce7976c265fa964572849a6046e2ebec621828a",   # 19 Ara PR #200 (Merkez): mutlak tavan X 0,6 (4 tur), leke_yerel farkd6 / uc3 (girdi_beklenen F1 referansi), kaydirma_ri (R -> I). Onceki 10984618: 18 Ara PR #200 inceleme: yerel artik siniri (yerel_sinirla, 2x) + leke_yerel + kaydirma kaydi. Onceki 0e945bc7: 18 Ara B1 leke (yontem: akis yonunde yumusatma + orta bant, cember dahil; ortanca Lab kaydirma; olc leke orani). Onceki 7ff2ee66: PR #196 inceleme D2 (bindir.sh kopyalar; yalniz DOKU_ESLE=1)
    "scripts/siparis_onizle/halka_yama/halka_kodla.py": "4d5a27b4a98e549c95a3d8df2b14b25abd0d34847d9090630a26743544a7448f",
    "scripts/siparis_onizle/halka_yama/kapi_db_pw.py": "d98f7694fdeb21589cd6d90fec5880a01b4f77738eb295c68b10cee163f4e1a9",   # 18-19 Ara PR #200: bindir.sh kopyalar (PW L iki kol: once + beklenen sayfa; yalniz DOKU_ESLE=1)
    "scripts/siparis_onizle/halka_yama/kapi_a.py": "04bb367d3bf2ed3245ca27491599899b62ac99c658a4b57efa3af274d9678148",
    "scripts/siparis_onizle/halka_yama/olcu.py": "b8d78534809cc9b2d34490c5d659366d773969fc358b650db024bc55bef5b935",
    "scripts/siparis_onizle/halka_yama/renk_uyum.py": "138e76a66c8e22c333a3d47abcb2a6ca1b52d362ea60212fd57f7ce8f2ea49c0",
    "scripts/siparis_onizle/halka_yama/siparis_kapi.py": "bbdbe06e12a27b477043b0e92a5e393aed8467f0b109b07d6bc3264bc4fd13ce",
    "scripts/siparis_onizle/halka_yama/siparis_uret.py": "fd669b5d928172baa46a27bd3440a76c4bf0c6e3d19ecbbf53df065ceea90cf3",
    "scripts/siparis_onizle/halka_yama/teslim_jpg.py": "d0beb35d7d540c5e399119431abc57553a870a6001cda422c2471163c037cde3",
    "scripts/siparis_onizle/kesit_olcum.py": "f89f5b8316a90e12f8dd3aded6ffbd8ae3fabd06fd0ca3ca48573ca6a77f2ec3",
    "scripts/siparis_onizle/kusur_uygula.py": "94cd20d733c7e60b4222a2bfe6a34626986e51cccf5e935285b96352b2800c3e",
    "scripts/siparis_onizle/motor_tani_olc.py": "7aecd3895f2931960806e3a152cebcc51f740a350779e8ace79dec0b95305fc3",
    "scripts/siparis_onizle/pw_duzenle.py": "12ed478dc4caf6e511c9a5d1085489cc268a707e84c8ac1361f66f06b98bd14b",
    "scripts/siparis_onizle/pw_ornek_fail.py": "bc50d9b7c3e9b23075582b44f93fb8449b8e29d23bdf3bb57f1cfa623dd52a30",
    "scripts/siparis_onizle/pw_ornek_girdi.py": "e23df772eeaf380fd60195723400e0668559914e65d07e9e77e42d2265691751",
    "scripts/siparis_onizle/sahte_ornek_girdi.py": "89af6b2024e2cced093f9154b3cea6da6ac4bed21bcf97b82b53422f452139be",
    "scripts/siparis_onizle/siparis_v2_girdi.py": "98e12fa4e227c31b4f6b1e39cc0408b6c46c57760fbde2bc1373b019edd0d12e",
    "scripts/siparis_onizle/siparis_v2_on_denetim.py": "26b125f22cb38ca9115448053316085f28ce868e9b24e6c08896e0f9e39ee311",
    "scripts/siparis_onizle/yalniz_kontrol.py": "1ea624396734dbffbf90162f78f46b692f662d7ad0d5a2e5bd53525782ed4022",
    "scripts/siparis_onizle/zemin_duzelt.py": "889d088036e8accee5a30ad5ed40c64940187b1694565e5ccbbe9cd45c9f3651",
}
YASAK_YAZIM = re.compile(r"GITHUB|BASH_ENV|ENV_FILE|\$\{!|_runner_file_commands|file_commands|set_env_|add_path_|set_output_|save_state_|step_summary_")
# R-78-1 (inceleme ORTA 3 sonrasi sikilastirildi): IZINLI_GITHUB_OKUMA adlari satirdan cikarildiktan sonra "GITHUB" kalan her satir (birlestirme,
# % bicim, join, satira bolunmus ad), BASH_ENV, bash dolayli genisletme ${!v}, runner dosya komutu klasoru / dosya onekleri yasak.
IZINLI_GITHUB_OKUMA = re.compile(r"GITHUB_(EVENT_PATH|RUN_ID|RUN_ATTEMPT|RUN_NUMBER|SHA|REPOSITORY|WORKSPACE|ACTOR|REF|SERVER_URL|API_URL|JOB)\b")
_TD = Path(tempfile.mkdtemp())
atexit.register(shutil.rmtree, _TD, True)
_BETIK = {}
_KAPI = {}


def ifade(ic, girdi, envb, sir=""):
    """GitHub ifadesi -> metin. YALNIZ basit erisim: inputs.X (tanimli girdi), secrets.X (""), env.X (is + adim env), github.X (GITHUB_SAHTE).
    Operator, islev, baska baglam ya da tanimsiz ad: AssertionError (fail-closed; O4 inceleme 2. tur YUKSEK 1)."""
    m = re.fullmatch(r"\s*(inputs|secrets|env|github)\.([A-Za-z_][A-Za-z0-9_]*)\s*", ic)
    assert m, f"taninmayan ifade ${{{{{ic}}}}}"
    k, ad = m.groups()
    if k == "secrets":
        return sir
    t = {"inputs": girdi, "env": envb, "github": GITHUB_SAHTE}[k]
    assert ad in t, f"tanimsiz {k}.{ad}"
    return t[ad]


def ifade_uygula(metin, girdi, envb, sir=""):
    return IFADE.sub(lambda m: ifade(m.group(1), girdi, envb, sir), metin)


def github_env_oku(metin):
    """GitHub runner GITHUB_ENV bicimi: AD=DEGER ya da AD<<SINIR / satirlar / SINIR; son yazim kazanir (O4 inceleme 2. tur YUKSEK 2).
    Bozuk bicim AssertionError (GitHub adimi FAIL eder)."""
    assert "\r" not in metin, "GITHUB_ENV'de \\r (runner yalniz \\n ile boler; deger \\r tasir)"
    d, sat, i = {}, metin.split("\n"), 0
    while i < len(sat):
        x = sat[i]
        i += 1
        if not x:
            continue
        e, h = x.find("="), x.find("<<")
        if e >= 0 and (h < 0 or e < h):
            assert e > 0, "GITHUB_ENV bos ad"
            d[x[:e]] = x[e + 1:]
            continue
        assert h > 0, "GITHUB_ENV bozuk satir ya da bos ad"
        ad, sinir, deger = x[:h], x[h + 2:], []
        assert sinir, "GITHUB_ENV bos heredoc siniri"
        while True:
            assert i < len(sat), "GITHUB_ENV heredoc sonu yok"
            y = sat[i]
            i += 1
            if y == sinir:
                break
            deger.append(y)
        d[ad] = "\n".join(deger)
    return d


O2_EK = re.compile(r"(.*?)\s*&&\s*inputs\.senaryo\s*==\s*''\s*&&\s*inputs\.kusur\s*==\s*''\s*")   # KARARLAR_20261204_242 madde 4
O2_KAPI_IF = ("${{ (inputs.senaryo != '' || inputs.kusur != '') && inputs.mod != 'siparis_v2' && inputs.mod != 'pw_ornek' "
              "&& inputs.mod != 'sahte_ornek' }}")                    # o2_girdi_kapisi: AYRISTIRILMAZ, birebir sabit (siparis_v2 modlarinda kosmaz)
O2_KAPI_IS = {"if": O2_KAPI_IF, "runs-on": "ubuntu-latest", "timeout-minutes": 5,   # inceleme KARARLAR_242 DUSUK 4: isin TAMAMI
              "steps": [{"name": "senaryo / kusur yanlis modda", "run": 'echo "::error::senaryo / kusur yalniz mod=sahte_ornek"\nexit 1\n'}]}
O2_KUSUR_IF = "${{ env.KUSUR != '' && inputs.mod == 'sahte_ornek' }}"   # KARARLAR_242 madde 1: kusur adimi yalniz sahte kipte


def is_kosulu(kosul):
    """Is kosulu `${{ inputs.mod == 'a' [|| inputs.mod == 'b' ...] [&& inputs.senaryo == '' && inputs.kusur == ''] }}` -> ({a, b}, O2 eki var mi).
    O2 eki yalniz sonda ve TAM bu bicimde (KARARLAR_20261204_242 madde 4); baska her ifade AssertionError."""
    m = re.fullmatch(r"\s*\$\{\{(.*)\}\}\s*", str(kosul))
    assert m, f"is kosulu bicimi {kosul!r}"
    ic, ek = m.group(1), False
    m2 = O2_EK.fullmatch(ic)
    if m2:
        ic, ek = m2.group(1), True
        assert "||" not in ic, f"O2 eki || ile birlikte {kosul!r} (GitHub onceligi: a || (b && ek); inceleme KARARLAR_242 DUSUK 3)"
    modlar = set()
    for t in ic.split("||"):
        mm = re.fullmatch(r"\s*inputs\.mod\s*==\s*'([a-z0-9_]+)'\s*", t)
        assert mm, f"is kosulu terimi {t.strip()!r} (yalniz inputs.mod == '...', || ve sonda && inputs.senaryo == '' && inputs.kusur == '')"
        modlar.add(mm.group(1))
    return modlar, ek


def is_modlari(kosul):
    return is_kosulu(kosul)[0]


def _metinler(x):
    """Adimin tum metin degerleri (run, env, with, ...; ic ice)."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield str(k)
            yield from _metinler(v)
    elif isinstance(x, list):
        for v in x:
            yield from _metinler(v)
    elif x is not None:
        yield str(x)


def dondurma_ozeti(metin, betikler=None):
    """siparis_v2 isinin TAMAMI (tum adimlar: girdi oncesi ve sonrasi, env, defaults, shell, with, if, needs ...) + workflow env / defaults /
    permissions / concurrency -> SHA256 (KARARLAR_227 kural 3, KARARLAR_20261204_232 genisletme). Is metnindeki her degisiklik FAIL:
    ozet guncellenmeli, yeniden inceleme gerekli (yeni ozet bilincli onay ister)."""
    import hashlib
    y = yaml.safe_load(metin)
    gir = ((y.get(True) or y.get("on") or {}).get("workflow_dispatch") or {}).get("inputs") or {}
    v = dict(is_=y["jobs"]["siparis_v2"], wf={k: y.get(k) for k in ("env", "defaults", "permissions", "concurrency")},
             on_is=y["jobs"].get(ON_IS),                                                       # 5 Ara R-84-2
             girdi={k: {a: b for a, b in (d or {}).items() if a != "description"} for k, d in gir.items()},   # 5 Ara R-78-2: varsayilanlar
             betik=betik_ozetleri(metin) if betikler is None else betikler)                   # 5 Ara R-78-1: cagrilan betikler
    return hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


BETIK_RE = re.compile(r"scripts/[A-Za-z0-9_./-]+\.(?:py|sh)")
BETIK_DIZIN = (KOK / "scripts" / "siparis_onizle", KOK / "scripts" / "siparis_onizle" / "halka_yama")
VERI_SABIT = ("data/pod/pod78_ids.csv",                                # gercek siparis yolunun okudugu ilan -> cift tablosu (ilan_cift)
              "data/pod/dijital78_ids.csv",                            # 9 Ara A1: dijital ilan -> cift (kesit_olcum.ilan_cifti ikinci tablo)
              "data/pod/sahte_senaryo.json", "data/pod/sahte_kusur.json",  # on denetim / sahte_ornek_girdi / kusur_uygula katalogu (inceleme DUSUK 4)
              "data/pod/etsy_varyasyon_adlari.json")                   # sahte_ornek_girdi Etsy adlari


def cagrilan_betikler(metin):
    """5 Ara R-78-1: siparis_v2 + on denetim islerinin run metinlerindeki scripts/... yollari; .py icin yerel import kapanisi (AST, fonksiyon
    icleri dahil; BETIK_DIZIN'de dosyasi olan modul), .sh icin ayni klasorde adi gecen .py / .sh / .sha256 dosyalari (bindir.sh kopyalari);
    + VERI_SABIT. Doner sirali goreli yol listesi. Yol yoksa AssertionError (fail-closed)."""
    y = yaml.safe_load(metin)
    isler = [y["jobs"]["siparis_v2"]] + ([y["jobs"][ON_IS]] if ON_IS in y["jobs"] else [])
    kuyruk = sorted({m for j in isler for x in j.get("steps", []) for m in BETIK_RE.findall(str(x.get("run", "")))})
    gor = set(VERI_SABIT)
    while kuyruk:
        g = kuyruk.pop()
        if g in gor:
            continue
        f = KOK / g
        assert f.is_file(), f"cagrilan betik yok: {g}"
        gor.add(g)
        if g.endswith(".py"):
            for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
                adlar = [a.name for a in n.names] if isinstance(n, ast.Import) else ([n.module] if isinstance(n, ast.ImportFrom) and n.module and not n.level else [])
                for ad in adlar:
                    for d in (f.parent,) + BETIK_DIZIN:
                        h = d / (ad.split(".")[0] + ".py")
                        if h.is_file():
                            kuyruk.append(str(h.relative_to(KOK)))
                            break
        elif g.endswith(".sh"):
            for ad in set(re.findall(r"[A-Za-z0-9_.-]+\.(?:sha256|sh|py)\b", f.read_text(encoding="utf-8"))):
                if (f.parent / ad).is_file():
                    kuyruk.append(str((f.parent / ad).relative_to(KOK)))
    for v_ in VERI_SABIT:
        assert (KOK / v_).is_file(), f"veri yok: {v_}"
    return sorted(gor)


def betik_ozetleri(metin):
    import hashlib
    return {g: hashlib.sha256((KOK / g).read_bytes()).hexdigest() for g in cagrilan_betikler(metin)}


def yasak_yazim_metin(metin):
    """Metinde runner ortam / cikti / yol dosyasi yazimi (R-78-1). Doner eslesen satir numaralari."""
    return [n for n, sat in enumerate(metin.splitlines(), 1) if YASAK_YAZIM.search(IZINLI_GITHUB_OKUMA.sub("", sat))]


def yasak_yazim(gyol):
    return yasak_yazim_metin((KOK / gyol).read_text(encoding="utf-8", errors="replace"))


def yml_kapi_betigi(metin):
    """siparis-yardimci.yml metni -> dict(sablon: ADIM run betigi (yalniz YOL_TASI), env: is env, adim_env, girdi: girdi varsayilanlari).
    Bicim bozuksa AssertionError."""
    y = yaml.safe_load(metin)
    assert not y.get("env") and not y.get("defaults"), "workflow env / defaults var"
    girdi = {k: str((v or {}).get("default", "")) for k, v in ((y.get(True) or y.get("on") or {}).get("workflow_dispatch") or {}).get("inputs", {}).items()}
    is_ = y["jobs"]["siparis_v2"]
    modlar, ek_v2 = is_kosulu(is_.get("if", ""))
    assert {"siparis_v2", "pw_ornek"} <= modlar and not ek_v2, f"is kosulu modlari {sorted(modlar)} / O2 eki {ek_v2}"
    assert is_.get("needs") == ON_IS, f"siparis_v2 needs {is_.get('needs')!r} (5 Ara R-84-2: tam {ON_IS!r} olmali)"
    for ad, j in y["jobs"].items():                                   # KARARLAR_232: siparis_v2 modlariyla calisan baska is yok (kosulsuz is de yok)
        if ad != "siparis_v2":
            assert "if" in j, f"is {ad!r} kosulsuz (her modda, siparis_v2 ile birlikte kosar)"
            if ad == ON_IS:                                            # 5 Ara R-84-1 / R-84-2: tek izinli ek is (tamami ozette)
                assert j.get("if") == is_.get("if"), f"is {ad!r} if siparis_v2 ile ayni degil"
                for k in ("continue-on-error", "needs", "strategy", "container", "services", "env", "defaults", "permissions"):
                    assert k not in j, f"is {ad!r} {k!r} ayari var"
                st = j.get("steps") or []
                assert st and "SIPARIS_IZI" in str(st[0].get("name")) and "uses" not in st[0] and "if" not in st[0] and "continue-on-error" not in st[0], \
                    f"is {ad!r}: ilk adim SIPARIS_IZI degil (R-84-1)"
                assert sorted(set(re.findall(r"secrets\.([A-Za-z0-9_]+)", json.dumps(j)))) == ["SIPARIS_IZ_ANAHTARI"], f"is {ad!r}: iz anahtari disinda sir (R-84-2)"
                assert "secrets." not in json.dumps(st[1:]), f"is {ad!r}: iz adimi disinda sir"
                for x in st:
                    for deger in _metinler(x):
                        assert not yasak_yazim_metin(deger), f"is {ad!r}: ortama yazim (on denetim ORTAMA YAZMAZ)"
                    assert "uses" not in x or x["uses"] == "actions/checkout@v4", f"is {ad!r}: izinsiz uses"
                    assert "continue-on-error" not in x and "if" not in x, f"is {ad!r}: adimda if / continue-on-error"
                continue
            if ad == "o2_girdi_kapisi":                                # KARARLAR_242: senaryo / kusur yanlis modda -> kosu FAIL; IS TAMAMI birebir sabit
                assert j == O2_KAPI_IS, f"is o2_girdi_kapisi {j!r} (birebir sabit olmali: if, runs-on, timeout, tek adim exit 1)"
                continue
            mj, ek = is_kosulu(j["if"])
            assert ek, f"is {ad!r}: O2 eki (&& inputs.senaryo == '' && inputs.kusur == '') yok: senaryo / kusur verilince atlanmali"
            ortak = mj & modlar
            assert not ortak, f"is {ad!r} siparis_v2 modlariyla da kosar: {sorted(ortak)}"
    kus = [x for x in is_["steps"] if "kusur_uygula.py" in str(x.get("run", ""))]   # KARARLAR_242 madde 1: gercek receipt'li yolda kusur adimi KOSMAZ
    assert len(kus) == 1 and kus[0].get("if") == O2_KUSUR_IF, f"kusur adimi {len(kus)} / if {[x.get('if') for x in kus]!r} (birebir {O2_KUSUR_IF!r})"
    for k in ("continue-on-error", "defaults", "container", "strategy"):
        assert k not in is_, f"is {k!r} ayari var"
    assert (is_.get("env") or {}) == {"HALKA_DUZELT": "1"}, f"is env {is_.get('env')!r} (yalniz HALKA_DUZELT: '1')"
    adimlar = is_["steps"]
    sira = [n for n, x in enumerate(adimlar) if x.get("name") == ADIM]
    assert len(sira) == 1, f"adim {ADIM!r} sayisi {len(sira)} (tam 1 olmali)"
    adim = adimlar[sira[0]]
    for k in ("shell", "if", "continue-on-error", "working-directory", "uses"):
        assert k not in adim, f"adim {k!r} ayari var (test GitHub varsayilani bash -e, kosulsuz, depo kokunde kosar)"
    env = adim.get("env") or {}
    for k, v in (("FMT", "${{ inputs.format }}"), ("RK", "${{ inputs.renk }}"), ("MOD", "${{ inputs.mod }}"), ("CO", "${{ inputs.tani }}"),
                 ("ID_", "${{ inputs.isim_duzen }}"), ("GH", "${{ inputs.hedef }}"), ("SIPARIS_IZ_ANAHTARI", "${{ secrets.SIPARIS_IZ_ANAHTARI }}"),
                 ("SEN", "${{ inputs.senaryo }}"), ("KUS", "${{ inputs.kusur }}")):   # SEN / KUS: O2, KARARLAR_20261204_242
        assert env.get(k) == v, f"adim env {k} = {env.get(k)!r} (beklenen {v!r})"
    assert set(env) == {"FMT", "RK", "MOD", "CO", "ID_", "GH", "SIPARIS_IZ_ANAHTARI", "SEN", "KUS"}, f"adim env anahtarlari {sorted(env)}"   # sahte_kisisel env'de YOK (5 Ara H1: olay dosyasindan, maskeli)
    for n, x in enumerate(adimlar):                                   # GITHUB_ENV yazma kapisi (KARARLAR_227 kural 2): metin aramasi, bicim fark etmez
        ad = x.get("name") or x.get("uses") or "?"
        if "uses" in x:
            assert x["uses"] in IZINLI_USES and n < sira[0], f"izinsiz ya da girdi adimindan sonra uses: {x['uses']!r}"
        if n == sira[0]:
            continue
        for deger in _metinler(x):
            for satir in deger.splitlines():
                if any(t_ in satir for t_ in ("GITHUB_ENV", "GITHUB_OUTPUT", "GITHUB_PATH", "BASH_ENV")):
                    assert satir.strip() in IZINLI_YAZIM, f"adim {ad!r}: izin listesinde olmayan GITHUB_ENV / GITHUB_OUTPUT satiri"
    r = adim["run"]
    for d in ('case "$FMT" in', 'case "${RK:-}" in', "TESLIM_TUR=", "RENK=", "CIFT=", "OLCU=", "scripts/siparis_onizle/siparis_v2_girdi.py /tmp/g/KISISEL.json"):
        assert r.count(d) == 1, f"{d!r} betikte {r.count(d)} kez (tam 1 olmali)"
    for e, y_ in YOL_TASI:
        r = r.replace(e, y_)
    assert "/tmp/" not in r, "betikte tasinmamis /tmp yolu var (YOL_TASI guncellenmeli)"
    envb = {"HALKA_DUZELT": "1", **{k: ifade_uygula(v, girdi, {}) for k, v in env.items()}}
    ifade_uygula(r, girdi, envb)                                       # taninmayan ifade burada AssertionError
    return dict(sablon=r if r.endswith("\n") else r + "\n", girdi=girdi, adim_env=env)


def _sahte_ortam():
    """Sahte ag araclari + sahte rclone + sitecustomize; is parcaciklari baslamadan TEK kez kurulur (kapi_hazirla)."""
    d = _TD / "sahte"
    if not (d / "rclone").exists():
        d.mkdir(exist_ok=True)
        for a in SAHTE_ARAC:
            (d / a).write_text(f'#!/bin/sh\necho "{a}" >> "{_TD}/ag_cagri"\nexit 97\n', encoding="utf-8")
            (d / a).chmod(0o755)
        (d / "sitecustomize.py").write_text(                          # alt surec python'unda ag kapali (inceleme 2. tur DUSUK 7)
            "import socket\n"
            "def _k(ad):\n"
            "    def _y(*a, **k):\n"
            f"        open({str(_TD / 'ag_cagri')!r}, 'a').write(ad + '\\n')\n"
            "        raise OSError('ag yok (test)')\n"
            "    return _y\n"
            "socket.socket.connect = _k('py_connect'); socket.socket.connect_ex = _k('py_connect_ex')\n"
            "socket.create_connection = _k('py_create_connection'); socket.getaddrinfo = _k('py_getaddrinfo')\n"
            "socket.gethostbyname = _k('py_gethostbyname')\n", encoding="utf-8")
        # rclone lsf --dirs-only: her klasor "AD/" satiri (rclone belgesi); copy SRC DST --include KISISEL.json: DST/KISISEL.json.
        # lsf SAHTE_OKUMA (birden cok OKUMA) verir; copy yalniz en yeni (O4_OKUMA) klasorde calisir, baska her cagri cikis 3.
        (d / "rclone").write_text(
            '#!/bin/sh\n'
            'case "$1" in\n'
            '  lsf) [ "$2" = "gdrive:ASTROLOVE/SIPARIS/$O4_RECEIPT" ] && [ "$3" = "--dirs-only" ] || exit 3; [ -z "$O4_LSF" ] || printf "%s\\n" "$O4_LSF";;\n'
            '  copy) [ "$2" = "gdrive:ASTROLOVE/SIPARIS/$O4_RECEIPT/$O4_OKUMA" ] && [ "$3" = "$O4_TG" ] && [ "$5" = "KISISEL.json" ] || exit 3\n'
            '        [ "$O4_KOPYA" = 1 ] && cp "$O4_KISISEL" "$3/KISISEL.json" || true;;\n'
            f'  *) echo rclone_baska >> "{_TD}/ag_cagri"; exit 97;;\n'
            'esac\n', encoding="utf-8")
        (d / "rclone").chmod(0o755)
    return d


def ag_cagrisi():
    f = _TD / "ag_cagri"
    return f.read_text(encoding="utf-8").split() if f.exists() else []


def _kisisel(ist, lid):
    """Sahte siparis okumasi (KISISEL.json bicimi; siparis_kisisel.py formatted_name): isimler TESTA / TESTB, No Names'te bos."""
    F, C, S, cift, alanlar = ist[:5]
    dolu = F != NONAME
    sol = KO.isim_alanlari(*sorted(cift.split("_")))[0]
    var = [dict(ad=a, deger=(("Test message one" if a == "Your message" else ("TESTA" if a == sol else "TESTB")) if dolu else "")) for a in alanlar]
    var += [dict(ad="Color", deger=C), dict(ad="Size", deger=S), dict(ad="Format", deger=F)]
    return {"receipt_id": int(SAHTE_RECEIPT), "kalemler": [{"listing_id": int(lid), "sku": "SAHTE", "adet": 1, "varyasyon": var}]}   # adet: O3 C


BOZUK = {                                                              # bilinen KOTU girdi (KARARLAR_227 kural 1): ad -> aciklama
    "hedef": "dispatch hedef dolu", "receipt_harf": "receipt rakam degil", "tani_kucuk": "tani kucuk harf", "tani_olcusuz": "tani olcusuz",
    "okuma_yok": "siparisin OKUMA klasoru yok", "kisisel_yok": "KISISEL.json kopyalanmadi", "kisisel_bos": "KISISEL.json bos",
    "receipt_id": "KISISEL receipt_id dispatch'ten farkli", "k_format": "KISISEL Format dispatch'ten farkli",
    "k_renk": "KISISEL Color dispatch'ten farkli", "k_olcu": "KISISEL Size dispatch'ten farkli", "k_cift": "KISISEL ilani baska cift",
    "adet_yok": "KISISEL kaleminde adet yok (O3 oncesi okuma)", "adet_2": "adet 2", "kalem_2": "iki kalem", "bilinmeyen_alan": "Personalized'da bilinmeyen alan",
    "o2_kusur": "kusur girdisi dolu (A2; O2)", "o2_senaryo": "senaryo girdisi dolu (C03; O2)",
    "bos_mesaj": "Your message bos (5 Ara, Merkez PR #88 ORTA 1)", "bos_isim": "ilk isim alani bos (5 Ara, Merkez PR #88 ORTA 1)"}


def _bash(b, ist, lid, ciftler=None):
    """b = yml_kapi_betigi(...); ist = (Format, Color, Size, cift, alanlar, mod, receipt_verili, isim_duzen, bozuk, k_deger, sir)
    -> (kabul, GITHUB_ENV ciktilari). ${{ }} ifadeleri GitHub gibi kosudan ONCE metne yazilir (sahte baglam: bu kosunun girdileri; sir dolu ya da bos)."""
    F, C, S, cift, alanlar, mod, rcp, id_, bozuk, kdeg, sir = ist
    assert bozuk in BOZUK or not bozuk, bozuk
    rd = Path(tempfile.mkdtemp(dir=_TD))
    tani = {"tani_kucuk": f"{cift.lower()}:{KO.olcu_oku(S)}", "tani_olcusuz": cift}.get(bozuk, f"{cift}:{KO.olcu_oku(S)}")
    girdi = {**b["girdi"], "mod": mod, "format": F, "renk": renk_kodu(C), "tani": tani, "isim_duzen": id_,
             "hedef": "sahte-klasor" if bozuk == "hedef" else "", "receipt": ("90000a0001" if bozuk == "receipt_harf" else SAHTE_RECEIPT) if rcp else "",
             "kusur": "A2" if bozuk == "o2_kusur" else "", "senaryo": "C03" if bozuk == "o2_senaryo" else ""}
    sv = SAHTE_SIR if sir else ""
    adim_env = {k: ifade_uygula(v, girdi, {}, sv) for k, v in b["adim_env"].items()}
    (rd / "betik.sh").write_text(ifade_uygula(b["sablon"], girdi, {"HALKA_DUZELT": "1", **adim_env}, sv), encoding="utf-8")
    k = _kisisel(ist, lid)
    v = {x["ad"]: x for x in k["kalemler"][0]["varyasyon"]}
    if bozuk == "receipt_id":
        k["receipt_id"] += 1
    elif bozuk in ("k_format", "k_renk", "k_olcu"):
        v[{"k_format": "Format", "k_renk": "Color", "k_olcu": "Size"}[bozuk]]["deger"] = kdeg
    elif bozuk == "k_cift":
        k["kalemler"][0]["listing_id"] = int(kdeg)
    elif bozuk == "adet_yok":
        del k["kalemler"][0]["adet"]
    elif bozuk == "adet_2":
        k["kalemler"][0]["adet"] = 2
    elif bozuk == "kalem_2":
        k["kalemler"].append(json.loads(json.dumps(k["kalemler"][0])))
    elif bozuk in ("bos_mesaj", "bos_isim"):
        hedef = "Your message" if bozuk == "bos_mesaj" else KO.isim_alanlari(*sorted(cift.split("_")))[0]
        for x in k["kalemler"][0]["varyasyon"]:
            if x["ad"] == hedef:
                x["deger"] = ""
    elif bozuk == "bilinmeyen_alan":
        k["kalemler"][0]["varyasyon"].append(dict(ad="Gift note", deger="Test note"))
    (rd / "K.json").write_text("" if bozuk == "kisisel_bos" else json.dumps(k), encoding="utf-8")
    (rd / "olay.json").write_text(json.dumps({"inputs": {"receipt": girdi["receipt"]}}), encoding="utf-8")
    (rd / "env").write_text("", encoding="utf-8")
    d = _TD / "sahte"
    env = dict(PATH=f"{d}:{os.environ.get('PATH', '/usr/bin:/bin')}", PYTHONPATH=str(d), HOME=str(rd), LANG="C.UTF-8", HALKA_DUZELT="1",
               **adim_env, GITHUB_EVENT_PATH=str(rd / "olay.json"), GITHUB_ENV=str(rd / "env"),
               O4_TG=str(rd / "g"), O4_PY=sys.executable, O4_RECEIPT=girdi["receipt"], O4_KISISEL=str(rd / "K.json"),
               O4_LSF="" if bozuk == "okuma_yok" else SAHTE_OKUMA, O4_OKUMA="OKUMA_10/", O4_KOPYA="0" if bozuk == "kisisel_yok" else "1")
    r = subprocess.run(["bash", "--noprofile", "--norc", "-e", str(rd / "betik.sh")], env=env, cwd=str(KOK), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=120)
    try:
        ge = github_env_oku((rd / "env").read_bytes().decode("utf-8"))   # bayt: metin kipi \r cevirir
    except AssertionError:
        ge = None                                                      # bozuk GITHUB_ENV: GitHub adimi FAIL eder
    shutil.rmtree(rd, ignore_errors=True)
    ok = r.returncode == 0 and ge is not None
    return (ok, ge if ok else {})


def kapi_hazirla(metin, istekler, ciftler):
    """istekler: {ist} -> _KAPI[(metin, ist)] = (kabul, ciktilar) (bash; paralel, onbellekli)."""
    if metin not in _BETIK:
        _BETIK[metin] = yml_kapi_betigi(metin)
    _sahte_ortam()
    yeni = sorted({x for x in istekler if (metin, x) not in _KAPI})
    with ThreadPoolExecutor(max_workers=8) as ex:
        for x, r in zip(yeni, ex.map(lambda x: _bash(_BETIK[metin], x, ciftler.get(x[3], "1")), yeni)):
            _KAPI[(metin, x)] = r


def kapi(metin, ist, ciftler):
    if (metin, ist) not in _KAPI:
        kapi_hazirla(metin, {ist}, ciftler)
    return _KAPI[(metin, ist)]


def kart_formatlari():
    """C1_SATIR'in format basliklari ("14 Sizes" haric; satir WA.BOYLAR icerdigi icin literal_eval degil, yalniz ilk ogeler)."""
    for n in ast.parse((KOK / "scripts" / "kart_standart" / "kartlar.py").read_text(encoding="utf-8")).body:
        if isinstance(n, ast.Assign) and any(isinstance(h, ast.Name) and h.id == "C1_SATIR" for h in n.targets):
            return [e.elts[0].value for e in n.value.elts if isinstance(e.elts[0], ast.Constant) and "Sizes" not in e.elts[0].value]
    raise AssertionError("kartlar.C1_SATIR yok")


def kabul_listeleri():
    yd = sabitler(KOK / "scripts" / "etsy" / "yd_yapi_kuru.py", "DIJITAL", "BASKI")
    giris = KOK / ".github" / "workflows" / "siparis-giris.yml"
    return dict(
        yml=YML.read_text(encoding="utf-8"),                            # karar bash kosusundan (kapi); metin yalniz betik kaynagi
        renk=set(G.RENKLER) | yml_renk_secenek(giris),                 # matris.py uyumu
        renk_eski=yml_renk_secenek(giris), olcu_eski=yml_renk_secenek(giris, "olcu"),
        ciftler={r["cift"].strip().upper(): r["listing_id"].strip() for r in csv.DictReader(open(KOK / "data" / "pod" / "pod78_ids.csv", encoding="utf-8"))},
        olcu=set(KO.PX),
        kupa_soru=re.compile(sabitler(KOK / "scripts" / "prodigi" / "kisisel_siparis.py", "SORU_RE")["SORU_RE"], re.I),
        yd_format={yd["DIJITAL"], yd["BASKI"]},
        kart=kart_formatlari())


YML_MUTASYON = (                                                       # (ad, yml'de tam 1 kez gecen metin, yerine, beklenen fark)
    ("MB satiri reddeder", 'MIDNIGHT_BLUE) ;;', 'MIDNIGHT_BLUE) echo "::error::m"; exit 1;;', "yml kapisi reddeder"),
    ("PW || -> &&", '[ "$TT" = "baski" ] || {', '[ "$TT" = "baski" ] && {', "yml kapisi reddeder"),   # 5 Ara R-79-1: PW dijitali siparis_v2_girdi de reddeder; PW baski reddi yakalar
    ("Personalized Print dijitale", 'Print|"Personalized Print"|"Printed, Your Names") TT=baski;; "Digital File"|',
     'Print|"Printed, Your Names") TT=baski;; "Personalized Print"|"Digital File"|', "TESLIM_TUR 'dijital' != karar 'baski'"),
    ("Personalized Digital format case'te yok", '|"Personalized Digital"|"Digital, Your Names") TT=dijital', '|"Digital, Your Names") TT=dijital', "yml kapisi reddeder"),
    # 5 Ara (KARARLAR_20261205_21) yeni format adlari
    ("Printed, Your Names dijitale", 'Print|"Personalized Print"|"Printed, Your Names") TT=baski;; "Digital File"|',
     'Print|"Personalized Print") TT=baski;; "Printed, Your Names"|"Digital File"|', "TESLIM_TUR 'dijital' != karar 'baski'"),
    ("Digital, Your Names case'te yok", '|"Personalized Digital"|"Digital, Your Names") TT=dijital', '|"Personalized Digital") TT=dijital', "yml kapisi reddeder"),
    ("adim env FMT eslemesi", 'CO: "${{ inputs.tani }}", FMT: "${{ inputs.format }}"', 'CO: "${{ inputs.tani }}", FMT: "${{ inputs.renk }}"', "yml kapi betigi okunamadi"),
    # O4 inceleme 1. tur (N1b, N4, N11, N3, N2b, N6, N5, N8, N9): kesimden sonraki satirlar ve ciktilar
    ("case sonrasi dijitalde RK=PURE_WHITE", '          echo "ISIM_DUZEN=${ID_:-}"',
     '          if [ "$TT" = dijital ]; then RK=PURE_WHITE; fi\n          echo "ISIM_DUZEN=${ID_:-}"', "yml kapisi reddeder"),
    ("RENK ciktisi sabit", 'echo "RENK=$RK"', 'echo "RENK=PURE_WHITE"', "yml cikti RENK"),
    ("CO deseni kisa burc adi", '[[ "$CO" =~ ^[A-Z]+_[A-Z]+:[0-9A]+x?[0-9]*$ ]] || { echo "::error::tani',
     '[[ "$CO" =~ ^[A-Z]{1,8}_[A-Z]{1,8}:[0-9A]+x?[0-9]*$ ]] || { echo "::error::tani', "SAGITTARIUS"),
    ("girdi sonrasi MB dijital ret", '          echo "ISIM_DUZEN=${ID_:-}"',
     '          if [ "$RK" = MIDNIGHT_BLUE ] && [ "$TT" = dijital ]; then exit 1; fi\n          echo "ISIM_DUZEN=${ID_:-}"', "yml kapisi reddeder"),
    ("FMT ezme Personalized Print -> Print", '          echo "ISIM_DUZEN=${ID_:-}"',
     '          if [ "$FMT" = "Personalized Print" ]; then FMT=Print; fi\n          echo "ISIM_DUZEN=${ID_:-}"', "yml cikti FMT"),
    ("siparis_v2_girdi arguman sirasi RK <-> FMT", '"$RK" "$FMT" /tmp/g/istek.json', '"$FMT" "$RK" /tmp/g/istek.json', "yml kapisi reddeder"),
    ("adima continue-on-error", '      - name: Girdi (KISISEL.json) + maske\n', '      - name: Girdi (KISISEL.json) + maske\n        continue-on-error: true\n',
     "yml kapi betigi okunamadi"),
    ("isim_duzen A / B kisiti yok", '[ "$FMT" = "Digital, No Names" ] || { echo "::error::isim_duzen A / B yalniz Digital, No Names"; exit 1; }', 'true',
     "isim_duzen A, Personalized Print"),
    # O4 inceleme 2. tur (YUKSEK 1-2, ORTA 3, DUSUK 5)
    ("${{ }} ile Personalized Print dijitale", '          echo "ISIM_DUZEN=${ID_:-}"',
     '          case \'${{ inputs.format }}\' in "Personalized Print") TT=dijital;; esac\n          echo "ISIM_DUZEN=${ID_:-}"', "TESLIM_TUR 'dijital'"),
    ("taninmayan ifade", '          echo "ISIM_DUZEN=${ID_:-}"', '          X=\'${{ github.event.inputs.format }}\'\n          echo "ISIM_DUZEN=${ID_:-}"',
     "yml kapi betigi okunamadi"),
    ("heredoc ile RENK ezme (son yazim)", 'echo "RENK=$RK" >> "$GITHUB_ENV"',
     'echo "RENK=$RK" >> "$GITHUB_ENV"; [ "$TT" = baski ] || printf \'RENK<<E\\nPURE_WHITE\\nE\\n\' >> "$GITHUB_ENV"', "yml cikti RENK"),
    ("sonraki adim TESLIM_TUR ezme", 'echo "TUM_RC=$TR" >> "$GITHUB_ENV"',   # 6 Ara: Kapilar TUM_RC satiri (KARARLAR_20261206_93)
     'echo "TUM_RC=$TR" >> "$GITHUB_ENV"; echo "TESLIM_TUR=dijital" >> "$GITHUB_ENV"', "yml kapi betigi okunamadi"),
    ("is kosulu && false", "if: ${{ inputs.mod == 'siparis_v2' || inputs.mod == 'pw_ornek' || inputs.mod == 'sahte_ornek' }}\n    runs-on: ubuntu-latest\n    timeout-minutes: 60",
     "if: ${{ false && inputs.mod == 'siparis_v2' || inputs.mod == 'pw_ornek' || inputs.mod == 'sahte_ornek' }}\n    runs-on: ubuntu-latest\n    timeout-minutes: 60",
     "yml kapi betigi okunamadi"),   # 5 Ara: if satiri on denetim isinde de var; desen siparis_v2 isine ozgu (timeout 60)
    # 5 Ara (Siparis-Hatti-Kusursuz) R-84-1 / R-84-2: on denetim isi
    ("siparis_v2 needs silindi", "    needs: siparis_v2_on_denetim ", "    # needs silindi ", "yml kapi betigi okunamadi"),
    ("on denetim isine Drive sirri", "        env: {SIPARIS_IZ_ANAHTARI: \"${{ secrets.SIPARIS_IZ_ANAHTARI }}\"}\n",
     "        env: {SIPARIS_IZ_ANAHTARI: \"${{ secrets.SIPARIS_IZ_ANAHTARI }}\", R: \"${{ secrets.RCLONE_CONF_B64 }}\"}\n", "yml kapi betigi okunamadi"),
    ("on denetim ilk adimi checkout (iz sonra)", "    steps:\n      - name: SIPARIS_IZI (ilk adim; checkout ve denetimden ONCE)\n",
     "    steps:\n      - uses: actions/checkout@v4\n      - name: SIPARIS_IZI (ilk adim; checkout ve denetimden ONCE)\n", "yml kapi betigi okunamadi"),
    ("on denetim GITHUB_ENV yazar", "          RC_=\"$RC_\" SK=\"$SK_\" python3 scripts/siparis_onizle/siparis_v2_on_denetim.py\n",
     "          RC_=\"$RC_\" SK=\"$SK_\" python3 scripts/siparis_onizle/siparis_v2_on_denetim.py; echo TESLIM_TUR=dijital >> \"$GITHUB_ENV\"\n", "yml kapi betigi okunamadi"),
    ("on denetim if gevsetildi", "    if: ${{ inputs.mod == 'siparis_v2' || inputs.mod == 'pw_ornek' || inputs.mod == 'sahte_ornek' }}\n    runs-on: ubuntu-latest\n    timeout-minutes: 10",
     "    if: ${{ inputs.mod == 'siparis_v2' || inputs.mod == 'sahte_ornek' }}\n    runs-on: ubuntu-latest\n    timeout-minutes: 10", "yml kapi betigi okunamadi"),
    ("adima working-directory", '      - name: Girdi (KISISEL.json) + maske\n', '      - name: Girdi (KISISEL.json) + maske\n        working-directory: scripts\n',
     "yml kapi betigi okunamadi"),
    # KARARLAR_20261204_227 (tur 3 YUKSEK 1-2, ORTA 3-4)
    ("receipt_id kontrolu yok", '[ "$(jq -r \'.receipt_id // empty\' /tmp/g/KISISEL.json)" = "$RC_" ] ||', 'true ||', "KISISEL receipt_id farkli"),
    ("hedef kontrolu yok", '[ -z "$GH" ] ||', 'true ||', "hedef dolu"),
    ("siparis_v2_girdi'ye KISISEL Format", '/tmp/vo/bin/python scripts/siparis_onizle/siparis_v2_girdi.py /tmp/g/KISISEL.json',
     'KF=$(jq -r \'.kalemler[0].varyasyon[] | select(.ad=="Format") | .deger\' /tmp/g/KISISEL.json); FMT0=$FMT; FMT=$KF\n'
     '          /tmp/vo/bin/python scripts/siparis_onizle/siparis_v2_girdi.py /tmp/g/KISISEL.json', "dispatch Print, Etsy Digital File"),
    ("sonraki adim heredoc ile TESLIM_TUR", '      - name: Kaynak + motor ortami (siparis-giris yeni isi ile ayni)\n        run: |\n          set -euo pipefail\n',
     '      - name: Kaynak + motor ortami (siparis-giris yeni isi ile ayni)\n        run: |\n          set -euo pipefail\n'
     '          cat >> "$GITHUB_ENV" <<EOF\n          TESLIM_TUR=dijital\n          EOF\n', "yml kapi betigi okunamadi"),
    ("RENK sonuna \\r", 'echo "RENK=$RK" >> "$GITHUB_ENV"', 'echo "RENK=$RK"$\'\\r\' >> "$GITHUB_ENV"', "yml kapisi reddeder"),
    ("dijitalde bos heredoc siniri", 'echo "RENK=$RK" >> "$GITHUB_ENV"', 'echo "RENK=$RK" >> "$GITHUB_ENV"; [ "$TT" = baski ] || echo "X<<" >> "$GITHUB_ENV"',
     "yml kapisi reddeder"),
    ("sir doluyken dijital ret", '          echo "ISIM_DUZEN=${ID_:-}"',
     '          if [ -n "${SIPARIS_IZ_ANAHTARI:-}" ] && [ "$TT" = dijital ]; then exit 1; fi\n          echo "ISIM_DUZEN=${ID_:-}"', "yml kapisi reddeder"),
    ("en yeni yerine ilk OKUMA", 'sort -V | tail -1', 'sort -V | head -1', "yml kapisi reddeder"),
    ("adet bayragi kaldirildi", 'AZ=(--adet-zorunlu)', 'AZ=()', "adet alani yok"),
    # KARARLAR_20261204_232: siparis_v2 modlariyla kosan baska is / kosulsuz is
    ("ayni modla yeni is", '  siparis_v2:\n', "  ek_is:\n    if: ${{ inputs.mod == 'siparis_v2' }}\n    runs-on: ubuntu-latest\n    steps:\n"
     "      - run: echo x\n  siparis_v2:\n", "yml kapi betigi okunamadi"),
    ("kosulsuz yeni is", '  siparis_v2:\n', "  ek_is:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo x\n  siparis_v2:\n", "yml kapi betigi okunamadi"),
    ("pw_ornek PURE_WHITE sarti yok", '[ "${RK:-}" = "PURE_WHITE" ] || { echo "::error::pw_ornek yalniz PURE_WHITE"; exit 1; }', 'true', "pw_ornek MB"),
    # KARARLAR_20261204_242 madde 3: O2 (senaryo / kusur) mutasyonlari
    ("O2 ret silindi (a)", '            [ "${MOD:-}" = "sahte_ornek" ] && [ -z "$RC_" ] || { echo "::error::senaryo / kusur yalniz mod=sahte_ornek ve receipt bos"; exit 1; }\n',
     '', "O2 siparis_v2 + kusur dolu"),
    ("O2 kusur adimi if gevsetildi (b)", "if: ${{ env.KUSUR != '' && inputs.mod == 'sahte_ornek' }}", "if: ${{ env.KUSUR != '' }}", "yml kapi betigi okunamadi"),
    ("O2 baska isin if'inden senaryo eki silindi (c)", "if: ${{ inputs.mod == 'kosu_sil' && inputs.senaryo == '' && inputs.kusur == '' }}",
     "if: ${{ inputs.mod == 'kosu_sil' && inputs.kusur == '' }}", "yml kapi betigi okunamadi"),
    ("O2 baska isin if'inden ek tumden silindi", "if: ${{ inputs.mod == 'kosu_sil' && inputs.senaryo == '' && inputs.kusur == '' }}",
     "if: ${{ inputs.mod == 'kosu_sil' }}", "yml kapi betigi okunamadi"),
    ("O2 ek || ile", "if: ${{ inputs.mod == 'kosu_sil' && inputs.senaryo == '' && inputs.kusur == '' }}",
     "if: ${{ inputs.mod == 'kosu_sil' || inputs.senaryo == '' && inputs.kusur == '' }}", "yml kapi betigi okunamadi"),
    ("O2 ek ile || (oncelik)", "if: ${{ inputs.mod == 'kosu_sil' && inputs.senaryo == '' && inputs.kusur == '' }}",
     "if: ${{ inputs.mod == 'kosu_sil' || inputs.mod == 'gizli_kontrol' && inputs.senaryo == '' && inputs.kusur == '' }}", "yml kapi betigi okunamadi"),
    ("O2 o2_girdi_kapisi continue-on-error", "    timeout-minutes: 5\n    steps:\n      - name: senaryo / kusur yanlis modda\n",
     "    timeout-minutes: 5\n    continue-on-error: true\n    steps:\n      - name: senaryo / kusur yanlis modda\n", "yml kapi betigi okunamadi"),
    ("O2 o2_girdi_kapisi siparis_v2'de de kosar", "&& inputs.mod != 'siparis_v2' && inputs.mod != 'pw_ornek'", "&& inputs.mod != 'pw_ornek'",
     "yml kapi betigi okunamadi"),
)
V2_KARAR = {"MIDNIGHT_BLUE": "hepsi", "PURE_WHITE": "baski"}         # Serdar 4 Ara Secenek A (SIPARIS_DERSLER test kapisi "Yol ve renk")
SIPARIS_AD = {"Format": "Format", "Primary color": "Color", "Color": "Color", "Size": "Size"}   # envanter adi -> siparis okumasi adi (VARSAYIM)
BASKI = {"Print", "Personalized Print", "Printed, Your Names"}       # 5 Ara KARARLAR_20261205_21: "Printed, Your Names" = Personalized Print (beklenen deger, koddan bagimsiz)
NONAME = "Digital, No Names"


def poster_alan_okunur(ad):
    """(matris.py uyumu) "Name under <Burc>", "Left name" / "Right name" ya da "Your message"."""
    if ad == "Your message" or ad in KO.LR_ALANLAR:
        return True
    return ad.startswith("Name under ") and ad[len("Name under "):].strip().upper() in BURCLAR


def renk_kodu(C):
    return C.strip().upper().replace(" ", "_")


def v2_olmali(F, C):
    """KARAR (Serdar 4 Ara Secenek A): beklenen deger; yml'nin ne yaptigi bash kosusundan (kapi) okunur."""
    r = V2_KARAR.get(renk_kodu(C))
    return r == "hepsi" or (r == "baski" and F in BASKI)


def tt_karar(F):
    return "baski" if F in BASKI else "dijital"


def tt_kod(F):
    """kesit_olcum (uretim / kesit kodu) siniflamasi; bash TESLIM_TUR ile ayni olmali."""
    return "baski" if F in KO.BASKI_FORMATLAR else ("dijital" if F in KO.DIJITAL_FORMATLAR else None)


def hat_alanlari(cift):
    """Hattin okudugu alan adlari (kesit_olcum.isim_alanlari + "Your message")."""
    return tuple(sorted((*KO.isim_alanlari(*sorted(cift.split("_"))), "Your message")))


def ist_kur(F, C, S, cift, alanlar, mod="siparis_v2", rcp=True, id_="", bozuk="", kdeg="", sir=False):
    return (F, C, S, cift, tuple(sorted(alanlar)), mod, rcp, id_, bozuk, kdeg, sir)


def kapi_farki(metin, ist, ciftler, beklenen_kabul):
    """bash kapisi (kabul, GITHUB_ENV ciktilari) karar tablosuyla ayni mi; fark metni ya da None."""
    F, C, S, cift = ist[:4]
    ok, ge = kapi(metin, ist, ciftler)
    o = KO.olcu_oku(S)
    if beklenen_kabul and not ok:
        return f"siparis_v2 yml kapisi reddeder: {(F, C, o, cift)!r}"
    if ok and not beklenen_kabul:
        return f"siparis_v2 yml kapisi karar disi kabul eder: {(F, C, o, cift, ist[5], ist[7])!r}"
    if ok:
        tt = ge.get("TESLIM_TUR")
        if tt != tt_karar(F):
            return f"yml TESLIM_TUR {tt!r} != karar {tt_karar(F)!r}: {(F, C, o)!r}"
        if tt != tt_kod(F):
            return f"yml TESLIM_TUR {tt!r} != kesit_olcum {tt_kod(F)!r}: {(F, C, o)!r}"
        bek = dict(FMT=F, RENK=renk_kodu(C), CIFT=cift, OLCU=o, ISIM_DUZEN=ist[7])
        for k in CIKTI[1:]:
            if ge.get(k) != bek[k]:
                return f"yml cikti {k} {ge.get(k)!r} != {bek[k]!r}: {(F, C, o, cift)!r}"
    return None


HIZLI_CIFT = ("CANCER_LEO", "LEO_LEO", "SAGITTARIUS")                 # hizli mod cift alt kumesi (ref, ayni burclu, en uzun burc adi)


def kotu_girdiler(p, CF):
    """Bilinen KOTU girdiler (KARARLAR_20261204_227 kural 1): yml'deki her ret kurali icin; hepsi RET beklenir. (ad, ist)."""
    ca = p.get("cift_alanlar") or {}
    ref = "CANCER_LEO"
    ral = ca.get(ref) or hat_alanlari(ref)
    S8 = next((S for _, _, S in p.get("uclu") or [] if KO.olcu_oku(S) == "8x10"), "8×10″ (20×25cm)")
    S11 = next((S for _, _, S in p.get("uclu") or [] if KO.olcu_oku(S) == "11x14"), "11×14″ (28×36cm)")
    diger = next(c for c in sorted(CF) if c != ref and len(set(c.split("_"))) == 2)   # farkli burclu baska cift
    ayni = next(c for c in sorted(CF) if len(set(c.split("_"))) == 1)                    # ayni burclu cift (Left / Right)
    PP, PD, MB, PW = "Personalized Print", "Personalized Digital", "Midnight Blue", "Pure White"
    k = lambda F, C, **kw: ist_kur(F, C, S8, ref, ral, **kw)
    return [("hedef dolu", k(PP, MB, bozuk="hedef")),
            ("siparis_v2 receipt bos", k(PP, MB, rcp=False)),
            ("receipt rakam degil", k(PP, MB, bozuk="receipt_harf")),
            ("tani kucuk harf", k(PP, MB, bozuk="tani_kucuk")),
            ("tani olcusuz", k(PP, MB, bozuk="tani_olcusuz")),
            ("bilinmeyen mod", k(PP, MB, mod="halka_ornek")),
            ("pw_ornek receipt verili", k(PP, PW, mod="pw_ornek")),
            ("pw_ornek MB", k(PP, MB, mod="pw_ornek", rcp=False)),
            ("sahte_ornek receipt verili (#79)", k(PP, MB, mod="sahte_ornek")),
            ("sahte_ornek PW dijital (#79)", k(PD, PW, mod="sahte_ornek", rcp=False)),
            ("bilinmeyen format", k("Personalized Gold", MB)),
            ("bilinmeyen renk", k(PP, "Neon Pink")),
            ("PW dijital", k(PD, PW)),
            ("isim_duzen A, Personalized Print", k(PP, MB, id_="A")),
            ("isim_duzen X, No Names", k(NONAME, MB, id_="X")),
            ("OKUMA klasoru yok", k(PP, MB, bozuk="okuma_yok")),
            ("KISISEL.json kopyalanmadi", k(PP, MB, bozuk="kisisel_yok")),
            ("KISISEL.json bos", k(PP, MB, bozuk="kisisel_bos")),
            ("KISISEL receipt_id farkli", k(PP, MB, bozuk="receipt_id")),
            ("dispatch Print, Etsy Digital File", k("Print", MB, bozuk="k_format", kdeg="Digital File")),
            ("dispatch Personalized Print, Etsy Personalized Digital", k(PP, MB, bozuk="k_format", kdeg=PD)),
            ("dispatch Personalized Digital, Etsy Personalized Print", k(PD, MB, bozuk="k_format", kdeg=PP)),
            ("dispatch Printed, Your Names, Etsy Personalized Print (esdeger ad da DUR)", k("Printed, Your Names", MB, bozuk="k_format", kdeg=PP)),   # 5 Ara
            ("dispatch Digital, Your Names, Etsy Personalized Digital (esdeger ad da DUR)", k("Digital, Your Names", MB, bozuk="k_format", kdeg=PD)),
            ("bilinmeyen format Printed, No Names", k("Printed, No Names", MB)),
            ("Printed, Your Names bos mesaj", k("Printed, Your Names", MB, bozuk="bos_mesaj")), ("Printed, Your Names bos isim", k("Printed, Your Names", MB, bozuk="bos_isim")),
            ("Digital, Your Names bos mesaj", k("Digital, Your Names", MB, bozuk="bos_mesaj")), ("Digital, Your Names bos isim", k("Digital, Your Names", MB, bozuk="bos_isim")),
            ("dispatch MB, Etsy Pure White", k(PP, MB, bozuk="k_renk", kdeg=PW)),
            ("dispatch PW, Etsy Midnight Blue", k(PP, PW, bozuk="k_renk", kdeg=MB)),
            ("dispatch 8x10, Etsy 11x14", k(PP, MB, bozuk="k_olcu", kdeg=S11)),
            (f"ilan baska cift ({diger}, kendi alan adlariyla)",
             ist_kur(PP, MB, S8, ref, ca.get(diger) or hat_alanlari(diger), bozuk="k_cift", kdeg=CF[diger])),
            ("adet alani yok (siparis_v2, O3 C)", k(PP, MB, bozuk="adet_yok")),
            ("adet 2 (O3 C)", k(PP, MB, bozuk="adet_2")),
            ("iki kalem (O3 C)", k(PP, MB, bozuk="kalem_2")),
            ("Personalized'da bilinmeyen alan (O3 D)", k(PP, MB, bozuk="bilinmeyen_alan")),
            (f"ilan ayni burclu cift ({ayni}, Left / Right)", ist_kur(PP, MB, S8, ref, ca.get(ayni) or hat_alanlari(ayni), bozuk="k_cift", kdeg=CF[ayni])),
            # KARARLAR_20261204_242 madde 2: gercek siparis kusur / senaryo kipine giremez (Drive okumasindan ONCE ret)
            ("O2 siparis_v2 + kusur dolu", k(PP, MB, bozuk="o2_kusur")),
            ("O2 siparis_v2 + senaryo dolu", k(PP, MB, bozuk="o2_senaryo")),
            ("O2 receipt + kusur dolu (sahte_ornek; ZAYIF: eski sahte_ornek receipt kurali da reddeder)", k(PP, MB, mod="sahte_ornek", bozuk="o2_kusur")),
            ("O2 pw_ornek + kusur dolu", k(PP, PW, mod="pw_ornek", rcp=False, bozuk="o2_kusur")),
            # 5 Ara (Siparis-Hatti-Kusursuz): R-O4-1 farkli burclu ciftte ilan no (alan adlari dispatch ciftinin; yalniz ilan_cift reddedebilir)
            (f"R-O4-1 ilan baska farkli burclu cift ({diger}), alan adlari {ref}", k(PP, MB, bozuk="k_cift", kdeg=CF[diger])),
            (f"R-O4-1 ilan ayni burclu cift ({ayni}), alan adlari {ref}", k(PP, MB, bozuk="k_cift", kdeg=CF[ayni])),
            # R-O4-3: No Names yolunda adet / kalem
            ("R-O4-3 No Names adet 2", k(NONAME, MB, bozuk="adet_2")), ("R-O4-3 No Names adet alani yok", k(NONAME, MB, bozuk="adet_yok")),
            ("R-O4-3 No Names iki kalem", k(NONAME, MB, bozuk="kalem_2"))]


def farklar(veri, K, hizli=False):
    """hizli=True (yalniz yml mutasyonlari): uclu her (Format, Color) icin bir olcu + ref formatin tum olculeri, cift alt kumesi HIZLI_CIFT."""
    f = []
    A = veri["aileler"]
    p = A.get("poster")
    if not p:
        return ["poster ailesi veride yok"]
    for k in ("Format", "Color", "Size", "ozellik_adlari", "kisisel_alanlar", "uclu", "cift_alanlar"):
        if not p.get(k):
            f.append(f"poster {k} bos ya da yok")
    for x in p.get("ozellik_adlari") or []:
        if x not in SIPARIS_AD:
            f.append(f"poster ozellik adi hatta yok: {x!r}")
    kf = set(K["kart"]); ef = set(p.get("Format") or [])
    for x in sorted(kf - ef):
        f.append(f"kart Format Etsy'de yok: {x!r}")
    for x in sorted(ef - kf):
        f.append(f"Etsy Format kartta yok: {x!r}")
    try:
        yml_kapi_betigi(K["yml"])
    except AssertionError as e:
        return f + [f"yml kapi betigi okunamadi: {e}"]
    Y, CF = K["yml"], K["ciftler"]
    ca = p.get("cift_alanlar") or {}
    ref = "CANCER_LEO"
    ref_al = ca.get(ref) or hat_alanlari(ref)
    S8 = next((S for _, _, S in p.get("uclu") or [] if KO.olcu_oku(S) == "8x10"), "8×10″ (20×25cm)")
    bilinen = ef | set(KO.FORMATLAR)
    tablo = [(ist_kur(F, C, S8, ref, hat_alanlari(ref)), F in bilinen and v2_olmali(F, C))          # karar tablosu (veriden bagimsiz)
             for F in sorted(bilinen | {"Personalized Gold"})
             for C in sorted({c.replace("_", " ").title() for c in set(V2_KARAR) | K["renk_eski"] | {"NEON_PINK"}})]
    PP, MB, PW = "Personalized Print", "Midnight Blue", "Pure White"
    ek = [("isim_duzen A, Personalized Print", ist_kur(PP, MB, S8, ref, ref_al, id_="A"), False),
          ("isim_duzen X, No Names", ist_kur(NONAME, MB, S8, ref, ref_al, id_="X"), False),
          ("isim_duzen A, No Names", ist_kur(NONAME, MB, S8, ref, ref_al, id_="A"), True),
          ("isim_duzen B, No Names", ist_kur(NONAME, MB, S8, ref, ref_al, id_="B"), True),
          ("pw_ornek MB", ist_kur(PP, MB, S8, ref, ref_al, mod="pw_ornek", rcp=False), False),
          ("pw_ornek PW Personalized Print", ist_kur(PP, PW, S8, ref, ref_al, mod="pw_ornek", rcp=False), True),
          ("pw_ornek receipt verili", ist_kur(PP, PW, S8, ref, ref_al, mod="pw_ornek"), False),
          ("siparis_v2 receipt yok", ist_kur(PP, MB, S8, ref, ref_al, rcp=False), False),
          ("bilinmeyen mod", ist_kur(PP, MB, S8, ref, ref_al, mod="halka_ornek"), False),
          ("sahte_ornek MB Personalized Print (#79)", ist_kur(PP, MB, S8, ref, ref_al, mod="sahte_ornek", rcp=False), True),
          ("sahte_ornek PW Personalized Print (#79)", ist_kur(PP, PW, S8, ref, ref_al, mod="sahte_ornek", rcp=False), True)]
    uclu = p.get("uclu") or []
    if hizli:
        g = {}
        for F, C, S in uclu:
            if (F, C) not in g or (F, renk_kodu(C)) == ("Personalized Print", "MIDNIGHT_BLUE"):
                g.setdefault((F, C), []).append((F, C, S))
        uclu = [x for v in g.values() for x in v]
    uc = [(ist_kur(F, C, S, ref, ref_al), v2_olmali(F, C)) for F, C, S in uclu]
    ornek = {}
    for F, C, S in p.get("uclu") or []:
        if renk_kodu(C) == "MIDNIGHT_BLUE":
            ornek.setdefault(F, (F, C, S))
    cf = [(c, ist_kur(F, C, S, c, al)) for c, al in sorted(ca.items()) if c in CF and (not hizli or any(h in c for h in HIZLI_CIFT))
          for F, C, S in ornek.values()]
    kotu = kotu_girdiler(p, CF)
    tablo += [(x[:-1] + (True,), bk) for x, bk in tablo]               # sir kurali: sir dolu VE bos (KARARLAR_227)
    ek += [(ad + " (sir dolu)", x[:-1] + (True,), bk) for ad, x, bk in ek]
    kotu += [(ad + " (sir dolu)", x[:-1] + (True,)) for ad, x in kotu]
    kapi_hazirla(Y, {x for x, _ in tablo + uc} | {x for _, x, _ in ek} | {x for _, x in cf} | {x for _, x in kotu}, CF)
    for ad, x in kotu:
        d = kapi_farki(Y, x, CF, False)
        if d:
            f.append(f"bilinen KOTU girdi kabul edildi ({ad}): " + d)
    for x, bk in tablo:
        d = kapi_farki(Y, x, CF, bk)
        if d:
            f.append("karar tablosu: " + d)
    for ad, x, bk in ek:
        d = kapi_farki(Y, x, CF, bk)
        if d:
            f.append(f"mod / isim_duzen kapisi ({ad}): " + d)
    for c in sorted(set(CF) - set(ca)):
        f.append(f"cift veride yok: {c}")
    for (x, bk), (F, C, S) in zip(uc, uclu):
        d = kapi_farki(Y, x, CF, bk)
        if d:
            f.append(d)
        if bk and KO.olcu_oku(S) not in K["olcu"]:
            f.append(f"siparis_v2 olcu tablosunda yok: {(F, C, S)!r}")
        if not bk and (renk_kodu(C) not in K["renk_eski"] or KO.olcu_oku(S) not in K["olcu_eski"]):
            f.append(f"eski yol secenegi yok: {(F, C, S)!r}")
    for c in sorted(set(ca) - set(CF)):
        f.append(f"cift ilan listesinde yok: {c}")
    for c, x in cf:                                                    # her cift: hattin CO kapisi + kendi alan adlari (gercek betik)
        d = kapi_farki(Y, x, CF, True)
        if d:
            f.append(f"{c} {x[0]}: alan adlari {list(x[4])}: {d}")
    for x in (A.get("kupa") or {}).get("kisisel_alanlar") or []:
        if not K["kupa_soru"].match(x):
            f.append(f"kupa kisisellestirme alani okunmuyor: {x!r}")
    for x in (A.get("yd") or {}).get("Format") or []:
        if x not in K["yd_format"]:
            f.append(f"yd Format SKU cozucusunde yok: {x!r}")
    return f


SONUC = []


def kur_kapilari(K):
    """varyasyon_adlari_kur.py kapilari (inceleme E ORTA 5): sahte 78 ilanlik ENVANTER (musteri verisi yok) ile bilinen PASS + FAIL."""
    import varyasyon_adlari_kur as VK
    td = Path(tempfile.mkdtemp(dir=_TD))
    SUT = list(VK.SUTUN)
    def yaz(satir, ad="ENVANTER.csv", ozet=None):
        d = td / str(len(list(td.iterdir()))); d.mkdir()
        with open(d / ad, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=SUT); w.writeheader(); w.writerows(satir)
        oz = ozet if ozet is not None else dict(tam=True, satir=len(satir), ilan=len({r["listing_id"] for r in satir}))
        (d / "OZET.json").write_text(json.dumps(oz), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return VK.main([str(d / ad), str(d / "OZET.json"), "test", str(d / "v.json")]), d / "v.json"
    tam = []
    for c, lid in K["ciftler"].items():
        b1, b2 = sorted(c.split("_"))
        tam.append(dict(aile="poster", listing_id=lid, Format="Personalized Print", Color="Midnight Blue", Size="8×10″ (20×25cm)",
                        ozellik_ham="Format[514]=Personalized Print ; Primary color[200]=Midnight Blue ; Size[513]=8×10″ (20×25cm)",
                        kisisel_alanlar=" | ".join((*KO.isim_alanlari(b1, b2), "Your message")), urun_acik="True"))
    rc, v = yaz(tam)
    t("K kur bilinen PASS: 78 ilan, OZET tutarli -> veri yazilir", rc == 0 and v.exists())
    for ad, kw in (("yarim dosya adi", dict(ad="ENVANTER_YARIM.csv")), ("OZET tam degil", dict(ozet=dict(tam=False, satir=78, ilan=78))),
                   ("OZET satir CSV'den fazla (kesik dosya)", dict(ozet=dict(tam=True, satir=16380, ilan=78))), ("bos", dict())):
        rc, v = yaz([] if ad == "bos" else tam, **kw)
        t(f"K kur bilinen FAIL: {ad} -> cikis 1, veri yazilmaz", rc == 1 and not v.exists())
    rc, v = yaz(tam[1:])
    t("K kur bilinen FAIL: bir ilan eksik (77) -> cikis 1", rc == 1 and not v.exists())


def t(ad, kosul, ek=""):
    SONUC.append((ad, "PASS" if kosul else "FAIL", "" if kosul else ek))


def main():
    K = kabul_listeleri()
    veri = json.loads(VERI.read_text(encoding="utf-8"))
    f = farklar(veri, K)
    t("A gercek veri: Etsy'deki her secenek hattin gercek kodundan geciyor", not f, "; ".join(f)[:900])
    t("B kabul listeleri bos degil", all(K[k] for k in ("yml", "renk_eski", "olcu_eski", "olcu", "yd_format", "kart", "ciftler")))
    p = veri["aileler"]["poster"]
    uc = p["uclu"]
    print("BILGI poster uclu: siparis_v2 %d, eski yol %d, toplam %d; cift %d" % (sum(v2_olmali(F, C) for F, C, _ in uc), sum(not v2_olmali(F, C) for F, C, _ in uc),
                                                                              len(uc), len(p["cift_alanlar"])))
    for a in ("kupa", "yd"):
        if a not in veri["aileler"]:
            print(f"BILGI {a}: veride aktif ilan yok, DENETLENMEDI")
    def bozuk(ad, fn, beklenen, Kfn=None, hizli=False):
        v = copy.deepcopy(veri); fn(v["aileler"]["poster"]); K2 = copy.deepcopy(K) if Kfn else K
        if Kfn:
            Kfn(K2)
        ff = farklar(v, K2, hizli=hizli)
        t(f"C bilinen FAIL: {ad}", len(ff) > len(f) and any(beklenen in x for x in ff), "; ".join(ff)[:300])
    hic = lambda p: None
    bozuk("uclu Personalized Gold MB", lambda p: p["uclu"].append(["Personalized Gold", "Midnight Blue", "8×10″ (20×25cm)"]), "yml kapisi reddeder")
    bozuk("uclu personalized digital (kucuk harf)", lambda p: p["uclu"].append(["personalized digital", "Midnight Blue", "8×10″ (20×25cm)"]), "yml kapisi")
    bozuk("uclu Neon Pink", lambda p: p["uclu"].append(["Personalized Print", "Neon Pink", "8×10″ (20×25cm)"]), "eski yol secenegi yok")
    bozuk("uclu MB 30x40", lambda p: p["uclu"].append(["Personalized Print", "Midnight Blue", "30×40″ (76×102cm)"]), "olcu tablosunda yok")
    bozuk("ozellik adi Material", lambda p: p["ozellik_adlari"].append("Material"), "ozellik adi")
    bozuk("bos Format listesi", lambda p: p.__setitem__("Format", []), "Format bos")
    bozuk("bos cift_alanlar", lambda p: p.__setitem__("cift_alanlar", {}), "cift veride yok")
    bozuk("LEO_LEO Name under Leo", lambda p: p["cift_alanlar"].__setitem__("LEO_LEO", ["Name under Leo", "Your message"]), "LEO_LEO")
    bozuk("CANCER_LEO Left / Right", lambda p: p["cift_alanlar"].__setitem__("CANCER_LEO", ["Left name", "Right name", "Your message"]), "CANCER_LEO")
    bozuk("ARIES_LEO Name on the left", lambda p: p["cift_alanlar"].__setitem__("ARIES_LEO", ["Name on the left", "Name under Leo", "Your message"]), "ARIES_LEO")
    for ad, eski, yeni, beklenen in YML_MUTASYON:                     # yml METNI bozulur, bash yeniden kosar (O4 D3)
        n = K["yml"].count(eski)
        if n != 1:
            t(f"C bilinen FAIL: yml {ad}", False, f"mutasyon metni yml'de {n} kez (tam 1 olmali)")
            continue
        bozuk(f"yml {ad}", hic, beklenen, lambda K2, e=eski, y=yeni: K2.__setitem__("yml", K2["yml"].replace(e, y)), hizli=True)
    bozuk("hat: siparis-giris olcu 5x7 yok", hic, "eski yol secenegi yok", lambda K2: K2["olcu_eski"].discard("5x7"))
    bozuk("kart: Etsy formati kartta yok", hic, "kartta yok", lambda K2: K2.__setitem__("kart", K2["kart"][1:]))
    v = copy.deepcopy(veri); v["aileler"].setdefault("kupa", {}).setdefault("kisisel_alanlar", []).append("Gift note")
    t("D bilinen FAIL kupa alani", any("kupa" in x for x in farklar(v, K)))
    S8 = "8×10″ (20×25cm)"
    try:
        ok_mb, ge = kapi(K["yml"], ist_kur("Personalized Print", "Midnight Blue", S8, "CANCER_LEO", hat_alanlari("CANCER_LEO")), K["ciftler"])
        ok_x, _ = kapi(K["yml"], ist_kur("Personalized Print", "Neon Pink", S8, "CANCER_LEO", hat_alanlari("CANCER_LEO")), K["ciftler"])
    except AssertionError as e:                                        # yml bicimi bozuk: A zaten FAIL; E de FAIL (cokme degil)
        ok_mb, ge, ok_x = False, {"hata": str(e)[:200]}, True
    t("E bash kapisi bilinen PASS (Personalized Print MB -> kabul, baski, RENK MIDNIGHT_BLUE) + bilinen FAIL (Neon Pink -> ret)",
      ok_mb and ge.get("TESLIM_TUR") == "baski" and ge.get("RENK") == "MIDNIGHT_BLUE" and not ok_x, f"{ok_mb} {ge} {ok_x}")
    for ad_, bz, anahtar, deger in (("kusur", "o2_kusur", "KUSUR", "A2"), ("senaryo", "o2_senaryo", "SENARYO", "C03")):   # KARARLAR_242: bilinen PASS
        try:
            ok_o2, ge_o2 = kapi(K["yml"], ist_kur("Personalized Print", "Midnight Blue", S8, "CANCER_LEO", hat_alanlari("CANCER_LEO"), mod="sahte_ornek",
                                                  rcp=False, bozuk=bz), K["ciftler"])
        except AssertionError as e:
            ok_o2, ge_o2 = False, {"hata": str(e)[:200]}
        t(f"O2 bilinen PASS: sahte_ornek + {ad_} ({deger}), receipt bos -> kabul, GITHUB_ENV {anahtar}={deger}",
          ok_o2 and ge_o2.get(anahtar) == deger, f"{ok_o2} {ge_o2}")
    for ad, x in kotu_girdiler(p, K["ciftler"]):                       # KARARLAR_227 kural 1: her ret kurali bilinen KOTU girdiyle (sir bos + dolu)
        try:
            r0, r1 = kapi(K["yml"], x, K["ciftler"])[0], kapi(K["yml"], x[:-1] + (True,), K["ciftler"])[0]
        except AssertionError as e:                                    # yml bicimi bozuk: A zaten FAIL
            r0, r1 = "yml okunamadi", str(e)[:120]
        t(f"R bilinen KOTU girdi reddedilir: {ad}", not r0 and not r1, f"kabul (sir bos {r0}, sir dolu {r1})")
    oz = dondurma_ozeti(K["yml"])
    t("H dondurma: siparis_v2 isinin tamami + workflow env / defaults / permissions / concurrency onayli ozetle ayni", oz == ONAYLI_OZET,
      f"ozet {oz} != onayli {ONAYLI_OZET}: ozet guncellenmeli, yeniden inceleme gerekli")
    try:                                                               # 5 Ara R-78-1: cagrilan betikler dondurulur + yasak yazim aramasi
        bo = betik_ozetleri(K["yml"])
    except AssertionError as e:
        bo = {"hata": str(e)}
    t("H2 dondurma: siparis_v2 ailesinin cagirdigi betikler (kapanis) ONAYLI_BETIKLER ile birebir (yol + SHA256)", bo == ONAYLI_BETIKLER,
      f"eksik/fazla {sorted(set(bo) ^ set(ONAYLI_BETIKLER))} farkli {[k for k in bo if k in ONAYLI_BETIKLER and bo[k] != ONAYLI_BETIKLER[k]]}")
    t("H2 kapanis beklenen cekirdek betikleri iceriyor (rclone_kur, bindir + 7 yama + TABAN, kesit_olcum, halka_kapi, girdi, on denetim)",
      {"scripts/rclone_kur.sh", "scripts/siparis_onizle/halka_yama/bindir.sh", "scripts/siparis_onizle/halka_yama/TABAN_aed20f78.sha256",
       "scripts/siparis_onizle/halka_yama/kapi_a.py", "scripts/siparis_onizle/kesit_olcum.py", "scripts/siparis_onizle/halka_kapi.py",
       "scripts/siparis_onizle/siparis_v2_girdi.py", "scripts/siparis_onizle/siparis_v2_on_denetim.py"} <= set(bo), sorted(bo))
    yz = {g: yasak_yazim(g) for g in bo if g in ONAYLI_BETIKLER}
    t("H3 cagrilan betiklerde runner ortam / cikti / yol dosyasi yazimi yok (GITHUB_ENV / GITHUB_PATH / GITHUB_OUTPUT / BASH_ENV ...)",
      bo and not any(yz.values()), str({k: v for k, v in yz.items() if v}))
    for ad_, m_ in (("echo >> GITHUB_ENV", 'echo "TESLIM_TUR=dijital" >> "$GITHUB_ENV"'), ("python BASH_ENV", 'open(os.environ["BASH_ENV"], "a")'),
                    ("GITHUB_PATH", 'echo /tmp/x >> "$GITHUB_PATH"'), ("birlestirme", 'os.environ["GITHUB_" + "ENV"]'),
                    ("f-metin", 'os.environ[f"GITHUB_{a}"]'), ("GITHUB_OUTPUT", 'echo x=1 >> $GITHUB_OUTPUT'),
                    # inceleme ORTA 3: onceki regex'in kacirdigi bicimler
                    ("birlestirme 2", 'os.environ["GITHUB" + "_ENV"]'), ("% bicim", '"GITHUB_%s" % "ENV"'), ("join", '"_".join(["GITHUB", "ENV"])'),
                    ("bash dolayli", 'v=X; v+=ENV; echo a >> "${!v}"'), ("satira bolunmus ad", 'v=GITHUB_'),
                    ("runner dosya komutu klasoru", 'glob.glob("/home/runner/work/_temp/_runner_file_commands/set_env_*")'),
                    ("GITHUB_STEP_SUMMARY", 'echo x >> "$GITHUB_STEP_SUMMARY"')):
        t(f"H3 bilinen FAIL yasak yazim: {ad_}", yasak_yazim_metin("a = 1\n" + m_ + "\n") == [2])
    t("H3 bilinen PASS: GITHUB_RUN_ID / GITHUB_EVENT_PATH / GITHUB_SHA okumasi yasak degil",
      yasak_yazim_metin('os.environ["GITHUB_RUN_ID"]\nos.environ["GITHUB_EVENT_PATH"]\nev = o.get("GITHUB_EVENT_PATH", "")\nx = os.environ["GITHUB_SHA"]') == [])
    t("H3 bilinen FAIL: izinli ad ile birlikte yasak ad ayni satirda", yasak_yazim_metin('a = os.environ["GITHUB_RUN_ID"] + os.environ["GITHUB_ENV"]') == [1])
    m2 = K["yml"].replace("bash scripts/siparis_onizle/halka_yama/bindir.sh mg/motor_gpt\n      - name: Uret (MB",
                          "bash scripts/siparis_onizle/halka_yama/bindir.sh mg/motor_gpt\n          python3 scripts/siparis_onizle/olcu_tablo.py\n      - name: Uret (MB", 1)
    t("H2 bilinen FAIL: siparis_v2'ye yeni betik cagrisi (olcu_tablo.py) -> kapanis ONAYLI_BETIKLER'den farkli", m2 != K["yml"] and betik_ozetleri(m2) != ONAYLI_BETIKLER)
    if ONAYLI_BETIKLER:
        b2 = dict(ONAYLI_BETIKLER); k0 = "scripts/siparis_onizle/kesit_olcum.py"; b2[k0] = "0" * 64
        t("H bilinen FAIL: cagrilan betik icerigi degisirse (kesit_olcum SHA) dondurma ozeti degisir", dondurma_ozeti(K["yml"], b2) != dondurma_ozeti(K["yml"], ONAYLI_BETIKLER))
    for ad_, e_, y_ in (("renk varsayilani PURE_WHITE (R-78-2)", 'required: false, default: "MIDNIGHT_BLUE"}', 'required: false, default: "PURE_WHITE"}'),
                        ("format varsayilani Digital File (R-78-2)", 'required: false, default: "Print"}', 'required: false, default: "Digital File"}'),
                        ("on denetim adimi silindi (R-84-2)", "          RC_=\"$RC_\" SK=\"$SK_\" python3 scripts/siparis_onizle/siparis_v2_on_denetim.py\n", "          echo atla\n")):
        n_ = K["yml"].count(e_)
        t(f"H bilinen FAIL dondurma: {ad_}", n_ == 1 and dondurma_ozeti(K["yml"].replace(e_, y_)) != oz, f"desen {n_} kez")
    t("G bash kosularinda ag cagrisi yok (sahte arac / socket)", not ag_cagrisi(), " ".join(ag_cagrisi())[:200])
    d = _sahte_ortam()                                                 # G bilinen FAIL: sahte arac ve socket cagrisi yakalanir
    env = dict(PATH=f"{d}:{os.environ.get('PATH', '/usr/bin:/bin')}", PYTHONPATH=str(d))
    py = ("import socket\nfor f in (lambda: socket.create_connection(('ornek.invalid', 80)), lambda: socket.socket().connect_ex(('192.0.2.1', 80)),\n"
          "          lambda: socket.getaddrinfo('ornek.invalid', 80)):\n    try:\n        f()\n    except OSError:\n        pass\n")
    subprocess.run(["bash", "-c", 'curl -s http://ornek.invalid || true; python3 -c "$0" || true', py], env=env, capture_output=True, timeout=60)
    t("G bilinen FAIL: sahte curl + alt surec create_connection / connect_ex / getaddrinfo kaydedilir",
      ag_cagrisi() == ["curl", "py_create_connection", "py_connect_ex", "py_getaddrinfo"], " ".join(ag_cagrisi()))
    kur_kapilari(K)
    for ad, s, e in SONUC:
        print(s, ad, e)
    gec = sum(1 for _, s, _ in SONUC if s == "PASS")
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    return 0 if gec == len(SONUC) else 1


if __name__ == "__main__":
    sys.exit(main())
