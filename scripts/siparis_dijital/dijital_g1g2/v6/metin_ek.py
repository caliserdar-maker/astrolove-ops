# -*- coding: utf-8 -*-
"""Yeni mektuplara ek cumleler (plan boyu: yarim sayfa ~100+, tam sayfa ~160+ kelime; ONERI v6 bolum 1 'toplam mektup metni').
Ek, mektubun SON cumlesinden once eklenir (kapanis cumlesi sonda kalir). Onayli 36 mektuba ek YOK.
Anahtar = an (etiket). Kurallar K6 ile ayni."""

EK = {
    # ---------------- Pisces chapter
    "you need to feel understood": "Some feelings arrive before the words do, and that's fine. I can wait. You never have to make yourself smaller or simpler for me.",
    "you want to make something": "Some of my favorite things in our home are things you made on a whim. They hold a little of you, and I love that.",
    "you've been giving too much": "Watching you look after everyone is one of the reasons I love you. But your kindness should include you too, every single time.",
    "you're near the water": "Some of my calmest memories of us have water in them somewhere: a shore, a lake, a long bath with music. I'd love to make another one soon.",
    "you need a little magic": "Looking at the world this way, slowly and with wonder, is one of my favorite things we share.",
    "your feelings feel too big": "You don't have to explain them or apologize for them. Feeling deeply is part of what makes you so wonderful to love.",
    "you had a strange dream": "Some of the best stories we tell each other start in sleep. Keep a notebook by the bed, and we'll have a whole collection by next year.",
    "you need a soft day": "The world will still be there tomorrow, with all its noise and lists. Today belongs to slow breathing, warm drinks and you.",
    # ---------------- Scorpio chapter
    "you can't let something go": "Feelings this strong usually mean you cared a lot, and that's nothing to be ashamed of. Time softens most things, and I'll stay close while it does.",
    "you need to trust me": "Trust isn't one big promise for me. It's a hundred small ones kept: being on time, telling the truth, showing up when it matters.",
    "you want to start over": "Starting over isn't failing. It's choosing yourself again, with everything you learned along the way still in your pocket.",
    "you want to be alone for a bit": "I'll keep the tea warm for whenever you're ready.",
    "you're feeling jealous": "I would rather hear about a worry early than watch it grow quietly. Nothing you feel is too much to bring to me.",
    "you're chasing a goal": "Write the goal down somewhere you'll see it every day. When you reach it, I want to be the first person you tell.",
    "you're up late thinking": "The night makes everything feel bigger, the worries and the dreams. Morning will sort out which ones deserve your attention.",
    "you're feeling protective of us": "What we have is worth protecting, and I'm grateful we both know it. Let's keep building it slowly and carefully, the way we always have.",
    # ---------------- Under the sky (yeni 4)
    "it's a solstice": "People have marked this day for thousands of years with fires, songs and long meals. Let's mark it our way, with something warm and a little light.",
    "day and night are equal": "Balance doesn't mean everything is equal every day. It means we keep adjusting, kindly, until it feels fair to both of us.",
    "there's a meteor shower": "Bring a blanket, a warm drink and a lot of patience. The best ones always seem to arrive just when you're about to go inside.",
    "there's an eclipse": "Rare things are worth stopping for. I think about that a lot when I look at you across the table on an ordinary evening.",
    # ---------------- Through the year
    "January": "And let's pick one date in the calendar right now, just for us, and protect it from everything else that tries to fill it.",
    "February": "Let's light a candle, make something warm to eat and tell each other one thing we're looking forward to this spring. Cold months go faster with you.",
    "March": "And every evening this month, let's take a short walk, even if it's only around the block, and notice how the light lasts a little longer each day.",
    "April": "Let's plant something small this month, on a windowsill or in the garden, and watch it grow while the year warms up.",
    "May": "Here's an idea: let's make a list of five small adventures for the summer, nothing expensive, just things that make us feel like kids again.",
    "June": "If the weather is kind, let's take a long evening walk and see where it leads.",
    "July": "One more idea: let's choose one thing to stop doing for the rest of the year, something that drains us, and replace it with something that fills us up.",
    "August": "Let's plan a little trip, even a short one, before the month is over. A change of scenery always brings us closer.",
    "September": "And let's try one new recipe together every Sunday this month.",
    "October": "When the weather allows, let's take a long walk and come home to soup.",
    "November": "And let's call someone we haven't spoken to in a while and tell them we're thinking of them. Gratitude grows when we share it.",
    "December": "Let's write our three favorite memories of this year on one piece of paper and keep it somewhere safe.",
    # ---------------- Long distance
    "the time difference feels long": "I like to think that one of us is always awake to keep watch over the other. It makes the hours feel less empty.",
    "you're at the airport": "Buy yourself a treat at the gate, something you wouldn't normally choose. Consider it a gift from me, delivered early.",
    "the countdown is over": "I've rehearsed this moment so many times that I'll probably forget everything I planned to say. That's okay. A hug says it better.",
    "it's your first visit": "I've already cleared space in the closet for you and bought your favorite snacks. Don't tell anyone how long I spent planning that.",
    "a package from me arrives": "Every item in there has a little story. Ask me about any of them, and I'll tell you why I thought of you.",
    "our video call drops": "And while we wait for the internet to forgive us, write down the thing you were about to say so you don't lose it.",
    "you want to hear my voice": "Save a few of my voice messages for days like this. Play one, close your eyes and pretend I'm sitting right beside you.",
    "you see a couple holding hands": "Keep this letter in your pocket for days like this. Your hand can hold it instead, and that's almost the same thing.",
    "you're counting the days": "Every day you cross off is a day closer, and none of them are wasted. We're building something strong, even from far away.",
    "it's a holiday and we're apart": "Send me a photo of your table, your view or your socks. I'll send mine, and we'll make an album of our faraway holidays.",
    "you can't fall asleep without me": "Tomorrow we'll laugh about how hard tonight felt, and one day soon we'll laugh about it while lying next to each other.",
    "we finally live in the same place": "I'm keeping all our old messages, though. They're the story of how we got here, and I never want to forget it.",
    # ---------------- Just for fun
    "you have nothing to do": "You could also make up a story about the two of us as old, wise and very silly people. Tell it to me tonight with sound effects.",
    "it's Friday night": "Tell me one thing from this week you're proud of, and one thing you're leaving behind. Then let's never mention work again until Monday.",
    "you're hungry": "Standing in front of the fridge with the door open also counts as a very normal and acceptable hobby.",
    "you can't pick a movie": "Keep a list on your phone of every film we mention and never watch. Next time, we'll choose from that list in seconds.",
    "you need a dance break": "Bonus challenge: send me a two second video of your best move. I promise to reply with mine, however embarrassing it is.",
    "it's Monday morning": "If it helps, imagine me cheering from the sidelines with a sign that has your name on it in glitter.",
    "you're stuck in traffic": "This is also an excellent time to plan our next weekend, at least in your head. Tell me your best idea when you arrive.",
    "you want a silly challenge": "Whoever completes the most challenges this week gets to choose dessert. I'm feeling competitive already.",
    "you're doing chores": "Every clean dish is a small gift to future you, who will be very grateful. I'm grateful too, for everything you do around here.",
    "you want to play a game": "Keep score on the back of this letter. At the end of the year, we'll see who the real champion of our house is.",
    "you're at the grocery store": "Grab some flowers too, if they're cheap and cheerful. Every home looks better with fresh flowers in it.",
    "you're getting ready to go out": "Drink some water between the fun, and make sure you have a way to get home safely. That's my only rule.",
    # ---------------- Tough days II
    "you feel overwhelmed": "It's okay if the list doesn't get finished today. You are not a machine, and nobody who loves you expects you to be one.",
    "you miss home": "Tell me a story from home tonight, a smell, a sound, a street. I'd love to know that place the way you do.",
    "you doubt yourself": "Doubt usually shows up right before we grow. That's not a sign you're failing. It's a sign you're stretching.",
    "you're angry with me": "Being upset with each other doesn't mean anything is broken. It means we care enough to want things to be right.",
    "you're waiting for news": "Whatever happens, you are not the result you're waiting for. You're the person I love either way.",
    "you can't stop worrying": "If a worry keeps coming back, let's look at it in daylight, side by side. Worries shrink when they are shared.",
    "someone hurt your feelings": "If you want to, we can make a plan for what to say next time. If you don't, we can simply let it go together.",
    "you've lost someone": "Tell me about them whenever you want. I would love to learn who they were and why they mattered so much to you.",
    "you feel stuck": "You've moved through stuck places before, even when you couldn't see the way out at the time. This one isn't different.",
    "you made a mistake": "If someone else was affected, a simple and honest apology usually goes further than you think. I can help you find the words.",
    "you're burned out": "Let's look at your week together and find two hours that belong only to you. Then let's guard them like treasure.",
    "you feel left out": "The right people make room for you without being asked. I'll always save you a seat, wherever I am.",
    # ---------------- You two (tam sayfa)
    "you want to know why we understand each other": "I think that's why our quiet evenings feel so full. We don't need to fill every silence, because the silence is already full of us.",
    "we need to say something out loud": "If talking feels hard, we can write it down and swap papers. Whatever it takes, I'd rather know than guess.",
    "the mood between us feels heavy": "And if one of us needs a little time alone to come back to ourselves, that's okay too. We always find our way back.",
    "you need a safe place": "I'll keep the door open and the kettle ready. Whatever kind of day it was, there is a place here that is only for us.",
    "we can't agree on a plan": "Over time I've learned that your way often shows me something new, and I hope mine does the same for you.",
    "something in our life is changing": "Let's write down three things we want to keep exactly as they are, no matter what changes around us.",
    "one of us needs to bend": "Thank you for every time you've bent for me. I see it, even when I don't say so, and I want to do the same for you.",
    "you want to know why we fit": "Fitting together doesn't mean we're the same. It means our differences make room for each other.",
    "things feel easy between us": "I know easy seasons don't last forever, and that's okay. Remembering this one will help us through the harder ones.",
    "we're in a rut": "Even the comfortable routine is something we built together, and I love it. I just want to add a few new pages to it.",
    "you want to see our wheel": "Add today's date at the bottom. Years from now, we'll find it in a drawer and remember drawing it at the kitchen table.",
    "you want the letter only we could have": "No one else has our particular mix of daydreams and depth. I wouldn't trade it for anything.",
    # ---------------- Milestones
    "we move in together": "And if we ever argue about where the couch goes, let's remember tonight and laugh.",
    "you start a new job": "Remember that it takes time to feel at home anywhere new. In a few months, you'll be the one showing someone else where the coffee is.",
    "it's our first year together": "Every anniversary from now on will have this one underneath it, the first brick in something we're building.",
    "you graduate": "Keep a photo from today somewhere you'll see it on hard days. It's proof of what you can do.",
    "we take our first trip together": "And when we come home, let's print a few photos and stick them on the fridge, so the trip keeps going a little longer.",
    "you finish something big": "Make a note of how you feel right now. The next time you doubt yourself, read it again.",
    "we bring home a pet": "I think our pet already knows that it landed in the luckiest home in the world.",
    "you move to a new city": "Send me photos of the little things: your new door, your street sign, the view from your window. I want to picture where you are.",
    "we meet each other's families": "Before we go in, let's agree on a small signal, like a squeeze of the hand, that means: come and rescue me.",
    "you start a new decade": "Every year with you has been better than the one before. I see no reason for that to change now.",
    "we get the keys to our first home": "I'll carry the first box in, and you carry the second. That feels like a good way to start.",
    "it's been five years": "Thank you for growing with me and for staying curious about who I'm becoming. I'm still curious about you too.",
    # ---------------- Love and us
    "you want to know why I chose you": "And if you ever forget, read this again. The list only grows longer, never shorter.",
    "we're getting older together": "I'm looking forward to every new wrinkle, as long as they come from laughing with you.",
    "you wonder what I see in you": "I hope that one day you look in the mirror and see exactly what I see. Until then, I'll keep telling you.",
    "you want to know when I fell for you": "Some days I still fall for you all over again, usually when you're doing something ordinary and don't know I'm watching.",
    "you need a reminder of our promises": "Promises aren't just words we say once. They're things we choose again every morning, and I choose them with you.",
    "we haven't had time for each other": "The world will always want more of our time. Let's make sure we keep some for ourselves.",
    "you want to know my favorite memory of us": "Memories like that keep me going when the days get busy. They remind me what matters.",
    "you want to dream about our future": "Whatever happens, I'm glad that my dreams always seem to have you in them somewhere.",
    "you want to know what I'm thankful for": "If I made a list every day, it would never repeat, because you give me new reasons all the time.",
    "you want to know what home means to me": "Thank you for making every place we've lived feel safe and warm. That's your gift, not the building's.",
    "it's an ordinary day": "Years from now, I think we'll look back and realize these ordinary days were the best ones of all.",
    "you want to know how I'd describe us": "However you'd describe us, I hope the word \"lucky\" is somewhere in it. That's how I feel.",
}


# Ekin yeri: verilen cumleden ONCE (cumlenin basi, tam bir kez bulunmali); "SON" = en sona; yoksa son cumleden once.
KONUM = {
    "you've been giving too much": "Today, keep some", "you're near the water": "Stop for a minute.",
    "you need a little magic": "Go and find three", "you need to trust me": "If something is worrying you",
    "you want to start over": "You don't have to tear", "you want to be alone for a bit": "Take the time you need.",
    "you're feeling jealous": "Talk to me about what", "you're chasing a goal": "And whenever you need someone",
    "you're feeling protective of us": "Nothing outside our door",
    "you want to know why we understand each other": "But I also want to promise",
    "we need to say something out loud": "Water that doesn't move", "the mood between us feels heavy": "Heavy feelings are real",
    "you need a safe place": "Our home, our small private", "something in our life is changing": "We'll get through this",
    "one of us needs to bend": "Bending isn't losing.", "things feel easy between us": "SON",
    "we're in a rut": "SON", "you want to see our wheel": "Keep this drawing.",
    "you want the letter only we could have": "Keep this letter for the nights",
    "it's a solstice": "Let this be a small turning", "day and night are equal": "Take a minute tonight",
    "there's a meteor shower": "Count how many you see.", "there's an eclipse": "So stop for a moment too.",
    "February": "SON", "March": "SON", "June": "SON", "August": "SON", "November": "SON", "July": "SON", "September": "SON",
    "December": "Then let's make a wish", "April": "April has a reputation", "you want to know why we fit": "Whenever you wonder why we fit",
    "the time difference feels long": "Leave me a message", "you're at the airport": "Safe travels, my love.",
    "the countdown is over": "Now put this down", "it's your first visit": "But if you're tired",
    "a package from me arrives": "I wish I could have delivered", "you see a couple holding hands": "SON",
    "you're counting the days": "Make your own list", "you can't fall asleep without me": "Try this:",
    "we move in together": "Tonight, let's leave", "you start a new job": "Be kind to yourself this week.",
    "it's our first year together": "Thank you for this year.", "you graduate": "Wherever you go from here",
    "we take our first trip together": "This is the first of many", "you finish something big": "And when you're ready for the next",
    "we bring home a pet": "Our home just got louder", "you move to a new city": "I believe this move",
    "we meet each other's families": "If someone asks an awkward", "you start a new decade": "Today, forget the big",
    "we get the keys to our first home": "Let's start a tradition", "it's been five years": "Let's celebrate with something special",
    "you have nothing to do": "Bonus points", "it's Friday night": "If we're together, you pick",
    "you're hungry": "And if you're grumpy", "you can't pick a movie": "Grab a blanket and",
    "you need a dance break": "Three minutes of dancing", "it's Monday morning": "Tonight I'll ask how",
    "you're stuck in traffic": "And remember: you'll get there", "you want a silly challenge": "Life is too serious",
    "you're doing chores": "If we live together", "you're at the grocery store": "And if you see something",
    "you're getting ready to go out": "And when you come home", "you feel overwhelmed": "Ask for help with one",
    "you miss home": "I'll try to be a little", "you doubt yourself": "Write down one thing you did",
    "you're angry with me": "I'm sorry for my part", "you're waiting for news": "Call me the moment you know.",
    "you can't stop worrying": "Now do one kind thing", "someone hurt your feelings": "Let's do something comforting",
    "you've lost someone": "You don't have to go through", "you feel stuck": "And talk to me about it.",
    "you made a mistake": "I still think you're wonderful.", "you're burned out": "Let me take something off",
    "you feel left out": "Let's make our own plan", "you want to know why I chose you": "I'm not planning to stop.",
    "we're getting older together": "So here's to every year", "you wonder what I see in you": "I see you. All",
    "you want to know when I fell for you": "SON", "you need a reminder of our promises": "So here I am, coming back.",
    "we haven't had time for each other": "I want to know how you really", "you want to know my favorite memory of us": "Now it's your turn.",
    "you want to dream about our future": "Grab a pen and write", "you want to know what I'm thankful for": "Most of all, I'm thankful",
    "you want to know what home means to me": "So when people ask", "it's an ordinary day": "So today, let's notice",
    "you want to know how I'd describe us": "If someone asked me to describe",
}


def ekle(etiket, govde):
    """Eki KONUM'daki cumleden once (yoksa son cumleden once; "SON" ise en sona) ekler. Bulunamazsa HATA."""
    ek = EK.get(etiket)
    if not ek:
        return govde
    import re
    k = KONUM.get(etiket)
    if k == "SON":
        return govde.rstrip() + " " + ek
    if k:
        if govde.count(k) != 1:
            raise ValueError(f"ek konumu bulunamadi ya da birden cok: {etiket}: {k}")
        i = govde.index(k)
        return govde[:i] + ek + " " + govde[i:]
    cumleler = re.split(r"(?<=[.!?])\s+", govde.strip())
    return " ".join(cumleler[:-1] + [ek, cumleler[-1]])


# Tam sayfa mektuplar (You two, Milestones, Love and us) icin ikinci ek: EK'in hemen arkasina eklenir (plan ~160+ kelime).
EK2 = {
    "you want to know why we understand each other": "Some nights I think we could hold a whole conversation with our eyes alone, and still I love hearing your voice say it.",
    "we need to say something out loud": "The words don't have to be perfect. Clumsy and honest is better than polished and hidden, every single time.",
    "the mood between us feels heavy": "We could also try a small reset: a glass of water, a deep breath, five minutes outside, then we start the evening again.",
    "you need a safe place": "You can bring anything here: the worry you think is silly, the tears you don't understand, the joke that only works at midnight.",
    "we can't agree on a plan": "And let's keep one day a month that has no plan at all, and see where we end up when neither of us is in charge.",
    "something in our life is changing": "When you feel unsteady, hold my hand a little tighter, and I'll do the same. That's how we'll know we're still together in it.",
    "one of us needs to bend": "Next time it might be you, and that's okay too. Taking turns is part of how we look after each other.",
    "you want to know why we fit": "I see it in the small things: the way we pass each other the salt without asking, the way we both laugh at the same wrong moment.",
    "things feel easy between us": "Let's write down three small things that make our days run so smoothly, so we can find our way back to them when life gets busy.",
    "we're in a rut": "Let's start tonight with something tiny: a new song with dinner, a different spot on the couch, a question we've never asked each other.",
    "you want to see our wheel": "If you like, color our two slices and draw a tiny star at each end of our line.",
    "you want the letter only we could have": "I think about that language when we're apart, and it always makes me want to come home sooner.",
    "we move in together": "Let's choose one thing for our new home together this month, something small that is ours and not just yours or mine.",
    "you start a new job": "If the first week feels long, remember that you only need to get through one day at a time. I'll be counting them with you.",
    "it's our first year together": "I want to keep learning you, year after year, and I want to keep letting you learn me.",
    "you graduate": "And don't worry about having every answer about the future yet. The people I admire most figured it out step by step.",
    "we take our first trip together": "Whatever happens, the best souvenir from this trip will be the stories we'll keep telling each other for years.",
    "you finish something big": "Take a long breath, look at what you made and let yourself feel proud without rushing to the next thing.",
    "we bring home a pet": "Years from now, we'll tell the story of this first day and laugh at how nervous and excited we both were.",
    "you move to a new city": "Every street you learn and every face you start to recognize is a small step toward feeling at home again.",
    "we meet each other's families": "Remember that they love the person you love. That already puts you on the same side.",
    "you start a new decade": "Let's make a short list of things you want this decade to hold, and let's check it together on your next birthday.",
    "we get the keys to our first home": "Whatever we add to this place over the years, the most important thing has already arrived: us.",
    "it's been five years": "Let's write down five favorite moments, one from each year, and read them aloud.",
    "you want to know why I chose you": "I chose you on the good days and on the days when nothing went right, and I'd choose you again tomorrow.",
    "we're getting older together": "I promise to keep making you laugh, even when our knees complain and our music becomes old music.",
    "you wonder what I see in you": "When you doubt yourself, borrow my eyes for a moment. They see someone worth loving.",
    "you want to know when I fell for you": "",
    "you need a reminder of our promises": "We don't have to be perfect to keep them. We just have to keep showing up.",
    "we haven't had time for each other": "If we need to, let's put it in the calendar like an important meeting, because it is one.",
    "you want to know my favorite memory of us": "Sometimes I replay it on a tired day and it still makes me smile.",
    "you want to dream about our future": "Dreams like these make the ordinary days feel like they're leading somewhere good.",
    "you want to know what I'm thankful for": "I'm also thankful for the version of me that exists because of you: kinder, braver and happier.",
    "you want to know what home means to me": "Home is also the feeling of being missed when I'm gone and welcomed when I come back.",
    "it's an ordinary day": "If we're lucky, we'll have thousands of days just like this one, and I plan to enjoy every single one.",
    "you want to know how I'd describe us": "Maybe one day we'll write our own short description together and hang it on the wall.",
}
_ekle1 = ekle


def ekle(etiket, govde):
    if etiket in EK2:
        EK[etiket] = EK[etiket].rstrip() + " " + EK2[etiket] if not EK[etiket].endswith(EK2[etiket]) else EK[etiket]
    return _ekle1(etiket, govde)
