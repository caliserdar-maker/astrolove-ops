import sys, json
sys.path.insert(0, sys.argv[1]); import pilotyol as P
D = P.D; kose = json.load(open(D + 'pilot/kose_cam.json')); out = {}
for c in sys.argv[2:]:
    P.D1 = D + 'galeri78/' + c + '/tasarim_cam_1425x2250.png'
    o = json.load(open(D + 'galeri78/' + c + '/olcum.json'))
    for ad in P.CAM:
        r = P.cam(ad, kose[ad]); fark = {k: (r[k], o[ad][k]) for k in r if r[k] != o[ad].get(k)}
        out[c + '/' + ad] = fark or 'ESIT'; print(c, ad, fark or 'ESIT', flush=True)
json.dump(out, open(D + '_arac/k4ref/sonuc.json', 'w'), indent=1)
