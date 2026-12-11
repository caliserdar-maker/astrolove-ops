"""camstd --yaz is akisi mutasyon kosucusu (inceleme 10 Ara DUSUK 4): her mutasyonda bir dosya gecici bozulur, ilgili test TEK BASINA
kosar (cikis kodu != 0 = YAKALANDI), dosya geri yuklenir (sha256 dogrulanir). Agir: her mutasyon tam test kosusu (~1-3 dk); CI'da kosmaz.
Kullanim: python scripts/etsy/mutasyon_camstd_yaz.py [ad_onekleri, virgulle; or. "Y1,R-a"]   (depo kokunden ya da herhangi bir yerden)"""
import hashlib, subprocess, sys, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
KOK = Path(__file__).resolve().parents[2]
SUZ = sys.argv[1] if len(sys.argv) > 1 else ""
TAS = "scripts/etsy/camstd_taslak.py"
YML = ".github/workflows/camstd-taslak-yaz.yml"
DKP = "scripts/etsy/camstd_durum_kapi.py"
POD = "scripts/etsy/pod_listing_create.py"            # poster kutu kaynagi (A17 AST ile okur)
PG = "scripts/etsy/camstd_pilot_gorsel.py"
T_TAS = "scripts/etsy/test_camstd_taslak.py"
T_WF = "scripts/etsy/test_camstd_yaz_wf.py"
SIP = "scripts/camstd/siparis_cam_std.py"            # CRLF dosya; desenler LF yazilir, kosucu satir sonunu korur
T_SIP = "scripts/camstd/test_siparis_cam_std.py"     # MOTOR_KOK ortam degiskeni gerekir (camstd-test.yml ile ayni)

M = [
    ("Y1 pilot onayi lid tipine bakmaz", TAS, 'if sku not in tamam or type(lid) is not int or lid <= 0:', 'if sku not in tamam:', T_TAS),
    ("Y2 pilot onayi eski lid'siz sabit", TAS, 'if os.environ.get(PARTI_ONAY, "") != bek:', 'if os.environ.get(PARTI_ONAY, "") != ",".join(PILOTLAR):', T_TAS),
    ("Y3 parti onayi kaldir", TAS, 'if mod != "pilot" and sec:                      #', 'if False:  #', T_TAS),
    ("Y4 pilot_kontrol cagrisi kaldir", TAS, 'pilot_kontrol(api, D, K, ilanlar, M)       #', 'pass  #', T_TAS),
    ("Y5 pilot state kontrolu kaldir", TAS, 'if L.get("state") != "draft":\n            raise SystemExit(f"DUR: pilot', 'if False:\n            raise SystemExit(f"DUR: pilot', T_TAS),
    ("Y6 pilot baslik kontrolu kaldir", TAS, 'if html.unescape(L.get("title") or "") != bas.get(sku):', 'if False:', T_TAS),
    ("Y7 pilot kategori kontrolu kaldir", TAS, 'if L.get("taxonomy_id") != (K.get(u) or {}).get("taxonomy_id"):', 'if False:', T_TAS),
    ("Y8 pilot silinmis kontrolu kaldir", TAS, "if not L:\n            raise SystemExit(f\"DUR: pilot {sku} {lid} Etsy'de yok",
     "if False:\n            raise SystemExit(f\"DUR: pilot {sku} {lid} Etsy'de yok", T_TAS),
    ("Y9 ayni baslik tek sayfa (100 siniri)", TAS, 'for x in durum_ilanlari(api, shop, "draft")[0]:',
     'for x in (api.get(f"/shops/{shop}/listings", params={"state": "draft", "limit": 100, "offset": 0}) or {}).get("results") or []:', T_TAS),
    ("Y10 kesik okuma kontrolu kaldir", TAS, 'if say is None or len(L) != say:', 'if False:', T_TAS),
    ("Y11 taslak sayfasi kota planinda yok", TAS, 'plan = [n + ek for n in plan]', 'pass', T_TAS),
    ("Y12 taslak_sayfa_ek acilacak ilanlari saymaz", TAS, 'return max(0, -(-(taslak + n_sec) // 100) - 1)', 'return max(0, -(-taslak // 100) - 1)', T_TAS),
    ("W-a onay == mod kapisi kaldir", YML, '[ -n "$ONAY" ] && [ "$ONAY" = "$M" ] ||', 'true ||', T_WF),
    ("W-b pilot_onay bicimi gevsek", YML, '[[ "$PO" =~ ^CAM-CANCER_LIBRA:[1-9][0-9]{0,14},STD-CANCER_LIBRA:[1-9][0-9]{0,14}$ ]]', '[[ "$PO" =~ ^.+$ ]]', T_WF),
    ("W-c DURUM kapisi atla", YML, 'elif ! python3 scripts/etsy/camstd_durum_kapi.py "$DURUM_ILK" _out/DURUM.json; then DURUM_RC=1', 'elif false; then DURUM_RC=1', T_WF),
    ("W-d ilk kosu yeniden bakis kaldir", YML, 'if [ "$DURUM_ILK" = "-" ]; then\n', 'if false; then\n', T_WF),
    ("W-e DURUM_ILK yok kontrolu kaldir", YML, 'if [ -z "${DURUM_ILK:-}" ]; then', 'if false; then', T_WF),
    ("W-f coklu DURUM listesi ilk kosu sayilir", YML, '"") [ "$M" = pilot ]', '""|*DURUM.json*DURUM.json*) [ "$M" = pilot ]', T_WF),
    ("W-g kilit adimi bos", YML, 'run: python3 scripts/etsy/kilit_bekle.py', 'run: "true"', T_WF),
    ("W-h CAMSTD_YAZ_ONAY mod'dan", YML, 'CAMSTD_YAZ_ONAY: ${{ inputs.onay }}', 'CAMSTD_YAZ_ONAY: ${{ inputs.mod }}', T_WF),
    ("W-i zamanlanmis tetik", YML, '  workflow_dispatch:\n', '  schedule: [{cron: "0 0 * * *"}]\n  workflow_dispatch:\n', T_WF),
    ("W-j DURUM_RC cikisa yansimaz", YML, '[ "$TOKEN_RC" = 0 ] && [ "$OUT_RC" = 0 ] && [ "$DURUM_RC" = 0 ] || exit 1', '[ "$TOKEN_RC" = 0 ] && [ "$OUT_RC" = 0 ] || exit 1', T_WF),
    ("W-k DURUM kilitten once (girdi adiminda) indir", YML, '          ls -la _girdi\n', '          rclone copyto "$O/DURUM.json" _girdi/DURUM.json || true\n          ls -la _girdi\n', T_WF),
    ("K1 tamam geri gitme kontrolu kaldir", DKP, '    if eksik:\n', '    if False:\n', T_WF),
    ("K2 lid degisimi kontrolu kaldir", DKP, 'if type(v) is int and ((D1', 'if False and type(v) is int and ((D1', T_WF),
    ("K3 anahtar semasi kaldir", DKP, 'if not set(D) <= ANAHTAR:', 'if False:', T_WF),
    ("K4 sir taramasi kaldir", DKP, 'if SIR.search(json.dumps(D)):', 'if False:', T_WF),
    ("K5 lid her deger", DKP, 'return v == "BELIRSIZ" or (type(v) is int and v > 0)', 'return True', T_WF),
    ("H1 gun alani yoksa None kaldir", TAS, 'if type(a) is not int or type(b) is not int:\n        return None', 'if False:\n        return None', T_TAS),
    ("H2 birim weeks kontrolu kaldir", TAS, 'if "processing_time_unit" in x and x["processing_time_unit"] != HAZIRLIK_BIRIM:', 'if False:', T_TAS),
    ("H3 gun araligi karsilastirmasi kaldir", TAS, 'return (a, b) == tuple(U["hazirlik"])', 'return True', T_TAS),
    ("H4 olcum hazirlik hep uyumlu", TAS, 'uyum=None if not hz else all(type(x.get(a_)) is int for x in hz for a_ in HAZIRLIK_GUN)', 'uyum=True or all(type(x.get(a_)) is int for x in hz for a_ in HAZIRLIK_GUN)', T_TAS),
    ("H5 eski alan adiyla eslesme (min_processing_time)", TAS, 'HAZIRLIK_GUN = ("min_processing_days", "max_processing_days")', 'HAZIRLIK_GUN = ("min_processing_time", "max_processing_time")', T_TAS),
    # inceleme 10 Ara (PR #116 1. tur) duzeltmeleri
    ("R-a pilot girdi kapisi cagrisi kaldir", TAS, '    pilot_girdi_kapi(mod, D, S, sec)', '    pass', T_TAS),
    ("R-b parti girdi karsilastirmasi kaldir", TAS, 'if not isinstance(P, dict) or P != S:', 'if not isinstance(P, dict):', T_TAS),
    ("R-c pilot sirasinda girdi degisimi gecer", TAS, '        elif P != S:\n', '        elif False:\n', T_TAS),
    ("R-d pilot tamam ama kayit yok gecer", TAS, 'if set(PILOTLAR) & set(D.get("tamam") or []):', 'if False:', T_TAS),
    ("R-e karar sha'si pilot girdisinde yok", TAS, 'PILOT_GIRDI = ("metin", "aciklama_cam", "aciklama_standee", "karar", "gorsel_liste")',
     'PILOT_GIRDI = ("metin", "aciklama_cam", "aciklama_standee", "gorsel_liste")', T_TAS),
    ("R-f pilot girdisi DURUM'a yazilmaz", TAS, '            D["pilot_girdi"] = dict(S)\n', '            pass\n', T_TAS),
    ("D-a profil POST 5xx'te yeniden gonderir", TAS, 'kw["tek"] = True', 'pass', T_TAS),
    ("D-b profil POST hatasinda GET ile bulma yok", TAS, '            if len(var) == 1:\n                R["olaylar"]', '            if False:\n                R["olaylar"]', T_TAS),
    ("D-c profil-olustur cift tanimda ilkini secer", TAS, '        if len(var) > 1:\n            raise SystemExit(f"DUR: ayni adla / tanimla', '        if False:\n            raise SystemExit(f"DUR: ayni adla / tanimla', T_TAS),
    ("D-d magaza_oku cift hazirlik hatasi yok", TAS, ', ("hazirlik tanimi", haz)):', '):', T_TAS),
    ("D-e magaza_oku cift hazirlikta ilkini secer", TAS, 'hazirlik=haz[0]["readiness_state_id"] if len(haz) == 1 else None', 'hazirlik=haz[0]["readiness_state_id"] if haz else None', T_TAS),
    ("J-a kota basligi yoksa kapi acik", TAS, 'if not str(self.remaining if self.remaining is not None else "").isdigit():\n            raise',
     'if self.remaining is None or not str(self.remaining).isdigit():\n            return\n        if False:\n            raise', T_TAS),
    ("W-l hata 3 her zaman ilk kosu", YML, 'if [ "$urc" = 0 ] && [ -z "$U" ]; then', 'if true; then', T_WF),
    ("W-m DURUM yok her modda gecer", YML, '[ "$M" = pilot ] || { echo "::error::DURUM.json yok ama mod', 'true || { echo "::error::DURUM.json yok ama mod', T_WF),
    ("W-n hata 3 disi lsf hatasi yutulur", YML, '              echo "::error::Drive $O okunamadi (rclone $rc; DURUM varligi bilinmiyor)"; exit 1', '              V=""', T_WF),
    ("W-o pilotta tum gorseller iner", YML, '--transfers 8 --files-from _pilot_gorsel.txt', '--transfers 8', T_WF),
    ("W-p pilot gorsel yolu kontrolu kaldir", PG, 'if not y or p.is_absolute() or ".." in p.parts or ":" in y:', 'if not y:', T_WF),
    ("W-q pilot satiri yoksa bos liste gecer", PG, '    if not yollar:\n        raise', '    if False:\n        raise', T_WF),
    ("K6 pilot_girdi geri gitme kontrolu kaldir", DKP, 'if "pilot_girdi" in D0 and D1.get("pilot_girdi") != D0["pilot_girdi"]:', 'if False:', T_WF),
    # inceleme 10 Ara 2. tur
    ("B-a yuk ozeti pilot girdisine eklenmez", TAS, '    S["yuk"] = yuk_ozet(ilanlar, K, G)', '    pass', T_TAS),
    ("B-b urun / kargo sabitleri yuk ozetinde yok", TAS, 'Y["_urun"], Y["_kargo"], Y["_sabit"] = URUN, KARGO, [WHO, WHEN, TUR, STOK, IADE_ID]', 'Y["_sabit"] = [WHO, WHEN, TUR, STOK, IADE_ID]', T_TAS),
    ("B-c ilan basi yuk ozette yok", TAS, '        Y[x["sku"]] = dict(olustur=govde_olustur(x, None, K), envanter=govde_envanter(x, None), kutular=sorular(x),\n                           nitelik=nitelik_govde(K, x["urun"]), gorsel=gv)', '        pass', T_TAS),
    # #116 3. tur DUSUK 1-3: yuk ozetinden tek parca cikar -> R6 ilgili vakasi FAIL; DURUM yukleme hatasi yutulur -> W5m FAIL
    ("B-d envanter yuk ozetinde yok", TAS, 'envanter=govde_envanter(x, None), kutular=sorular(x),', 'kutular=sorular(x),', T_TAS),
    ("B-e nitelik yuk ozetinde yok", TAS, '                           nitelik=nitelik_govde(K, x["urun"]), gorsel=gv)', '                           gorsel=gv)', T_TAS),
    ("B-f kutular yuk ozetinde yok", TAS, 'envanter=govde_envanter(x, None), kutular=sorular(x),', 'envanter=govde_envanter(x, None),', T_TAS),
    ("B-g baslik / aciklama / etiket yine disarida", TAS, 'Y[x["sku"]] = dict(olustur=govde_olustur(x, None, K),',
     'Y[x["sku"]] = dict(olustur={a: v for a, v in govde_olustur(x, None, K).items() if a not in ("title", "description", "tags")},', T_TAS),
    ("B-h gorsel / video istekleri yuk ozetinde yok", TAS, '            gv.append(list(video_istek(x)) if tur == "video" else list(gorsel_istek(s, p, alt)))', '            pass', T_TAS),
    ("B-i video istegi yuk ozetinde yok", TAS, '            gv.append(list(video_istek(x)) if tur == "video" else list(gorsel_istek(s, p, alt)))',
     '            gv.append([] if tur == "video" else list(gorsel_istek(s, p, alt)))', T_TAS),
    ("B-j yaz_ilan gorsel istegini kendisi kurar", TAS, '            ad_, mime_, d_ = gorsel_istek(s, p, alt)', '            ad_, mime_, d_ = p.name, "image/jpeg", {"rank": str(s)}', T_TAS),
    ("W-v DURUM yukleme hatasi yutulur (w05)", YML, 'rclone copyto _out/DURUM.json "$O/DURUM.json" -q || DURUM_RC=1', 'rclone copyto _out/DURUM.json "$O/DURUM.json" -q || true', T_WF),
    ("P-a pilot magaza kaydi karsilastirmasi kaldir", TAS, 'if None in (k.get("profil"), k.get("bolum"), k.get("hazirlik"), k.get("ortak")) or ilan_k != bek_k:', 'if False:', T_TAS),
    ("P-b pilot envanter karsilastirmasi kaldir", TAS, 'if not (len(pr) == 1 and pr[0].get("sku") == sku and para(o.get("price"))', 'if False and (len(pr) == 1 and pr[0].get("sku") == sku and para(o.get("price"))', T_TAS),
    ("P-c pilot ilan fiyati karsilastirilmaz", TAS, 'fiyat=para(L.get("price")))', 'fiyat=U["fiyat"])', T_TAS),
    ("Q-a 3000 siniri count'a bakmaz", TAS, 'if isinstance(say, int) and say > 3000:', 'if False:', T_TAS),
    ("O-a onay on ek ile gecer", TAS, 'if os.environ.get(PARTI_ONAY, "") != bek:', 'if not os.environ.get(PARTI_ONAY, "").startswith(bek):', T_TAS),
    ("O-b onayda yalniz CAM lid", TAS, 'if os.environ.get(PARTI_ONAY, "") != bek:', 'if os.environ.get(PARTI_ONAY, "").split(",")[0] != bek.split(",")[0]:', T_TAS),
    ("S-a girdi sha yerine boyut", TAS, '{k: sha256(girdi[k]) if', '{k: str(Path(girdi[k]).stat().st_size).rjust(64, "0") if', T_TAS),
    ("W-r kapanista TASLAK yok ayrimi yok", YML, 'if [ "$UR" = 0 ] && [ -z "$U" ]; then R=0; V=""; echo "TASLAK klasoru yok (ilk kosu); DURUM.json olusturulacak"; fi', ':', T_WF),
    ("W-s kapanista her hata 3 klasor yok sayilir", YML, 'if [ "$UR" = 0 ] && [ -z "$U" ]; then R=0; V=""', 'if true; then R=0; V=""', T_WF),
    ("W-t kapanis lsf hatasi yutulur", YML, 'if [ "$R" != 0 ] || [ -n "$V" ]; then echo "::error::ilk kosu', 'if [ -n "$V" ]; then echo "::error::ilk kosu', T_WF),
    ("W-u rclone install.sh ile", YML, 'bash scripts/rclone_kur.sh      #', 'curl -fsSL https://rclone.org/install.sh | sudo bash  #', T_WF),
    ("K8 durum kapisi ilanlarda bilinmeyen sku", DKP, 'if sku not in SKU or not isinstance(T, dict):', 'if not isinstance(T, dict):', T_WF),
    ("K7 pilot_girdi semasi kaldir", DKP, '            h.append("pilot_girdi gecersiz")', '            pass', T_WF),
    # --- kisisellestirme kutulari poster ilanlariyla ayni (Serdar 10 Ara): Etsy kodu
    ("KT1 sol kutu eski etiket", TAS, 'dict(question_text=e1, instructions=it,', 'dict(question_text="Left name", instructions=it,', T_TAS),
    ("KT2 isim talimati poster metni degil", TAS, 'TALIMAT_ISIM = "Up to {n} letters. Printed in capitals."', 'TALIMAT_ISIM = "Up to {n} letters."', T_TAS),
    ("KT3 mesaj talimatinda No emoji yok", TAS, 'Printed as you type it. No emoji."', 'Printed as you type it."', T_TAS),
    ("KT4 cam mesaj 32", TAS, 'hazirlik=(4, 6), isim=11, mesaj=35,', 'hazirlik=(4, 6), isim=11, mesaj=32,', T_TAS),
    ("KT5 kutu etiketi kontrolu kaldir", TAS, 'if [q["question_text"] for q in Q] != list(kutu_etiketleri(ilan["cift"])):', 'if False:', T_TAS),
    ("KT6 talimat sol/sag kontrolu kaldir", TAS, 'if not tal.startswith(bas):', 'if False:', T_TAS),
    ("KT7 talimat sol/sag ters beklenir", TAS, 'else f"Name under {A_}, name under {B_} ("', 'else f"Name under {B_}, name under {A_} ("', T_TAS),
    ("KT8 mesaj kutusu istege bagli", TAS, 'required=True, max_allowed_characters=U["mesaj"])]', 'required=False, max_allowed_characters=U["mesaj"])]', T_TAS),
    ("KT9 mesaj kutusu isim siniri", TAS, 'required=True, max_allowed_characters=U["mesaj"])]', 'required=True, max_allowed_characters=U["isim"])]', T_TAS),
    ("KT10 talimat mesaj siniri deseni isim sinirini alir", TAS, r're.search(r"message \(up to (\d+) characters\b", tal)',
     r're.search(r"up to (\d+)", tal)', T_TAS),
    ("KT11 talimat isim siniri deseni gevsek (C9)", TAS, r're.search(r"\(up to (\d+) letters each\b", tal)', r're.search(r"up to (\d+) letters", tal)', T_TAS),
    ("KT12 sol kutu question_type yazim hatasi (C10)", TAS, 'dict(question_text=e1, instructions=it, question_type="text_input"',
     'dict(question_text=e1, instructions=it, question_type="text_inpt"', T_TAS),
    ("KT13 isim kutusu zorunlu degil", TAS, 'dict(question_text=e2, instructions=it, question_type="text_input", required=True,',
     'dict(question_text=e2, instructions=it, question_type="text_input", required=False,', T_TAS),
    ("KT14 poster kaynaginda isim talimati degisir (A17 kaynaktan okur)", POD, 'NAME_INSTRUCTION = "Up to 11 letters. Printed in capitals."',
     'NAME_INSTRUCTION = "Up to 11 letters. Printed in CAPITALS."', T_TAS),
    # --- Serdar 10 Ara (madde 43/44): Name Under <Burc>, ayni burcta (Left)/(Right), uc kutu zorunlu
    ("KT15 isim etiketi sol/sag ters", TAS, 'return KUTU_ISIM.format(burc=a), KUTU_ISIM.format(burc=b), KUTU_MESAJ',
     'return KUTU_ISIM.format(burc=b), KUTU_ISIM.format(burc=a), KUTU_MESAJ', T_TAS),
    ("KT16 ayni burcta (Left)/(Right) eki yok", TAS, 'KUTU_ISIM_AYNI = ("Name Under {burc} (Left)", "Name Under {burc} (Right)")',
     'KUTU_ISIM_AYNI = ("Name Under {burc}", "Name Under {burc}")', T_TAS),
    ("KT17 etiket kucuk harf under (poster kaynagi Name Under)", TAS, 'KUTU_ISIM = "Name Under {burc}"', 'KUTU_ISIM = "Name under {burc}"', T_TAS),
    ("KT18 talimatta optional kontrolu kaldir", TAS, r'if re.search(r"\boptional\b", tal, re.I):', 'if False:', T_TAS),
    ("KT19 kutu zorunluluk kontrolu kaldir", TAS, 'if [q.get("required") for q in Q] != [True, True, True]:', 'if False:', T_TAS),
    ("KT20 poster kaynaginda mesaj istege bagli (A17 kaynaktan okur)", POD,
     '{"question_text": "Your message", "instruction": MESSAGE_INSTRUCTION, "question_type": "text", "required": True,',
     '{"question_text": "Your message", "instruction": MESSAGE_INSTRUCTION, "question_type": "text", "required": False,', T_TAS),
    # --- siparis kalibi
    ("KT21 aciklamada optional kontrolu kaldir (2. tur YUKSEK-1)", TAS, r'if re.search(r"\boptional\b", d, re.I):', 'if False:', T_TAS),
    ("KT22 aciklamada tekil kutu kontrolu kaldir (2. tur YUKSEK-1)", TAS, r'if re.search(r"\bpersonali[sz]ation\s+box\b", d, re.I):', 'if False:', T_TAS),
    ("KS16 temizlik sonrasi bos mesaj varsayilana duser (2. tur ORTA-1)", SIP,
     "        raise Kapi('G2 mesaj bos (gorunmez / isaret karakterleri silinince bos kaldi; mesaj kutusu zorunlu)')\n",
     "        mesaj = varsayilan_mesaj(b1, b2); varsayilan = True\n", T_SIP),
    ("KS1 cam mesaj siniri 32", SIP, "SINIR = {'cam': dict(isim=11, mesaj=35),", "SINIR = {'cam': dict(isim=11, mesaj=32),", T_SIP),
    ("KS2 sol/sag isim ters", SIP, "return b_a, b_b, etiket['sol'], etiket['sag'], etiket['mesaj']",
     "return b_a, b_b, etiket['sag'], etiket['sol'], etiket['mesaj']", T_SIP),
    ("KS3 burclar alfabetik siralanmaz", SIP, "b_a, b_b = sorted(cift_coz(ilan_cift))", "b_a, b_b = cift_coz(ilan_cift)", T_SIP),
    ("KS4 eski etiket Left name kabul", SIP, "harita = {norm(E[0]): 'sol', norm(E[1]): 'sag', norm(E[2]): 'mesaj'}",
     "harita = {norm(E[0]): 'sol', norm(E[1]): 'sag', norm(E[2]): 'mesaj', 'left name': 'sol', 'right name': 'sag'}", T_SIP),
    ("KS5 ayni alan iki kez kontrolu kaldir", SIP, "if ad in etiket: raise Kapi", "if False: raise Kapi", T_SIP),
    ("KS6 eksik alan kontrolu kaldir", SIP, "if eksik: raise Kapi", "if False: raise Kapi", T_SIP),
    ("KS7 etiket buyuk/kucuk harf duyarli", SIP, "norm = lambda x: re.sub(r'\\s+', ' ', str(x)).strip().lower()",
     "norm = lambda x: re.sub(r'\\s+', ' ', str(x)).strip()", T_SIP),
    ("KS8 mesaj satir sonu kapisi yok (D6)", SIP, "    satir_sonu_kapi(mesaj, 'mesaj')\n", "", T_SIP),
    ("KS9 isim satir sonu kapisi yok (D6)", SIP, "    satir_sonu_kapi(s, ad)\n", "", T_SIP),
    ("KS10 satir sonu deseninde yalniz LF (D6)", SIP, r"SATIR_SONU = re.compile('[\r\n\x0b\x0c\x85\u2028\u2029]')", r"SATIR_SONU = re.compile('[\n]')", T_SIP),
    ("KS12 mesaj eksik kabul (mesaj zorunlu)", SIP, "eksik = [a for a in ('sol', 'sag', 'mesaj') if a not in etiket]",
     "eksik = [a for a in ('sol', 'sag') if a not in etiket]", T_SIP),
    ("KS13 bos mesaj kontrolu kaldir", SIP, "if isinstance(etiket['mesaj'], str) and not etiket['mesaj'].strip():", "if False:", T_SIP),
    ("KS14 ayni burcta (Left)/(Right) eki yok", SIP, "return f'Name Under {a} (Left)', f'Name Under {a} (Right)', ALAN_MESAJ",
     "return f'Name Under {a}', f'Name Under {a} (Right)', ALAN_MESAJ", T_SIP),
    ("KS15 siparis etiketi sol/sag ters (taslakla uyusmaz)", SIP, "return f'Name Under {a}', f'Name Under {b}', ALAN_MESAJ",
     "return f'Name Under {b}', f'Name Under {a}', ALAN_MESAJ", T_TAS),
    ("KS11 beklenen_fail Kapi disi istisnayi PASS sayar (D1)", T_SIP, "        SONUC.append((ad, 'HATA', f'Kapi beklenirken {type(e).__name__}: {e}'))",
     "        SONUC.append((ad, 'PASS', f'Kapi beklenirken {type(e).__name__}: {e}'))", T_SIP),
    # #124 inceleme DUSUK 1-3 (m5, m6, m1, m12, m13; m15 = R-c): yazim yolu yuk ozetinden sapar / png mime / alt metin kirpma / bozuk sira / pilot sirasi
    ("DT-a yaz_ilan video istegini kendisi kurar (m5)", TAS, '            ad_, mime_, d_ = video_istek(ilan)', '            ad_, mime_, d_ = "video.mp4", "video/mp4", {"name": "video.mp4"}', T_TAS),
    ("DT-b yaz_ilan gorsel dosya adini kendisi kurar (m6)", TAS, '            ad_, mime_, d_ = gorsel_istek(s, p, alt)', '            ad_, mime_, d_ = gorsel_istek(s, p, alt); ad_ = "image.jpg"', T_TAS),
    ("DT-c png icin jpeg mime (m1)", TAS, '"image/png" if p.suffix.lower() == ".png" else "image/jpeg"', '"image/jpeg"', T_TAS),
    ("DT-d alt metin kirpilmaz (m12)", TAS, '(r.get("alt_metin") or "").strip()', '(r.get("alt_metin") or "")', T_TAS),
    ("DT-e bozuk sira 1 sayilir (m13)", TAS, '    except ValueError:\n        s = 0', '    except ValueError:\n        s = 1', T_TAS),
]


def main():
    ok = 0; sec = [m for m in M if not SUZ or any(m[0].startswith(x + ' ') for x in SUZ.split(','))]
    # taban: secilen her test bozulmamis kodla PASS olmali; yoksa her mutasyon sahte "YAKALANDI" olur (10 Ara: MOTOR_KOK'suz KS kosusu)
    for test in sorted({m[4] for m in sec}):
        r = subprocess.run([sys.executable, test], cwd=str(KOK), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
        if r.returncode != 0:
            print(f"TABAN FAIL {test} rc {r.returncode}: {(r.stdout.strip().splitlines() or [''])[-1][:200]} (T_SIP icin MOTOR_KOK gerekir)")
            sys.exit(2)
        print(f"TABAN PASS {test}", flush=True)
    for ad, dosya, a, b, test in sec:
        F = KOK / dosya
        ham = F.read_bytes(); h0 = hashlib.sha256(ham).hexdigest(); s0 = ham.decode("utf-8")
        crlf = "\r\n" in s0
        s0 = s0.replace("\r\n", "\n")
        n = s0.count(a)
        if n != 1:
            print(f"DESEN {n} KEZ: {ad}"); continue
        s1 = s0.replace(a, b)
        F.write_bytes((s1.replace("\n", "\r\n") if crlf else s1).encode("utf-8"))
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, test], cwd=str(KOK), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
            rc = r.returncode; son = (r.stdout.strip().splitlines() or [""])[-1]
            fl = [x for x in r.stdout.splitlines() if x.startswith("FAIL")][:2]
        finally:
            F.write_bytes(ham)
        assert hashlib.sha256(F.read_bytes()).hexdigest() == h0, "GERI YUKLEME HATASI"
        yak = rc != 0
        ok += yak
        print(f"{'YAKALANDI' if yak else 'KACTI'} {ad} | rc {rc} {son} | {time.time() - t0:.0f} sn | {' / '.join(x[:110] for x in fl)}", flush=True)
    print(f"{ok}/{len(sec)}")


main()
