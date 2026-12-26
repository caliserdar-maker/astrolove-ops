"""G1 Open When ZENGIN: hazir yazilmis mektuplar (Merkez karari 18 Ara 2026, rapor v1 bolum 6 madde 1).
Her etiket icin kisa, sicak, sade Ingilizce mektup; istege bagli kullanilir (bos mektup kagitlari setde kalir).
Kurallar: cinsiyet zamiri yok (you / I / we), tescilli ad yok, urunun sunmadigi vaat yok, uzun / orta tire yok.
Burca ozel mektuplar su an yalniz ornek cift (PISCES, SCORPIO) icin yazildi; 78 cifte gecmeden kalan 10 burc yazilir
(eksik burcta mektup() MektupEksik verir, sessizce bos gecmez)."""
import zengin_ortak as Z


class MektupEksik(KeyError):
    pass


KLASIK = {
    "you miss me": "I miss you too. Right now I'm probably doing something ordinary and wishing you were next to me. "
                   "Think of the last time we laughed together. That feeling is still here, waiting for you. "
                   "Being apart never lasts long, and when we see each other again, "
                   "I'm not letting go for a long time.",
    "you can't sleep": "Can't sleep? Let's slow everything down. Get comfortable, take three deep breaths and let your shoulders drop. "
                       "Think of a place where we were happy and quiet, and stay there for a moment. You don't have to solve "
                       "anything tonight. Tomorrow can wait. I'm sending you a calm, sleepy hug. Good night, my love.",
    "it's our anniversary": "Happy anniversary. Another year of us, and I still choose you every single day. I love the big moments "
                            "we've had, but I love the small ones even more: the inside jokes, the late talks, the way you look at me "
                            "when you think I don't notice. Thank you for this year. I can't wait to see what the next one brings.",
    "you need a laugh": "Here is your official permission to laugh. Remember the time we laughed so hard we couldn't breathe? I still "
                        "smile when I think about it. Now make the silliest face you can, look in the mirror and imagine me making it "
                        "back at you. If that didn't work, come find me and ask for my worst joke. It works every time.",
    "you're feeling sad": "I'm sorry you're feeling sad. You don't have to pretend to be okay, not with me. Let yourself feel it, then "
                          "be gentle with yourself: a warm drink, a soft blanket, your favorite song. Sad days pass, even when they "
                          "feel long. You are loved exactly as you are, on good days and on hard ones. I'm right here.",
    "you're stressed": "Stop for one minute. Put your hand on your chest, take a slow breath in, then a slower breath out. Do it again. "
                       "You are doing more than you give yourself credit for. Pick one small thing you can finish today and let the "
                       "rest wait. You don't have to carry everything at once. I believe in you, and I'm proud of how hard you try.",
    "you need a hug": "This letter is a hug. Hold it close for a moment and imagine my arms around you, holding on a little longer "
                      "than usual. If I were there, I would hug you until you started laughing and told me to let go. Keep this "
                      "letter for the days when you need one, and save the real hug for the next time we see each other.",
    "it's your birthday": "Happy birthday! Today is all about you, and I hope you feel celebrated from the moment you wake up. I'm so "
                          "glad you were born, and even more glad that you're in my life. This year I wish you easy mornings, big "
                          "laughs and lots of reasons to be proud. Eat the cake, make the wish, and know that I love you.",
    "we just had a fight": "If you're reading this, we just had a fight. I want you to know that I still love you, even right now. "
                           "A fight doesn't change how I feel about us. Let's both take a breath and give it a little time. When "
                           "we're ready, let's talk and really listen to each other. We're on the same team, always. I'm sorry for "
                           "my part in it.",
    "you feel lonely": "You're not as alone as you feel right now. Somewhere, I'm thinking about you, probably more than you know. "
                       "Call someone who makes you smile, step outside for a few minutes, or just read this letter again. Lonely is "
                       "a feeling, not the truth. The truth is that you are loved, and you are never really on your own.",
    "you need motivation": "You can do this. I've seen you handle hard things before, and you came out stronger every time. Start "
                           "small: one step, one task, one hour. Progress is still progress, even when it's slow. When you finish, "
                           "celebrate it, then tell me about it. I'm your biggest fan, and I'm cheering for you every step of the way.",
    "you want to know how much I love you": "More than I can fit on this page. I love you in the big moments and in the quiet, "
                                            "ordinary ones. I love your laugh, the way you think, and how you make every day "
                                            "better just by being in it. If you ever doubt it, read this again. Then come find "
                                            "me, and I'll tell you in person.",
    "you had a bad day": "Bad day? I'm sorry. Let's leave it behind. Take off your shoes, get something warm to drink and put on "
                         "something comfy. Today doesn't get to decide how you feel about yourself. Tomorrow is a fresh start, and "
                         "you'll handle it well. For now, you're allowed to rest. I love you, on the bad days too.",
    "you're sick": "Oh no, you're sick. Please rest, drink lots of water and let yourself do nothing for a while. Your only job right "
                   "now is getting better. I'd love to bring you soup, fix your blanket and sit with you while you nap. Get "
                   "well soon. I miss the cheerful, healthy you, but I love every version.",
    "it's a rainy day": "It's raining, so let's make it cozy. Grab a blanket, make a warm drink and listen to the rain for a minute. "
                        "Rainy days are perfect for a good book, a long movie or a nap with no alarm. Save me a spot under "
                        "the blanket. When the rain stops, step outside and take a deep breath of that fresh air for me.",
    "you're happy": "You're happy, and that makes me happy too. Stop for a second and notice this moment: what you see, how you feel, "
                    "who you're with. I want you to remember it. Tell me all about it when we talk, every little detail. Your "
                    "happiness is one of my favorite things in the world.",
    "you're nervous": "Feeling nervous just means this matters to you, and that's a good thing. Take a deep breath and remember how "
                      "ready you are. You don't need to be perfect. You only need to show up and be yourself, and that is more than "
                      "enough. Whatever happens, I'm already proud of you, and I can't wait to hear how it went.",
    "you can't stop thinking about me": "Good, because I can't stop thinking about you either. Maybe we're thinking of each other "
                                        "at the same time right now. Smile, because I'm probably smiling too. Send me a message "
                                        "and tell me what you were thinking. Then read this again and know that you're on my "
                                        "mind more often than you'd guess.",
    "it's Valentine's Day": "Happy Valentine's Day. You are the best part of every day, not just this one. Thank you for loving me, "
                            "for your patience, your laugh and all the little things you do without being asked. Today I hope you "
                            "feel as loved as you make me feel. Be my Valentine, this year and every year.",
    "it's the holidays": "Happy holidays! I love this time of year with you: the lights, the food, the long cozy evenings. Whatever "
                         "we're doing and wherever we are, being with you is my favorite tradition. Take a moment today to rest and "
                         "enjoy it. Thank you for another year of us. Here's to many more holidays together.",
    "you want to remember our first date": "Do you remember our first date? I remember being nervous, and then not nervous at "
                                           "all, because talking to you felt so easy. I remember not wanting the night to end. "
                                           "Think about what you remember most, and tell me next time we talk, so we can compare "
                                           "notes. I'm so glad that night happened.",
    "you're proud of yourself": "You should be proud. You worked for this, and I saw how much effort you put in, even on the days it "
                                "was hard. Take a moment to really enjoy it. Don't rush to the next thing yet. I'm so proud of you, "
                                "and I can't wait to celebrate with you. Tell me everything!",
    "you feel like giving up": "Please don't give up yet. You are stronger than this moment, even if it doesn't feel that way. Rest "
                               "if you need to, but don't quit. Think about how far you've already come. You don't have to do it "
                               "all today, just the next small step. I believe in you completely, and I'm here to help you carry it.",
    "you need a smile": "Here's a little list of things that make me smile: your laugh, the way you say my name, the way you get "
                        "excited about small things, and you reading this right now. I hope one of those made you smile too. If "
                        "not, think of our silliest moment together. There it is. That's the smile I love.",
}

# Burca ozel etiketlerin mektuplari (Z.BURC[...]['etiket'] ile ayni anahtarlar). Yalniz ornek cift: PISCES, SCORPIO.
BURC = {
    "PISCES": {
        "you need to dream a little": "Go ahead and dream a little. Pisces is the sign of dreamers, and with a Pisces in our story, "
                                      "dreaming comes naturally to us. Picture a day you would love to live, then tell me "
                                      "about it, every detail. Maybe one day we'll make it real together. Dreams look softer "
                                      "and brighter when we share them.",
        "you want a love song": "This letter comes with a song. Pick a love song that reminds you of us, put it on and listen with "
                                "your eyes closed. Pisces loves music and the feelings it brings, so let it fill the room. Think of "
                                "me at the best part. Next time we're together, let's play it again and dance, even if it's just "
                                "in the hallway.",
        "you need some quiet time": "Take some quiet time. You deserve it. Pisces knows that a calm, quiet moment can fix more than "
                                    "we think. Turn off your phone, find a cozy spot and let your mind float for a while. There's "
                                    "nothing you need to do right now. I'll be here when you're ready to talk. Until then, rest "
                                    "and be gentle with yourself.",
    },
    "SCORPIO": {
        "you need an honest talk": "You need an honest talk, so here I am. Scorpio is the sign of deep, honest talks, and with a "
                                   "Scorpio in our story, let's leave nothing unsaid. Whatever is on your mind, you can tell me. I'll listen without "
                                   "rushing, and I'll be honest back. Let's put our phones away, sit close and talk it through. "
                                   "We always find our way back to each other.",
        "you want to know a secret": "Here's a secret: you're on my mind far more often than I tell you. Scorpio loves "
                                     "a little mystery, so here's one more. The next time we're together, ask me about the moment "
                                     "I knew I loved you. I'll tell you everything.",
        "you need to feel close to me": "Imagine I'm right next to you, holding your hand. Scorpio is the sign of deep "
                                        "feelings, and that is exactly how I feel about you. Put your hand on your heart. That "
                                        "steady beat is how sure I am about us. Wherever you are right now, nothing about "
                                        "how I feel is far away.",
    },
}

# Gokyuzu etiketleri (Z.ASTRO_ETIKET); {a} {b} cift burc adlari.
ASTRO = {
    "there's a full moon": "There's a full moon tonight. Go outside or find a window and look up. It's the same moon I can see, "
                           "so in a way we're looking at it together. A full moon is a good time to let go of something heavy. "
                           "Make a little wish for us, then come back inside and tell me what it was.",
    "Mercury is in retrograde": "Mercury is in retrograde, so if your phone acts up and plans keep changing, don't take it "
                                "personally. Blame the planets! Slow down, double-check the small stuff and be patient with "
                                "yourself. And if we have a silly misunderstanding in the next few weeks, let's laugh it off. Nothing in the "
                                "sky can mix us up for long.",
    "you look up at the stars": "When you look up at the stars tonight, remember that {a} and {b}, our two signs, are up there too, "
                                "in the same sky. People have looked up at those stars and made wishes for thousands of years. "
                                "Make one for us. I'll be looking up too, thinking of you.",
    "you see a shooting star": "You saw a shooting star! That means you get a wish, so make it a good one. Don't tell anyone, not "
                               "even me, or it won't count. I hope it comes true. And if it's about us, I think it already has a "
                               "pretty good chance.",
    "there's a new moon": "There's a new moon tonight, the perfect time for a fresh start. Think of one small thing you'd like to "
                          "begin: a habit, a plan, a dream. Write it down and keep it somewhere safe. I'll be cheering for you. "
                          "Let's check in when the moon is full again and see how far you've come.",
    "you want to make a wish": "Make a wish. Close your eyes, take your time and wish for something you really want. Then do one "
                               "small thing today that brings it a little closer. Wishes work better with a bit of help. If "
                               "your wish needs me, you know where to find me.",
    "the night sky is clear": "The night sky is clear tonight, so grab a jacket and step outside. Find the brightest star you can "
                              "see and give it a name, one that only we will know. Breathe in the cool air and enjoy how quiet "
                              "it is. Moments like this are small, but they're the ones I want to share with you.",
    "you need a little cosmic luck": "Here's a little cosmic luck, sent straight from me. Whatever you're facing, the stars are "
                                     "on your side today, and so am I. Take a deep breath, stand tall and go for it. And when "
                                     "it works out, I want to hear all about it.",
}

# Ayni burclu cift (ornek LEO_LEO): "{a} and {b}, our two signs" yerine
ASTRO_AYNI = {
    "you look up at the stars": "When you look up at the stars tonight, remember that {a}, the sign we share, is up there too, "
                                "in the same sky. People have looked up at those stars and made wishes for thousands of years. "
                                "Make one for us. I'll be looking up too, thinking of you.",
}

# Burc mevsimi ("it's <Burc> season"): iki burcun her biri icin ayni sablon, burcun kendi ozellikleriyle.
MEVSIM = ("It's {ad} season! Every year, when the sun moves into {ad}, I think about what makes this sign special: "
          "{ozellik}. I see those things in us, and I love them. Let's celebrate this season with something {ad} would "
          "love, like {sever}. Happy {ad} season, my love.")


def mektup(etiket, a, b):
    """Etiketin hazir mektubu. a, b: cift burclari (ANAHTAR, buyuk harf)."""
    if etiket in KLASIK:
        return KLASIK[etiket]
    if etiket in ASTRO:
        metin = ASTRO_AYNI.get(etiket, ASTRO[etiket]) if a == b else ASTRO[etiket]
        return metin.format(a=Z.BURC[a]["ad"], b=Z.BURC[b]["ad"])
    for s in (a, b):
        d = Z.BURC[s]
        if etiket == f"it's {d['ad']} season":
            return MEVSIM.format(ad=d["ad"], ozellik=d["ozellik"], sever=d["sever"][0])
        if etiket in d["etiket"]:
            if s not in BURC or etiket not in BURC[s]:
                raise MektupEksik(f"{s} icin hazir mektup yazilmadi: {etiket}")
            return BURC[s][etiket]
    raise MektupEksik(f"hazir mektup yok: {etiket}")
