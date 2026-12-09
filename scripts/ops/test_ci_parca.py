#!/usr/bin/env python3
"""ci_parca.py testi: bilinen PASS + bilinen FAIL (eksik parca, cift oge, eksik oge, test sayisi farki, FAIL var). Ag yok."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ci_parca as P

S = []
def k(ad, ok):
    S.append(bool(ok)); print(("PASS " if ok else "FAIL ") + ad)

L = list(range(10))
parcalar = [[j for j, _ in P.sec(L, f"{i}/3")] for i in range(3)]
k("bolme: 3 parca birlesince 0..9 tam, ayrik", sorted(sum(parcalar, [])) == L and sum(len(p) for p in parcalar) == 10)
k("bolme: 0/1 hepsi", [j for j, _ in P.sec(L, "0/1")] == L)
def kay(i, idx, sn=5, ok=5, n=3, tum=10): return dict(grup="g", i=i, n=n, toplam=tum, idx=idx, sonuc_n=sn, sonuc_ok=ok)
tam = [kay(i, parcalar[i]) for i in range(3)]
k("PASS: tam kapsam", P.parca_kapsam(tam, 15, "g") == [])
k("FAIL: parca eksik", P.parca_kapsam(tam[:2], 10, "g") != [])
k("FAIL: oge eksik", P.parca_kapsam([kay(0, parcalar[0][:-1]), tam[1], tam[2]], 15, "g") != [])
k("FAIL: cift oge", P.parca_kapsam([kay(0, parcalar[0] + [1]), tam[1], tam[2]], 15, "g") != [])
k("FAIL: test sayisi farki", P.parca_kapsam(tam, 16, "g") != [])
k("FAIL: parca FAIL'li", P.parca_kapsam([kay(0, parcalar[0], ok=4), tam[1], tam[2]], 15, "g") != [])
k("FAIL: kayit yok", P.parca_kapsam([], 15, "g") != [])
try:
    P.oku("3/3"); gecti = False
except SystemExit:
    gecti = True
k("FAIL: gecersiz CI_PARCA", gecti)
print(f"SONUC: {sum(S)}/{len(S)} PASS")
sys.exit(0 if all(S) else 1)
