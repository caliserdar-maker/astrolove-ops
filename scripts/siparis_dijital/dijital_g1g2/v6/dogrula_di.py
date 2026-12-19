"""DI bulgulari (INCELEME_DIJITAL_G1G2_KAPSAMLI_20261219) pilot dogrulamasi, Pisces & Scorpio: her bulgu icin PDF metninde yeni ifade VAR, eski ifade YOK (PDFium metni, normalize).
Kullanim: python dogrula.py KLASOR  -> JSON (id: PASS/FAIL + ayrinti). Cikis 1: FAIL var."""
import glob
import json
import os
import re
import sys

_KOK = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_KOK, os.path.dirname(_KOK)]
import kapi_v6 as K   # noqa: E402


def norm(t):
    t = t.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    t = t.replace("\ufffe", "").replace("\u00ad", "").replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", t).strip().lower()


# dosya filtresi: G1A G1B G2A G2B (ana/bonus) + boy L / A; None = hepsi
D = {"G1A": "OpenWhen_Letters_*_MAIN_", "G1B": "OpenWhen_Letters_*_BONUS_", "G2A": "Love_Coupons_*_MAIN_",
     "G2B": "Love_Coupons_*_BONUS_"}
KONTROL = [
    ("DI-01", None, ["fill in across the whole file in most pdf readers on a computer"], ["adobe", "acrobat"]),
    ("DI-02", "G2A", ["a double up card lets you enjoy one coupon twice"], []),
    ("DI-03", "G2A", ["to move one to another day, play a rain check", "later, not never"], []),
    ("DI-04", "G1A", ["make a little wish for us. keep it secret, or tell me about it later",
                      "if i'm not, send me your number in the morning"], ["then come back inside and tell me what it was"]),
    ("DI-05", "G1A", ["hello, february. it's short, so let's make it cozy", "short months go faster with you",
                      "notice how the light changes a little each day", "everything feels new this month"],
     ["it's short and often cold", "cold months go faster", "light lasts a little longer", "everything is blooming"]),
    ("DI-06", None, ["some of my favorite things are things you made on a whim",
                     "i can tell from the way you say hello what kind of day you had",
                     "name three places that feel like home with me"],
     ["things in our home are things you made", "the way you close a door", "coming home to you",
      "three things you love about our home"]),
    ("DI-07", None, ["this set holds letters for every kind of moment", "page 4 is the open me first letter",
                     "one envelope per letter (page"], ["this set holds 144 letters", "and one envelope page for each letter",
                                                        "the label pages and one envelope page"]),
    ("DI-08", "G2A", ["are in the bonus file", "are the love styles coupons in the bonus file"], []),
    ("DI-09", "G2B", ["give the booklet as it is, tied with a ribbon. keep up to 6 loose coupons"],
     ["slide the booklet into the coupon wallet"]),
    ("DI-10", "G1B", ["flat ideas fit in the envelope. bigger ones can sit next to it or go in the gift box",
                      "a sock-shaped paper bookmark"], ["a pair of fuzzy socks"]),
    ("DI-11", "G1B", ["hide card no.2 where card no.1 points", "put the prize where card no.12 points",
                      "works best in a home you share or on a visit"], ["hide a few envelopes around the home"]),
    ("DI-12", "G1A", ["on the zodiac wheel our signs sit four apart, the shape astrologers call a trine",
                      "that angle is a trine"], ["you want to know why we fit. start at"]),
    ("DI-13A4", "A4", ["large envelope, 16 x 11.7 cm", "small envelope, 11.7 x 8.5 cm", "mini envelope, 8.3 x 5.7 cm",
                       "coupon envelope, 10.2 x 8.9 cm", "inside 12.1 x 8.9 x 3.6 cm", "inside 9.7 x 8.4 x 3.2 cm"],
     ["letter envelope,", " in: fits"]),
    ("DI-13L", "L", ["large envelope, 6 x 4.5 in"], ["letter envelope,"]),
    ("DI-14", "G2B", ["a playful quiz for two, not a scientific test"], []),
    ("DI-15", "G1A", ["i think about the heart this sign brings to us: deep, loyal and passionate"], []),
    ("DI-16", "G1A", [], ["astrologers call it a trine"]),
    ("DI-17", "G1A", ["we can't agree on a plan, and honestly, that's very us"], ["very us. scorpio likes to hold steady"]),
    ("DI-18", "G1A", ["i'll name one thing i can let go of"], ["if we can't agree today"]),
    ("DI-19", "G1A", ["whatever changes around us, one thing doesn't"], ["no matter what changes around us"]),
    ("DI-20", "G1A", ["and let's keep one evening this month for that new thing, no excuses"], []),
    ("DI-21", "G1A", ["it's a hundred small ones kept: being on time, keeping my word, showing up when it matters"], []),
    ("DI-22", "G1A", ["i still replay our first long conversation in my head"], []),
    ("DI-23", "G1A", ["we always end up on the same side again", "we've come through heavier days than this"],
     ["we always find our way back"]),          # No.57 / No.124 kapsam disi (DI-23 onerisi No.38, No.51)
    ("DI-24", "G1A", ["at least one debate about paint colors"], ["arguments about where the couch should go"]),
    ("DI-25", "G1A", ["one day we'll open that cupboard and smile"], ["years from now, we'll find it and remember this exact feeling"]),
    ("DI-26", "G1A", ["and if one of us needs a little time alone to feel steady again, that's okay too"], []),
    ("DI-27", "G1A", ["and still i love hearing your voice"], ["hearing your voice say it"]),
    ("DI-28", "G1A", ["remember that our two signs, pisces and scorpio, share this same sky"], []),
    ("DI-29", "G1A", ["if it's a solar one, please don't look straight at the sun"], []),
    ("DI-30", "G1A", ["being apart is only for now"], []),
    ("DI-31", "G1A", ["every day with you makes me look forward to the next"], []),
    ("DI-32", "G1A", ["wherever we are today, let's agree on a small signal"], []),
    ("DI-33", None, ["thank-you note", "late-night"], ["a thank you note", "late night drive", "a late night talk",
                                                       "half listening", "ten minute walk", "long distance habit",
                                                       "do not disturb tag", "brand new things", "good morning call"]),
    ("DI-34", "G2A", ["good for one hug, any time"], ["anytime"]),
    ("DI-35", None, ['good for one proper "be my valentine?" question'], []),
    ("DI-36", "G2A", ["coupons are used with a smile and honored with a thank you"], []),
    ("DI-37", "G2A", ["hand this over and i'll pick a coupon to surprise you with"], []),
    ("DI-38", "G2B", ["wins one extra coupon of the winner's choice, written on a blank coupon", "use a coupon at a new place"],
     ["wins a prize coupon", "fill in a blank coupon"]),
    ("DI-39", "G1B", ["let's see whose note gets found first"], []),
    ("DI-40", "G1B", ["tell me one thing you'd like us to do more of in the year ahead"], []),
    ("DI-41", None, ["skip the covers and the booklet cover. all other pages have a white or light background"], []),
    ("DI-42", None, ["pisces is the twelfth and last sign of the zodiac"], []),
    ("DI-43", None, ["you often notice each other's moods before a word is said"], []),
    ("DI-44", "G1B", ["our first holiday season together", "where we are now"], []),
    ("DI-45", "G1A", ["73 in january through the year"], []),
    ("DI-46", "G1B", ["a photo of us caught mid-glance"], []),
    ("DI-47", "G1B", ["what should they not miss while they're here?"], []),
    ("DI-50", None, [], ["for from"]),
    ("DI-51", "G2A", ["good for one evening of our favorite slow songs and a long hug"], ["sad songs"]),
    ("DI-52", None, ["good for one letter about what i've learned from you"], ["sincere apology"]),
    ("DI-53", "G2B", ["lie in the grass, watch the clouds and name the shapes you see"], ["pick the one painting you would take home"]),
    ("DI-54", None, ["quick booklet: a cover (pages", "main file: a cover (pages"], []),
    ("DI-55A4", "A4B", ["this file is made for a4, so nothing is cut off"], ["a4 users: the layout is made for a4",
                                                                           "printing on a4? use the a4 file"]),
    ("DI-55L", "LB", ["printing on a4? use the a4 file"], ["a4 users: the layout is made for a4",
                                                          "this file is made for a4"]),
    ("DI-56", "G1A", ["mercury is in retrograde, the perfect excuse to blame the planets"], []),
    ("DI-57", "G1A", ["i'd love more memories of us near water", "we help each other without keeping score",
                      "this year was full of firsts, even the hard ones"], []),
    ("DI-58", "G1A", ["sometimes i replay it on a tired day and it still makes me smile"],
     ["memories like that are what i hold on to when the days get busy", "memories like that keep me going"]),
    ("DI-59", None, ["you need reassurance", "what kind of story do they never get tired of?"],
     ["jealous", "what mystery or true crime story"]),
    ("DI-60", "G1B", ["letter paper: our two signs", "letter paper: our wheel", "letter paper: night letter",
                      "letter paper: water"], ["letter paper: fire", "letter paper: earth", "letter paper: air"]),
    ("DI-61", None, ["born on the first or last day of a sign? sign dates can shift by a day from year to year"], []),
    ("DI-62", "G2B", ["a pisces pick", "a scorpio pick", "two water signs"], []),
    ("DI-63", None, ["no printer? a copy shop can print the pdf from a usb stick or an email"], []),
    ("DI-64A", "G1A", ["also made for pisces & scorpio: love coupons. both include the same our zodiac story booklet"], []),
    ("DI-64B", "G2A", ["also made for pisces & scorpio: open when letters. both include the same our zodiac story booklet"], []),
    ("DI-65", "G2B", ["use a coupon written just for you"], ["use a coupon you wrote yourself"]),
    ("DI-66", "G1A", ["sky note: around january 20, the sun moves into aquarius"],
     ["around january 20, the sun moves from capricorn into aquarius"]),
    ("DI-67", "G2B", ["if our life were a movie"], ["if our life was a movie"]),
]


# DI raporunun 'mevcut' alanindaki eski ifadeler (4+ kelime; duzeltme oncesi pilot PDF'te VAR, yeni PDF'te OLMAMALI).
# Uretildi: 19 Ara, taban = HEAD 9ba36c3 kodundan uretilen PDF'ler (inceleme 1. tur bulgusu 7: 36 kontrolde 'yok' denetimi eksikti).
ESKI_YOK = {
 "DI-02": [
  "one coupon at a time, unless a double up card is played"
 ],
 "DI-03": [
  "can't use a coupon right now? save it for a better day",
  "a rain check means later, not never"
 ],
 "DI-04": [
  "make a little wish for us, then come back inside and tell me what it was",
  "send me your number in the morning, and the wish you made on the brightest one, if you want to share it"
 ],
 "DI-05": [
  "it's short and often cold",
  "tell each other one thing we're looking forward to this spring. cold months go faster with you",
  "notice how the light lasts a little longer each day",
  "while the year warms up",
  "five small adventures for the summer",
  "tell me over something cold to drink",
  "this month feels made for nights in, more blankets",
  "what do you love about winter together?",
  "what do you love about spring with them?",
  "which summer memory do you share?",
  "a packet of lemonade mix"
 ],
 "DI-06": [
  "some of my favorite things in our home are things you made on a whim",
  "i can tell from the way you close a door what kind of day you had",
  "one of my favorite things this year has been coming home to you",
  "even though we see each other every day",
  "name three things you love about our home",
  "come home and tell me everything",
  "i'll have dinner ready",
  "when you come home",
  "go to bed thirty minutes early and just talk in the dark"
 ],
 "DI-07": [
  "the label pages 7-18 and one envelope page for each letter",
  "the label pages and one envelope page",
  "this set holds 144 letters"
 ],
 "DI-09": [
  "slide the booklet into the coupon wallet or the envelope, or lay the coupons in the coupon box"
 ],
 "DI-10": [
  "a herbal tea bag and a soft sleep mask",
  "a pair of fuzzy socks",
  "a mini bottle of something bubbly"
 ],
 "DI-11": [
  "hide a few envelopes around the home with the treasure hunt cards"
 ],
 "DI-12": [
  "start at scorpio, count four signs around the zodiac wheel and you land on pisces. astrology calls that angle a trine, and it shows up when two signs share an element",
  "our signs make a trine, four signs apart",
  "two signs that form a trine",
  "astrologers call it a trine"
 ],
 "DI-13": [
  "letter envelope, 6 x 4.5 in: fits a page folded in four"
 ],
 "DI-15": [
  "i think about the heart this sign brings to us, deep, loyal and passionate"
 ],
 "DI-16": [
  "signs four apart share an element, and they form one corner of a triangle on the wheel"
 ],
 "DI-18": [
  "so here's what i propose: let's each name one thing we can let go of",
  "if we can't agree today, we'll try again tomorrow with fresh eyes"
 ],
 "DI-19": [
  "three things we want to keep exactly as they are, no matter what changes around us"
 ],
 "DI-20": [
  "let's pick one thing to learn together this season, even something silly, like a card game or a recipe",
  "and let's try one new recipe together every sunday this month"
 ],
 "DI-21": [
  "i tell you the truth, even when it's uncomfortable. trust isn't one big promise for me. it's a hundred small ones kept: being on time, telling the truth, showing up when it matters"
 ],
 "DI-22": [
  "here's a secret: you're on my mind far more often than i tell you"
 ],
 "DI-23": [
  "we always find our way back to each other",
  "we always find our way back"
 ],
 "DI-24": [
  "there will be broken things to fix, walls to paint and arguments about where the couch should go"
 ],
 "DI-25": [
  "years from now, we'll find it and remember this exact feeling"
 ],
 "DI-26": [
  "and if one of us needs a little time alone to come back to ourselves, that's okay too"
 ],
 "DI-27": [
  "some nights i think we could hold a whole conversation with our eyes alone, and still i love hearing your voice say it"
 ],
 "DI-28": [
  "when you look up at the stars tonight, remember that pisces and scorpio, our two signs, are up there too, in the same sky"
 ],
 "DI-29": [
  "there's an eclipse today"
 ],
 "DI-30": [
  "being apart never lasts long, and when we see each other again, i'm not letting go for a long time"
 ],
 "DI-31": [
  "every year with you has been better than the one before. i see no reason for that to change now"
 ],
 "DI-32": [
  "before we go in, let's agree on a small signal"
 ],
 "DI-33": [
  "a two second video",
  "plan a ten minute walk",
  "half listening is easy to spot",
  "a thank you note",
  "a late night talk",
  "a late night dinner reservation",
  "a thank you card",
  "a do not disturb tag",
  "three brand new things"
 ],
 "DI-34": [
  "good for one hug, anytime"
 ],
 "DI-35": [
  "good for one proper be my valentine question",
  "good for one i believe in you speech, on demand"
 ],
 "DI-36": [
  "coupons are used with a smile and returned with a thank you"
 ],
 "DI-37": [
  "i pick a coupon for you, and you say yes"
 ],
 "DI-38": [
  "wins a prize coupon of your choice",
  "fill in a blank coupon",
  "use a coupon you wrote yourself"
 ],
 "DI-39": [
  "this week, leave a note for me somewhere i'll find it later. i'll do the same. let's see who wins"
 ],
 "DI-40": [
  "tell me one thing you'd like us to do more of next year"
 ],
 "DI-41": [
  "skip the covers and the booklet cover. every other page has a white background"
 ],
 "DI-42": [
  "pisces is the last sign of the zodiac"
 ],
 "DI-43": [
  "scorpio gives pisces a safe, loyal harbor",
  "you notice each other's moods quickly",
  "you build a safe, private world together"
 ],
 "DI-44": [
  "our first holiday together"
 ],
 "DI-46": [
  "a photo of you two caught mid-glance"
 ],
 "DI-47": [
  "what should they pack?"
 ],
 "DI-51": [
  "evening of sad songs and a long hug afterward"
 ],
 "DI-52": [
  "good for one sincere apology, no excuses"
 ],
 "DI-53": [
  "go to a gallery and pick the one painting you would take home"
 ],
 "DI-54": [
  "quick booklet: cover, rules card and the 30 classic coupons (pages 5-9)",
  "a small booklet main file: a cover, the rules card and the classic coupons"
 ],
 "DI-56": [
  "mercury is in retrograde, so if your phone acts up and plans keep changing, don't take it personally. blame the planets!"
 ],
 "DI-57": [
  "some of my calmest memories of us have water in them somewhere",
  "the way we pass each other the salt without asking",
  "we share chores without a schedule",
  "this year we had firsts of everything: first trip, first fight, first inside joke"
 ],
 "DI-58": [
  "memories like that keep me going when the days get busy. they remind me what matters. sometimes i replay it on a tired day and it still makes me smile"
 ],
 "DI-59": [
  "what mystery or true crime story do they love most?",
  "scorpio loves deeply, and we both know that big love can come with big worry"
 ],
 "DI-65": [
  "use a coupon you wrote yourself"
 ],
 "DI-67": [
  "if our life was a movie, what would it be called?"
 ]
}


def dosyalar(kl, filtre):
    tum = sorted(glob.glob(os.path.join(kl, "*.pdf")))
    if filtre is None:
        return tum
    if filtre == "A4":
        return [y for y in tum if y.endswith("_A4.pdf")]
    if filtre == "L":
        return [y for y in tum if y.endswith("_US_Letter.pdf")]
    if filtre == "A4B":
        return [y for y in tum if y.endswith("_A4.pdf") and "_BONUS_" in y]
    if filtre == "LB":
        return [y for y in tum if y.endswith("_US_Letter.pdf") and "_BONUS_" in y]
    return [y for y in tum if re.search(D[filtre].replace("*", ".*"), os.path.basename(y))]


if __name__ == "__main__":
    kl = sys.argv[1]
    metin = {y: [norm(t) for t in K.sayfa_metinleri(y)] for y in glob.glob(os.path.join(kl, "*.pdf"))}
    sonuc = {}
    for id_, f, var, yok in KONTROL:
        ys = dosyalar(kl, f)
        eksik, kalan = [], []
        for v in var:                                   # her boyda (Letter ve A4) bulunmali
            for boy in ("_A4.pdf", "_US_Letter.pdf"):
                yb = [y for y in ys if y.endswith(boy)]
                if yb and not any(v in s for y in yb for s in metin[y]):
                    eksik.append((v, boy))
        for v in yok:
            for y in ys:
                sy = [i + 1 for i, s in enumerate(metin[y]) if v in s]
                if sy:
                    kalan.append((v, os.path.basename(y), sy[:5]))
        for v in ESKI_YOK.get(id_[:5], []) if id_[:5] == id_ or id_ in ("DI-13A4", "DI-55A4", "DI-64A") else []:
            for y in metin:
                sy = [i + 1 for i, s in enumerate(metin[y]) if v in s]
                if sy:
                    kalan.append((v, os.path.basename(y), sy[:5]))
        sonuc[id_] = dict(PASS=not eksik and not kalan, eksik=eksik, kalan=kalan)
    # DI-17: 'likes to hold steady ... go with the flow' yalniz burclar sayfasinda (No.53'ten cikti)
    for y in [y for y in metin if "OpenWhen" in y and "_MAIN_" in y]:
        sy = [i + 1 for i, s in enumerate(metin[y]) if "likes to hold steady and pisces likes to go with the flow" in s]
        sonuc[f"DI-17 tek yer {os.path.basename(y)[-10:]}"] = dict(PASS=len(sy) <= 1, sayfa=sy)
    # DI-48: yarim sayfa mektuplarda Dear (her mektup sayfasinda 'dear' sayisi = mektup sayisi)
    for y in [y for y in metin if "OpenWhen" in y and "_MAIN_" in y]:
        n_dear = sum(len(re.findall(r"\bdear\b", s)) for s in metin[y])
        n_mek = sum(len(re.findall(r"no\. \d+ of 144", s)) for s in metin[y])
        sonuc[f"DI-48 {os.path.basename(y)[-10:]}"] = dict(PASS=n_dear >= n_mek == 144, dear=n_dear, mektup=n_mek)
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))
    n_f = [k for k, v in sonuc.items() if not v["PASS"]]
    print("FAIL:", n_f, file=sys.stderr)
    sys.exit(1 if n_f else 0)
