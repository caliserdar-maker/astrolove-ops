# -*- coding: utf-8 -*-
"""v6 burc / eslesme verisi (ONERI v6 bolum 2.1). Bir kez yazilir, 78 cifte dagilir.
PILOT: yalniz PISCES ve SCORPIO burclari, Water-Water element eslesmesi, fixed-mutable nitelik eslesmesi, 4 mesafe (trine)
ve PISCES_SCORPIO cift kaydi yazildi. Eksik kayit MetinEksik verir (sessizce bos gecmez).
Hitap yonu (v6 2.1): burc metinleri 'we / us' diliyle; hediyeyi hangi burcun verdigi bilinmez.
Kurallar (K6): cinsiyetsiz, kehanet yok ('you will', 'destined', 'meant to be', 'the stars say'), siralama yok
('easiest', 'best match'), uyum puani yok, uzun / orta tire yok."""


class MetinEksik(KeyError):
    pass


# ---------------------------------------------------------------- 12 burc temel bilgisi (78 cift icin gerekli; yaygin bilgi)
# element, nitelik, yonetici gezegen (modern; geleneksel ayri). Kaynak: yaygin bati astrolojisi tablosu.
TEMEL = {
    "ARIES": ("Fire", "Cardinal", "Mars", None), "TAURUS": ("Earth", "Fixed", "Venus", None),
    "GEMINI": ("Air", "Mutable", "Mercury", None), "CANCER": ("Water", "Cardinal", "the Moon", None),
    "LEO": ("Fire", "Fixed", "the Sun", None), "VIRGO": ("Earth", "Mutable", "Mercury", None),
    "LIBRA": ("Air", "Cardinal", "Venus", None), "SCORPIO": ("Water", "Fixed", "Pluto", "Mars"),
    "SAGITTARIUS": ("Fire", "Mutable", "Jupiter", None), "CAPRICORN": ("Earth", "Cardinal", "Saturn", None),
    "AQUARIUS": ("Air", "Fixed", "Uranus", "Saturn"), "PISCES": ("Water", "Mutable", "Neptune", "Jupiter"),
}
SIRA = ["ARIES", "TAURUS", "GEMINI", "CANCER", "LEO", "VIRGO", "LIBRA", "SCORPIO", "SAGITTARIUS", "CAPRICORN",
        "AQUARIUS", "PISCES"]
# Burc sezonu baslangici (ay, gun): zengin_ortak.BURC tarih araligiyla ayni kaynak (yila gore 1 gun kayabilir).
SEZON_BAS = {"ARIES": (3, 21), "TAURUS": (4, 20), "GEMINI": (5, 21), "CANCER": (6, 21), "LEO": (7, 23), "VIRGO": (8, 23),
             "LIBRA": (9, 23), "SCORPIO": (10, 23), "SAGITTARIUS": (11, 22), "CAPRICORN": (12, 22), "AQUARIUS": (1, 20),
             "PISCES": (2, 19)}

# ---------------------------------------------------------------- burc kayitlari
SIGNS = {
    "PISCES": dict(
        ozellik=["dreamy", "kind", "creative"],
        sever=["music", "art and color", "being near water", "romantic gestures", "quiet time to dream", "a good story"],
        tarz="Pisces shows love through small, tender gestures: a song sent at the right moment, a note left on a pillow, "
             "a hand that finds yours without being asked.",
        profil="Pisces is the last sign of the zodiac, a water sign ruled by Neptune, traditionally Jupiter. Its symbol is "
               "two fish swimming in opposite directions, tied together. People with Pisces energy tend to be gentle, "
               "imaginative and quick to feel what others feel. They often love music, art and any place near water. "
               "They need softness, patience and a little room to dream.",
        sevmek=["Listen to the feeling behind the words, not only the words.", "Make space for quiet, dreamy time.",
                "Share music, art or a story you think they would love.", "Be gentle in disagreements; harsh words linger.",
                "Remember the small romantic details. They notice every one."],
        hediye=["a vinyl record", "a watercolor set or a sketchbook", "a day trip to the sea or a lake",
                "a soft blanket and a novel"],
        # 12 mektup: 4'u onayli (zengin_mektup.BURC + MEVSIM), 8 yeni
        etiket_eski=["you need to dream a little", "you want a love song", "you need some quiet time"],
        mektup_yeni={
            "you need to feel understood": (
                "You need to feel understood, so let me try. Pisces feels everything, the big things and the tiny "
                "things most people walk right past, and that is part of our story too: a feeling doesn't need a "
                "reason to be real. You don't have to explain yourself to me. Tell me what it feels like instead, "
                "and I'll listen without fixing or rushing. If you can't find the words, sit next to me and we'll "
                "find them together. I'm on your side."),
            "you want to make something": (
                "You want to make something, so make it. Pisces is the sign of artists and daydreamers, and that "
                "creative streak lives in our home too: there's always a song half written or a drawing in the "
                "margin. Grab whatever is close: a pen, a camera, a pan, a guitar. Don't worry about making it good. "
                "Make it yours. When you're done, show me, even if you think it's silly. I love seeing what comes "
                "out of that beautiful imagination."),
            "you've been giving too much": (
                "You've been giving too much again. Pisces has a big, generous heart, and in our home that "
                "generosity is everywhere: we pour ourselves into everyone else. Today, keep some for yourself. Say "
                "no to one thing. Eat something you love, slowly. Take a long shower and let the water carry off the "
                "day. You're allowed to receive care too. Let me start: whatever you need tonight, it's yours. Just "
                "ask."),
            "you're near the water": (
                "You're near the water. Pisces is a water sign, and for the two of us, water always feels like a "
                "little bit of home. Stop for a minute. Listen to it, whether it's waves, a river or just rain on a "
                "window. Breathe in time with it. Think of everything you'd like to let float away and imagine it "
                "drifting off. Then think of one thing you want to keep, and keep it. I'd like to be that thing."),
            "you need a little magic": (
                "You need a little magic, and Pisces knows exactly where to find it: in the ordinary things most "
                "people stop noticing. Once you start looking, it's everywhere. Light through a glass of water. A "
                "song that starts at the perfect moment. A stranger's kindness. Go and find three small pieces of "
                "magic today, and write them down. Tonight, tell me about them. I'll tell you mine, and you'll be in "
                "all three."),
            "your feelings feel too big": (
                "Your feelings feel too big right now. Pisces reminds us that a heart can run deep and wide. Big "
                "feelings are not a weakness. They are part of loving well. But big feelings can be tiring, so let's "
                "give them some room. Write them down without stopping, or cry if you need to, or put on a song that "
                "matches the mood and let it play all the way through. When the wave passes, I'll be here, steady "
                "and close."),
            "you had a strange dream": (
                "You had a strange dream, didn't you? Pisces is the sign of dreams, and our nights can be full of "
                "strange stories. Write yours down before it fades, every odd detail. Then read it to me in your "
                "most dramatic voice. We'll decide what it means, or that it means nothing at all and was just your "
                "brain having fun. Either way, I want to hear it. Your mind is my favorite place to visit."),
            "you need a soft day": (
                "You need a soft day. No sharp edges, no rushing, no big decisions. Pisces understands that some "
                "days are for being gentle, and so do we. Wear your coziest clothes. Choose soft food, soft music "
                "and soft light. Cancel what you can. If someone asks what you did today, the answer is: I was kind "
                "to myself. That's more than enough. I'll bring the blanket."),
        },
        kupon=["Good for one aquarium afternoon, a Pisces favorite", "Good for one playlist made just for you, a Pisces favorite",
               "Good for one candlelit bath, a Pisces favorite", "Good for one sketchbook afternoon in the park, a Pisces favorite",
               "Good for one art class for two, a Pisces favorite", "Good for one rainy day in with old films, a Pisces favorite",
               "Good for one live music night, a Pisces favorite", "Good for one lazy morning of daydreaming, a Pisces favorite",
               "Good for one afternoon writing a song together, a Pisces favorite", "Good for one boat ride, a Pisces favorite",
               "Good for one bedtime story read aloud, a Pisces favorite", "Good for one poem written just for you, a Pisces favorite"],
        randevu=["Go to a planetarium show and lie back under the dome", "Write a short story together, one sentence each",
                 "Visit a botanical garden and give a name to your favorite tree", "Go to a gallery and pick the one painting you would take home"],
        hafta=["Pisces-inspired task: send me a song that matches your mood today, no explanation needed.",
               "Pisces-inspired task: find water this week, a fountain, a pond, a bath, and spend five quiet minutes with it."],
        sezon_ek="Pisces season starts this month, our dreamy, gentle stretch of the year. Let's give it room: more music, more art, "
                 "and at least one evening near water.",
        sezon_son="Pisces season ends this month, so let's squeeze in one more dreamy evening: candles, a slow song and "
                  "nowhere else to be.",
        mevsim2="Happy {ad} season! Every year, when the sun moves into {ad}, I think about the heart this sign brings to "
                "us, {ozellik}. Those are some of my favorite things about our story. Let's mark the season with something {ad} "
                "would love, like {sever}. Happy {ad} season, my love.",
        icine={"you need to feel understood": "a list of feeling words", "you want to make something": "a pack of colored pencils",
               "you've been giving too much": "a bath salt sachet", "you're near the water": "a smooth stone",
               "you need a little magic": "a tiny glass bead", "your feelings feel too big": "a soft hair tie or a ribbon",
               "you had a strange dream": "a dream journal page", "you need a soft day": "a pair of fuzzy socks",
               "it's Pisces season": "a fish-shaped charm or sticker", "you need to dream a little": "a postcard of a dream destination",
               "you want a love song": "a song title written on a slip of paper", "you need some quiet time": "a lavender sachet"},
        soru={"you need to feel understood": ["What feeling of theirs do you understand without words?", "How can you show you are listening?", "What do they need when feelings run high?"],
              "you want to make something": ["What have they made that you treasure?", "What could you create together?", "What would you love them to make next?"],
              "you've been giving too much": ["Whom do they take care of?", "How can you take care of them?", "What should they say no to?"],
              "you're near the water": ["Which water place do you love together?", "What would you let float away?", "What do you want to keep?"],
              "you need a little magic": ["Where do you see magic in your days?", "What small wonder did they show you?", "What tiny surprise could you plan?"],
              "your feelings feel too big": ["How can you help them hold big feelings?", "What do you admire about their deep heart?", "What song fits their mood?"],
              "you had a strange dream": ["What is the strangest dream they have told you?", "What do you dream about together?", "What would you put in a dream for them?"],
              "you need a soft day": ["What does a soft day look like for them?", "What can you cancel for them?", "What soft treat do they love?"],
              "it's Pisces season": ["What do you love about the Pisces in your story?", "How will you celebrate this season?", "What Pisces habit makes you smile?"],
              "you need to dream a little": ["What dream do you share?", "Where would you go in a dream day?", "What dream of theirs do you believe in?"],
              "you want a love song": ["Which song is yours?", "What song reminds you of them?", "Where would you dance to it?"],
              "you need some quiet time": ["How can you give them quiet?", "Where is their calm place?", "What can wait while they rest?"]},
        test=["Which song would they play on repeat this month?", "Which body of water would they pick for a day out?",
              "What did they daydream about most recently?", "Which film makes them cry every time?"],
        hazine=["Pisces clue: look near something that holds water, a vase, a glass or a watering can:",
                "Pisces clue: look near the music, a speaker, a record or a radio:"],
    ),
    "SCORPIO": dict(
        ozellik=["deep", "loyal", "passionate"],
        sever=["honest talks", "a little mystery", "time alone together", "a good secret", "late nights", "a goal worth chasing"],
        tarz="Scorpio shows love through loyalty and depth: full attention, honest words and the kind of trust that is "
             "built slowly and kept for good.",
        profil="Scorpio is the eighth sign of the zodiac, a water sign ruled by Pluto, traditionally Mars. Its symbol is the "
               "scorpion. People with Scorpio energy tend to be intense, private and deeply loyal. They often love honest "
               "conversation, a little mystery and long nights that turn into deep talks. They need trust, privacy and "
               "someone who doesn't flinch when things get real.",
        sevmek=["Be honest, even when it's hard. They can tell anyway.", "Respect their privacy and their need for alone time.",
                "Give your full attention. Half listening is easy to spot.", "Keep the secrets you're trusted with.",
                "Show up consistently. Trust grows from steady little proofs."],
        hediye=["a mystery novel or a puzzle box", "a journal with a lock", "a late night dinner reservation",
                "a dark chocolate tasting box"],
        etiket_eski=["you need an honest talk", "you want to know a secret", "you need to feel close to me"],
        hitap_duzelt={"you need to feel close to me": [("Scorpio is the sign of deep feelings, and that is exactly how I feel about you.",
                                                        "Scorpio is the sign of deep feelings, and with a Scorpio in our story, I know how deep love can go.")]},
        mektup_yeni={
            "you can't let something go": (
                "You can't let something go. Scorpio feels things all the way down, and we both know that letting go "
                "isn't as simple as people say. So don't force it today. Write it down, every bit of it, as honestly "
                "as you can. Then fold the paper and put it away. You don't have to forgive or forget tonight. You "
                "only have to set it down for a while. I'll help you carry what's left."),
            "you need to trust me": (
                "You need to know you can trust me. Scorpio gives trust slowly and keeps it for good, and trust is "
                "something we never take lightly. So here it is in writing: I'm loyal to you. I keep your secrets. I "
                "tell you the truth, even when it's uncomfortable. If something is worrying you, ask me directly. "
                "I'll answer directly. That's a promise, and I keep my promises."),
            "you want to start over": (
                "You want to start over. Scorpio knows a lot about endings and new beginnings, and we have seen "
                "together how strong a fresh start can be. You don't have to tear everything down. Start with one "
                "thing: a habit, a room, a way of talking to yourself. Let the old version go with thanks. I can't "
                "wait to meet the new version, though honestly, I'm quite fond of this one too."),
            "you want to be alone for a bit": (
                "You want to be alone for a bit, and that's completely okay. Scorpio knows the value of time alone, "
                "and in our story, space has never meant distance. Take the time you need. Close the door, put on "
                "something you love and don't explain. I'll be right here when you come out, with no questions and "
                "no hurt feelings. Just a warm hello and maybe a snack."),
            "you're feeling jealous": (
                "You're feeling jealous, and you're brave for admitting it, even just to this letter. Scorpio loves "
                "deeply, and we both know that big love can come with big worry. Here's what I want you to know: "
                "there is no one else in the place you hold in my heart. Talk to me about what you're feeling, "
                "without blame on either side. I'll listen. Then let me show you, again, where I stand."),
            "you're chasing a goal": (
                "You're chasing a goal, and I love watching you do it. Scorpio is focused and determined, and once "
                "we decide something, we don't give up easily. Keep going. Remember to rest between the big pushes. "
                "Celebrate the small steps, not only the finish line. And whenever you need someone to believe in "
                "you out loud, I'm right here. I already know you can do it."),
            "you're up late thinking": (
                "You're up late thinking. Scorpio loves the quiet of the night, when everything feels more honest, "
                "and some of our best talks happen after midnight. If your thoughts are running in circles, write "
                "them down and leave them for the morning. If they're good thoughts, save one for me. Tomorrow I "
                "want to hear what kept you awake. Now try to rest."),
            "you're feeling protective of us": (
                "You're feeling protective of us. Scorpio guards the people it loves fiercely, and with a Scorpio in our "
                "story, loyalty runs through everything we do. Thank you for yours. Let's protect us together: with honest talks, "
                "time set aside just for us and kindness when we're tired. Nothing outside our door gets to decide how "
                "we feel about each other. We do. And I choose us."),
        },
        kupon=["Good for one escape room for two, a Scorpio favorite", "Good for one deep talk with phones off, a Scorpio favorite",
               "Good for one mystery date, all planned by me, a Scorpio favorite", "Good for one night in, just us two, a Scorpio favorite",
               "Good for one murder mystery movie night, a Scorpio favorite", "Good for one late night drive, a Scorpio favorite",
               "Good for one secret shared, a Scorpio favorite", "Good for one hour of total privacy, a Scorpio favorite",
               "Good for one candlelit dinner after dark, a Scorpio favorite", "Good for one puzzle solved together, a Scorpio favorite",
               "Good for one true answer to any question, a Scorpio favorite", "Good for one night of true crime podcasts, a Scorpio favorite"],
        randevu=["Go to a late-night comedy show", "Visit a museum's strangest room and invent its hidden story",
                 "Visit a 24-hour diner after midnight and order something new", "Do a blind taste test of five snacks and guess each one"],
        hafta=["Scorpio-inspired task: tell me about a moment this year when you felt really seen.",
               "Scorpio-inspired task: plan an evening where we only talk about the future."],
        sezon_ek="Scorpio season starts this month, our deep, honest stretch of the year. Let's give it room: long talks, late nights "
                 "and one evening that stays a secret between us.",
        sezon_son="Scorpio season ends this month. Before it does, let's have one more late, honest talk that runs past "
                  "midnight.",
        mevsim2="Happy {ad} season! Every year, when the sun moves into {ad}, I think about the heart this sign brings to "
                "us, {ozellik}. Those are some of my favorite things about our story. Let's mark the season with something {ad} "
                "would love, like {sever}. Happy {ad} season, my love.",
        icine={"you can't let something go": "a slip of paper to write it on", "you need to trust me": "a small padlock charm",
               "you want to start over": "a blank page for a new plan", "you want to be alone for a bit": "a do not disturb tag",
               "you're feeling jealous": "a note with my promise in it", "you're chasing a goal": "a progress chart",
               "you're up late thinking": "a small night light", "you're feeling protective of us": "a matching pair of charms",
               "it's Scorpio season": "a tiny dark candle", "you need an honest talk": "two tea bags",
               "you want to know a secret": "a sealed envelope with a secret", "you need to feel close to me": "a photo of us close together"},
        soru={"you can't let something go": ["What would you help them set down?", "How do you show patience with them?", "What comfort can you offer?"],
              "you need to trust me": ["What promise can you make?", "How do you show loyalty?", "What secret have you kept for them?"],
              "you want to start over": ["What fresh start do they want?", "What do you love about the old version?", "What could you begin together?"],
              "you want to be alone for a bit": ["How do you give them space?", "What will you do while they rest?", "How do you welcome them back?"],
              "you're feeling jealous": ["What reassurance do they need?", "Where do they stand in your heart?", "How can you talk without blame?"],
              "you're chasing a goal": ["What goal are they chasing?", "How do you cheer them on?", "How will you celebrate the small steps?"],
              "you're up late thinking": ["What do you talk about after midnight?", "What thought would you share with them?", "How do you help them rest?"],
              "you're feeling protective of us": ["How do you protect your relationship?", "What do you guard together?", "What do you choose every day?"],
              "it's Scorpio season": ["What do you love about the Scorpio in your story?", "How will you celebrate this season?", "Which Scorpio trait do you admire?"],
              "you need an honest talk": ["What do you want to say honestly?", "How do you listen without rushing?", "Where do you have your best talks?"],
              "you want to know a secret": ["What secret could you share?", "What do they not know about how you feel?", "When did you know you loved them?"],
              "you need to feel close to me": ["What makes you feel close?", "Where is your favorite spot together?", "What do you feel for them right now?"]},
        test=["What mystery or true crime story do they love most?", "Which secret spot would they choose for a quiet night?",
              "What is the one question they always want answered honestly?", "Which goal are they quietly chasing right now?"],
        hazine=["Scorpio clue: look somewhere dark and hidden, inside a drawer or behind a door:",
                "Scorpio clue: look where secrets are kept, near a journal, a box or a locked thing:"],
    ),
}

# ---------------------------------------------------------------- element eslesmesi (10): yalniz Water-Water yazildi
ELEMENT = {
    ("Water", "Water"): dict(
        paragraf="Two water signs: you feel things deeply and often understand each other without many words.",
        guclu=["You notice each other's moods quickly.", "You build a safe, private world together."],
        mektup={
            "you want to know why we understand each other": (
                "You want to know why we understand each other so easily. Here's my answer: we're both water signs. "
                "Water fills whatever space it's given, and that's how it feels with you. You notice when I'm tired "
                "before I say a word. I can tell from the way you close a door what kind of day you had. Some people "
                "need to explain everything to feel known. We often don't. A look across the room, a hand on a shoulder, "
                "a pause before an answer, and we get it. I don't take that for granted. It's rare to feel this "
                "understood. But I also want to promise you something: I won't rely only on reading you. I'll ask. I'll "
                "listen. Because even two water signs can misread a wave now and then, and you deserve to be heard in "
                "words too. So tell me, how are you, really?"),
            "we need to say something out loud": (
                "We need to say something out loud. As two water signs, we're good at feeling things and sometimes less "
                "good at saying them. We hint, we wait, we hope the other one picks it up. Most of the time we do. But "
                "not always. So this letter is a gentle push. If something has been sitting in your chest, unsaid, "
                "let's say it. Not to argue, just to let it out into the air where we can both look at it. I'll go "
                "first if it helps: I sometimes worry that I don't tell you enough how much you mean to me. There. That "
                "was easy and hard at the same time. Now your turn. Whatever it is, big or small, I'm ready to hear it. "
                "Water that doesn't move gets heavy. Let's keep ours moving."),
            "the mood between us feels heavy": (
                "The mood between us feels heavy. As two water signs, we soak up each other's feelings, and sometimes "
                "we soak up too much. One of us has a bad day and suddenly we're both sinking. That's the downside of "
                "being this connected. So let's try something. Let's name it. Is it yours, mine or both? Let's say "
                "what it is in one sentence each, without blaming. Then let's do one thing to let the air back in: open "
                "a window, take a walk, put on music that doesn't match the mood at all. Heavy feelings are real, but "
                "they're like weather. They move through. We don't have to drown in them together. We can hold hands "
                "and wait for the clear sky. It always comes. I love you on heavy days too."),
            "you need a safe place": (
                "You need a safe place. As two water signs, we both need somewhere to rest where we don't have to be "
                "strong or put together. I want to be that place for you. A place where you can cry without "
                "explaining, laugh at the wrong moment and say the strange thought out loud. Here's what I promise: "
                "what you tell me stays with me. When you're tired, I won't ask you to be anything else. When you're "
                "hurting, I won't try to rush you through it. And when you need quiet, I'll give it to you without "
                "feeling shut out. Our home, our small private world, is where we can both let our guard down. Come "
                "in, take off your shoes, sit close. You're safe here. You always are with me."),
        },
        kupon=["Good for one rainy walk under a single umbrella", "Good for one evening of feelings talk, no fixing allowed",
               "Good for one evening of sad songs and a long hug afterward", "Good for one quiet day where we barely speak and it's perfect",
               "Good for one swim together, pool, lake or sea", "Good for one movie that makes us both cry"],
        randevu=["Visit a waterfall or a river and bring a thermos of something warm", "Share your favorite childhood stories by candlelight",
                 "Make a vision board for your year from old magazines", "Cook a pot of soup together from scratch",
                 "Make a memory box and fill it with keepsakes from your story", "Write a letter to your future selves and hide it at home",
                 "Draw a mood map of your week in colors and compare", "Hold a tea tasting at home with five different teas",
                 "Go to a harbor at dusk and watch the lights come on", "Watch the rain from a cafe window and invent stories about passersby",
                 "Make hot cocoa and drink it outside under a blanket", "Try a guided meditation together, then share what you felt"],
        soru={"you want to know why we understand each other": ["What do you understand about them without words?", "When did a look say everything?", "What do you still want to ask them?"],
              "we need to say something out loud": ["What have you been meaning to say?", "What feeling do you hint at most?", "How can you make saying things easier?"],
              "the mood between us feels heavy": ["What lifts the mood for you two?", "How can you let the air back in?", "What do you want them to know on heavy days?"],
              "you need a safe place": ["What makes your home feel safe?", "What can they always tell you?", "How do you let your guard down together?"]},
        icine={"you want to know why we understand each other": "a photo of you two caught mid-glance",
               "we need to say something out loud": "a blank card for the unsaid thing",
               "the mood between us feels heavy": "a small packet of seeds for a new start",
               "you need a safe place": "a tiny house charm"},
    ),
}

# ---------------------------------------------------------------- nitelik eslesmesi (6): yalniz Fixed-Mutable yazildi
# Roller koddan: {fixed_sign} ve {mutable_sign} cift burclarindan (K1).
NITELIK = {
    ("Fixed", "Mutable"): dict(
        paragraf="{fixed_sign} likes to hold steady and {mutable_sign} likes to go with the flow, so together you balance "
                 "staying power with flexibility.",
        guclu=["One of you keeps the plan steady while the other keeps it flexible."],
        mektup={
            "we can't agree on a plan": (
                "We can't agree on a plan, and honestly, that's very us. {fixed_sign} likes to hold steady and "
                "{mutable_sign} likes to go with the flow. One of us wants the details settled and the other wants to see "
                "how the day feels. That's not a problem. It's a balance, and we're good at it when we remember that. "
                "So here's my offer: you pick the first half of the day, I pick the second, and we meet in the middle "
                "for dinner. Or we flip a coin and laugh about it. The plan matters less than the person I'm making it "
                "with. I'd rather have a messy day with you than a perfect one without you. And if we end up doing "
                "something neither of us planned, even better. Some of our best days started exactly like that."),
            "something in our life is changing": (
                "Something in our life is changing. Change hits each of us differently. {mutable_sign} tends to adapt "
                "quickly, already curious about what comes next. {fixed_sign} tends to hold on tighter, needing time to "
                "feel safe again. Neither way is wrong. In fact, we need both. One of us helps us move, the other helps "
                "us stay grounded while we do. So let's be patient with each other's speed. If you're the one rushing "
                "ahead, look back and offer a hand. If you're the one holding on, say what you need to feel steady. "
                "We'll get through this the way we always do: together, a little unevenly, but together. Whatever "
                "changes around us, one thing doesn't. I'm still here, and I'm still yours."),
            "one of us needs to bend": (
                "One of us needs to bend, and today, I'd like it to be me. As {fixed_sign} and {mutable_sign}, we have "
                "different instincts. One digs in, one flows around. Both can be strengths, and both can be stubborn in "
                "their own way. Love isn't about who wins. It's about who we become together. So here's what I propose: "
                "let's each name one thing we can let go of in this situation, and one thing that really matters to "
                "us. Then let's protect the thing that matters and drop the rest. If we can't agree today, we'll try "
                "again tomorrow with fresh eyes. Bending isn't losing. It's how trees survive storms. And we're "
                "planning to stand together for a very long time."),
        },
        kupon=["Good for one day where we each pick one surprise activity",
               "Good for one spontaneous outing, decided in five minutes or less",
               "Good for one cozy routine night, exactly the way you like it"],
        soru={"we can't agree on a plan": ["How do you two make plans?", "What compromise works best for you?", "Which unplanned day was the best?"],
              "something in our life is changing": ["How do you each handle change?", "What helps them feel steady?", "What do you promise to keep the same?"],
              "one of us needs to bend": ["What could you let go of?", "What matters most to you both?", "When did bending bring you closer?"]},
        icine={"we can't agree on a plan": "a coin to flip", "something in our life is changing": "a small compass",
               "one of us needs to bend": "a pipe cleaner bent into a heart"},
    ),
}

# ---------------------------------------------------------------- mesafe (0-6): yalniz 4 (trine) yazildi
# {sayim}: kod uretir: "Start at {bas}, count {n} signs around the zodiac wheel and you land on {son}." (K1)
ACI_AD = {0: "a conjunction", 1: "a semi-sextile", 2: "a sextile", 3: "a square", 4: "a trine", 5: "a quincunx", 6: "an opposition"}
MESAFE = {
    4: dict(
        paragraf="Your signs sit four signs apart on the zodiac wheel. Astrology calls that angle a trine, and it shows up "
                 "when two signs share an element.",
        guclu=["Things often flow between you without much effort."],
        mektup={
            "you want to know why we fit": (
                "{sayim} Astrology calls that angle a trine, and it shows up when two signs share an element. I don't "
                "need a chart to know we fit, though. I knew it the first time we talked for hours and it felt like ten "
                "minutes. There's an ease between us that I don't find anywhere else. We can be silly or serious, loud "
                "or quiet, and it all works. That doesn't mean everything is always simple. We still have our bad days "
                "and our small misunderstandings. But even then, there's a feeling underneath it all that says: this is "
                "right, keep going. I trust that feeling. Whenever you wonder why we fit, look at the wheel, count the "
                "four signs, and then look at me. I'll be smiling, because I already know."),
            "things feel easy between us": (
                "Things feel easy between us lately, and I want to stop and notice it. Our signs make a trine, four signs "
                "apart on the zodiac wheel, an angle astrologers connect with things flowing naturally. Whether or not "
                "you believe in that, you have to admit we flow. We finish each other's sentences. We share chores "
                "without a schedule. We can sit in silence for an hour and it feels like a conversation. Easy isn't "
                "the same as boring, and it isn't something we should take for granted. It's built from a thousand "
                "small kindnesses we give each other every day. So thank you for every one of yours. Let's keep "
                "choosing this ease on purpose, and celebrate it tonight with something simple and good."),
            "we're in a rut": (
                "We might be in a bit of a rut. When things flow as smoothly as they do for two signs that form a trine, "
                "it's easy to slip into the same routine: same dinner, same show, same "
                "weekend. Comfort is lovely. But I miss a little surprise too. So let's shake things up this week. "
                "Let's each come up with one thing we've never done together, write it on a scrap of paper and swap. "
                "No vetoes allowed, unless it involves skydiving. Let's take a different road home, eat somewhere new, "
                "stay up later than usual. A little newness keeps the easy feeling from turning into autopilot. I want "
                "to keep discovering you. After all this time, I'm sure there's still more to find."),
            "you want to see our wheel": (
                "You want to see where we are on the zodiac wheel, so draw it with me. Make a circle and divide it into "
                "twelve slices, like a pizza, one slice for each sign in zodiac order. Write our two signs in their "
                "slices, then draw a line between them. You should find our signs {mesafe_n} slices apart. Signs four apart share an element, and they form one corner of a triangle on "
                "the wheel. Astrologers call it a trine. I like thinking of us as part of a shape that holds together. "
                "Keep this drawing. Put it somewhere we'll see it. It's a small map of us, and I'd follow it anywhere."),
        },
        kupon=["Good for one easy evening with zero plans and zero chores",
               "Good for one day of trying three brand new things together",
               "Good for one evening of telling the story of how we met, both versions"],
        soru={"you want to know why we fit": ["When did you first feel that you fit?", "What feels easy between you?", "What do you trust about the two of you?"],
              "things feel easy between us": ["What small kindness do they give every day?", "What do you never take for granted?", "How will you celebrate the ease?"],
              "we're in a rut": ["What have you never tried together?", "What routine could you shake up?", "What surprise would they love?"],
              "you want to see our wheel": ["Where are your signs on the wheel?", "What shape do you two make?", "Where will you keep your drawing?"]},
        icine={"you want to know why we fit": "two puzzle pieces that fit", "things feel easy between us": "a small bell",
               "we're in a rut": "a slip of paper with a brand new idea", "you want to see our wheel": "a paper circle cut into twelve slices"},
    ),
}

# ---------------------------------------------------------------- cift kayitlari (78): yalniz PISCES_SCORPIO yazildi
PAIRS = {
    "PISCES_SCORPIO": dict(
        giris="Pisces and Scorpio are both water signs, so a lot of what you share never needs to be said out loud. "
              "Pisces brings the daydreams, the soft music and a kindness that notices everything. Scorpio brings the "
              "loyalty, the late-night honesty and a love that runs deep. Together you make a quiet, steady kind of magic.",
        guclu=["Pisces softens Scorpio's guard; Scorpio gives Pisces a safe, loyal harbor.",
               "You both value emotional honesty over small talk.",
               "Your shared imagination turns ordinary nights into something private and special."],
        nazik="Both of you can go quiet when hurt. Agree on a small signal that means: I need to talk, even if I can't start.",
        etiket="you want the letter only we could have",
        mektup=(
            "This is the letter only we could have. Somewhere between a Pisces daydream and a Scorpio secret, there's "
            "us. I love the way Pisces in our story softens the hard edges of a long day, how a song or a little note "
            "can change the whole mood of a room. I love the way Scorpio in our story holds on, loyal and fierce, "
            "never letting a hard moment push us apart. We're both water, so we feel things deeply, sometimes too "
            "deeply. But we also know how to come back to each other. A look. A hand. A late night talk that starts "
            "with nothing and ends with everything. We're the quiet couple in the corner who seems to have a whole "
            "language of our own, and we do. Keep this letter for the nights when you forget how rare this is. Then "
            "come find me, and let's speak that language again."),
        kupon="Good for one night of music and secrets, just the two of us",
        icine="a small vial of sea water or a seashell",
        soru=["What makes your Pisces and Scorpio mix special?", "What is your private language?", "What do you want to remember on hard nights?"],
    ),
}

# Ayni burclu cift ('two of a kind') sablonu: pilotta gerekmedi, yazilmadi.
SAME_SIGN = {}


def burc(k):
    if k not in SIGNS:
        raise MetinEksik(f"burc metni yazilmadi: {k}")
    return SIGNS[k]


def element(a, b):
    e = tuple(sorted([TEMEL[a][0], TEMEL[b][0]]))
    if e not in ELEMENT:
        raise MetinEksik(f"element eslesmesi yazilmadi: {e}")
    return ELEMENT[e]


def nitelik(a, b):
    n = tuple(sorted([TEMEL[a][1], TEMEL[b][1]]))
    if n not in NITELIK:
        raise MetinEksik(f"nitelik eslesmesi yazilmadi: {n}")
    return NITELIK[n]


def mesafe(a, b):
    i, j = SIRA.index(a), SIRA.index(b)
    d = min((i - j) % 12, (j - i) % 12)
    if d not in MESAFE:
        raise MetinEksik(f"mesafe metni yazilmadi: {d}")
    return d, MESAFE[d]


def cift(anahtar):
    if anahtar not in PAIRS:
        raise MetinEksik(f"cift kaydi yazilmadi: {anahtar}")
    return PAIRS[anahtar]
