# -*- coding: utf-8 -*-
"""G1 Open When v6: burctan bagimsiz (generic) metinler (ONERI_G1G2_ICERIK_20261218_v6 bolum 3; KARARLAR_20261218_81 pilot).
Kurallar (K6): Ingilizce, cinsiyetsiz (you / I / we), kehanet ve siralama yok, uzun / orta tire yok, tescilli ad yok.
Mevcut 24 klasik ve 8 gokyuzu mektubu zengin_mektup.py'den gelir (onayli metin, degismez); burada yalniz yeniler var.
Yazim: 18 Ara 2026, pilot (Pisces & Scorpio). Sure olcumu RAPOR_G1G2_PILOT_20261218.md'de."""

# ---------------------------------------------------------------- Under the sky: 4 yeni (8'i zengin_mektup.ASTRO)
GOKYUZU_YENI = {
    "it's a solstice": (
        "Today is a solstice, a turning point in the year. Wherever you are, the light is about to change direction, a "
        "little more or a little less of it each day from now on. I like that the sky keeps its rhythm no matter what "
        "is going on down here. Let this be a small turning point for you too. Leave one worry behind with the old "
        "light and carry one good thing into the new season. I'll carry mine, and mine is you."),
    "day and night are equal": (
        "Today is an equinox, one of the two days a year when day and night are almost exactly the same length. It is "
        "the sky's way of finding balance, and it made me think of us. Some days you carry more and some days I do, but "
        "it evens out, because we keep showing up for each other. Take a minute tonight to notice the light fading. "
        "Then tell me one thing you need more of and one thing you need less of. Let's balance it together."),
    "there's a meteor shower": (
        "There's a meteor shower tonight. Find the darkest spot you can, give your eyes a few minutes to adjust and "
        "look up. Be patient. They come when you stop expecting them, a quick bright line and then gone. Count how "
        "many you see. If I'm with you, I'll probably miss half of them because I'll be looking at you instead. If "
        "I'm not, send me your number in the morning, and the wish you made on the brightest one, if you want to share it."),
    "there's an eclipse": (
        "There's an eclipse today. For a little while, the sun, the moon and the earth line up and the light does "
        "something strange and beautiful. Please don't look straight at the sun. Watch the shadows instead, or the "
        "sky changing color. People have stopped what they were doing to watch eclipses for as long as there have "
        "been people. So stop for a moment too. Let the rest of the day wait, and think of how lucky we are that our "
        "paths lined up as well."),
}

# ---------------------------------------------------------------- Through the year (OPEN IN <ay>)
# {sezon}: kod uretir (o ayin burc sezonu, BURC tarihleri; K1). {ek}: ciftin sezon ayinda burc verisinden ek paragraf.
AYLAR = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
         "November", "December"]
AY_MEKTUP = {
    "January": (
        "Happy January. The year is brand new and nothing is written on it yet. {sezon} I don't need big resolutions "
        "from you. I just want more ordinary days with you: slow coffee, long walks, the same jokes. Pick one small "
        "thing you'd like to try this year and tell me, so I can cheer for you all the way to December."),
    "February": (
        "Hello, February. It's short and often cold, so let's make it cozy. {sezon} This month is full of hearts in "
        "every shop window, but I don't need a holiday to tell you that I love you. I love you on gray Tuesdays and "
        "rushed mornings too. Let's plan one warm evening in, just us."),
    "March": (
        "It's March, and the light is changing. {sezon} The days feel a little lighter, and so do I when I think "
        "about you. This month, let's clear out one thing we've been putting off together, a closet, a plan, an old "
        "worry, and make room for something new. Then let's celebrate with a treat."),
    "April": (
        "Happy April. {sezon} April has a reputation for sudden rain, so keep an umbrella close and a good mood "
        "closer. If the weather surprises us, we'll stay in and make pancakes. If it's sunny, let's go somewhere "
        "green and walk without a plan. Either way, I'm glad I get to spend another season with you."),
    "May": (
        "Hello, May. {sezon} Everything is blooming, and I keep noticing how much we've grown too. Let's eat outside "
        "at least once this month, even if it's just sandwiches on the steps. And let's take one photo of us that "
        "isn't posed, the kind we'll laugh at in ten years and love anyway."),
    "June": (
        "It's June. {sezon} The days are long here, or short if you live on the other side of the world, but either "
        "way this is a month for staying up a little too late. Let's find one evening to watch the sky change color. "
        "Bring a blanket. I'll bring snacks and my full attention."),
    "July": (
        "Happy July. {sezon} We're halfway through the year, a good moment to look back. What surprised you so far? "
        "What made you proud? Tell me over something cold to drink. I'll go first: one of my favorite things this "
        "year has been coming home to you, and that list keeps growing."),
    "August": (
        "Hello, August. {sezon} This month feels like the last deep breath before everything gets busy again. So "
        "let's not rush it. Let's have one lazy day with no list at all. Sleep in, wander, eat when we're hungry. "
        "You work so hard. You deserve a day that asks nothing of you."),
    "September": (
        "It's September, the month that always feels like a fresh start. {sezon} New notebooks, new routines, new "
        "plans. Let's pick one thing to learn together this season, even something silly, like a card game or a "
        "recipe. I love being a beginner with you. You make even the clumsy parts fun."),
    "October": (
        "Happy October. {sezon} This month feels made for nights in, more blankets and more "
        "time to talk. Let's make a list of three cozy things we want to do before the year runs out, and start "
        "with the first one this week. I'll make the tea."),
    "November": (
        "Hello, November. {sezon} It's a good month for gratitude, so here's mine: thank you for your patience, your "
        "laugh, and the way you make hard days easier. Write down three things you're thankful for this year, and "
        "I'll do the same. Let's read them to each other over dinner."),
    "December": (
        "It's December, the last page of the year. {sezon} Before it ends, let's remember it properly. Our best "
        "day, our funniest moment, the hard thing we got through. Then let's make a wish for next year together. "
        "Whatever it brings, I'm glad I get to meet it with you."),
}

# ---------------------------------------------------------------- Long distance (yarim sayfa, ~100)
UZAK = {
    "the time difference feels long": (
        "Right now our clocks don't match, and I know how strange that feels. When you're having lunch, I might be "
        "dreaming, and when I'm ready to talk, you might be asleep. But the distance between our time zones is only "
        "numbers. The way I feel about you doesn't have a time zone. Look at your clock, add or take away the hours, "
        "and picture what I'm doing. Whatever it is, part of my mind is on you. Leave me a message before you sleep. "
        "It's the first thing I want to read."),
    "you're at the airport": (
        "You're at the airport, which means you're on your way somewhere, maybe even to me. Airports are funny "
        "places: so many hellos and goodbyes in one building. Find a seat, get something to drink and breathe. If "
        "you're coming to me, I'm probably already counting the minutes and checking your flight too often. If "
        "you're leaving me, I'm already missing you, but I'm also proud of us for making this work. Safe travels, "
        "my love. Send me a message when you land."),
    "the countdown is over": (
        "The countdown is over. All those days we crossed off, all those nights we said just a few more weeks, and "
        "now here we are. I want you to keep this letter as proof that we did it. The waiting was hard, and you "
        "were braver than you know. Now put this down, because I'd rather you spend the next few minutes looking at "
        "me than reading. We have a lot of hugs to catch up on, and I plan to start immediately."),
    "it's your first visit": (
        "Welcome! This is your first visit, and I've been planning it in my head for weeks. I want to show you my "
        "favorite street, the place with the best coffee and the view I always think of when I miss you. But if "
        "you're tired from the trip, we can skip all of it and stay in. The only part of the plan that matters is "
        "that you're here. Make yourself at home, because when you're with me, you are home."),
    "a package from me arrives": (
        "A package from me just arrived. I hope it made it in one piece and that the tape didn't fight you too "
        "hard. Everything inside was chosen while I was thinking of you, which is most of the time anyway. I wish "
        "I could have delivered it myself and watched your face. Since I couldn't, please send me a photo or call "
        "me while you open the rest. I want to know which thing made you smile first."),
    "our video call drops": (
        "The video call dropped again, didn't it? Right in the middle of something important, probably. Technology "
        "is wonderful until it freezes on your funniest face. Don't let it ruin your mood. Grab a drink, try again "
        "in a minute, and if the connection is still bad, let's switch to a plain old phone call. I don't need to "
        "see you to feel close to you. Hearing your voice is enough. And for the record, the frozen face was cute."),
    "you want to hear my voice": (
        "You want to hear my voice, so read this one out loud and imagine it's me talking. I'd say something "
        "ordinary, like asking about your day, and then I'd say your name the way I always do. Then I'd tell you "
        "that the distance is temporary and we are not. If reading it yourself isn't the same, call me, any time, "
        "even if I'm busy. Especially if I'm busy. A minute of your voice fixes my whole day."),
    "you see a couple holding hands": (
        "You just saw a couple holding hands, and it made you miss mine. I know that feeling. Here's what I want "
        "you to do: put your hand flat on this page, the way you'd hold it against a window. Now imagine my hand "
        "on the other side. Silly? Maybe. But one day soon we'll be the ones walking down the street, hands "
        "together, getting in everyone's way. Until then, keep a spot free for me."),
    "you're counting the days": (
        "You're counting the days, and so am I. Here's a trick that helps me: instead of counting the days until "
        "I see you, I count the things I want to do when I do. I'm at about forty right now, starting with a very "
        "long hug and ending with breakfast somewhere nice. Make your own list and send it to me. Then we'll "
        "compare, and the waiting will feel a little shorter because we'll be planning instead of waiting."),
    "it's a holiday and we're apart": (
        "It's a holiday and we're not together. I'm sorry. Days like this make the distance louder. So let's "
        "make it ours anyway. Pick a time, eat the same thing, and call each other while we do. Wear something "
        "festive, even if it's just socks. And remember that this holiday is only one day on the calendar, but "
        "we have so many more ahead, and I plan to spend them next to you."),
    "you can't fall asleep without me": (
        "You can't fall asleep without me, and honestly, I sleep worse without you too. Try this: put on the "
        "softest thing you own, turn off the screens and lie on your side of the bed, the side you'd sleep on if "
        "I were there. Picture me making the small noises you pretend to find annoying. Breathe slowly with me in "
        "your head. One, two, three. I'm saying good night to you right now, wherever I am."),
    "we finally live in the same place": (
        "We finally live in the same place. No more time zones, no more frozen calls, no more saying goodbye at "
        "the airport. I want to remember how this feels, the very beginning of ordinary days together. Let's "
        "celebrate tonight with something simple, like our favorite takeout and a long walk. And let's promise to "
        "keep a little of that long distance habit: telling each other the small things, because they matter."),
}

# ---------------------------------------------------------------- Milestones (tam sayfa, ~160)
DONUM = {
    "we move in together": (
        "Welcome home, to our home. I keep saying it out loud because I like how it sounds. There are boxes "
        "everywhere, we can't find the scissors and nothing is where it should be yet, and I don't care, because "
        "you're here. I know living together means learning new things about each other: how you like the "
        "dishes stacked, how loud I am in the morning, who steals the blanket. Let's be patient with each other "
        "while we figure it out. Let's make this place feel like us, one shelf and one late dinner at a time. I "
        "want a home where we laugh in the kitchen, argue gently and always make up before bed. Tonight, let's "
        "leave the unpacking for tomorrow. Sit on the floor with me, eat something simple and look around. This "
        "is the beginning of a lot of good days."),
    "you start a new job": (
        "Today you start your new job, and I'm so proud of you. Do you remember how much work it took to get "
        "here? The applications, the waiting, the interviews, the moments you weren't sure? You did all of that, "
        "and now you get to walk in the door. First days are strange. You'll learn names, forget names, find the "
        "coffee and get a little lost. That's normal. Nobody expects you to know everything yet. They chose you "
        "because of who you are, and that person is very good at figuring things out. Be kind to yourself this "
        "week. Ask questions. Eat lunch, even if you're nervous. And tonight, come home and tell me everything, "
        "the good parts and the weird parts. I'll have dinner ready and a lot of questions. I believe in you "
        "completely."),
    "it's our first year together": (
        "One year. Three hundred and sixty-five days of us. Do you remember how it felt at the very beginning, "
        "when everything was new and slightly terrifying and wonderful? I do. I remember wondering if you liked "
        "me as much as I liked you. Now I know things about you that I didn't know a year ago: how you take your "
        "coffee, what makes you laugh until you can't breathe, what you need when you're tired. I love knowing "
        "these things. This year we had firsts of everything: first trip, first fight, first inside joke. I'm "
        "grateful for all of them, even the hard ones, because they taught me how to love you better. Thank you "
        "for this year. Thank you for choosing me again and again. Let's celebrate tonight. And then let's go "
        "make year two even better."),
    "you graduate": (
        "You did it. You graduated. All the late nights, the deadlines, the moments you wanted to quit and "
        "didn't, they all led here. I watched you work for this, and I'm so proud I could burst. Today is for "
        "celebrating, so please let yourself enjoy it. Don't think about what comes next yet. Take the photos, "
        "hug the people who helped you, eat something delicious. Then, when the day is quieter, remember this: "
        "what you learned isn't only in your diploma. You learned that you can keep going when things are hard. "
        "You learned how to start again after a bad grade or a bad week. That's what you'll carry into "
        "everything you do next. Wherever you go from here, I want to be there, cheering the loudest. "
        "Congratulations, graduate. I love you."),
    "we take our first trip together": (
        "Our first trip together! Whether we're on a plane, in a car or on a train, I'm already happy, because "
        "you're the person sitting next to me. I want to remember everything: the snacks we packed, the wrong "
        "turns, the view that made us both go quiet. Let's agree on a few rules. One: nobody gets angry about "
        "being lost, because getting lost is part of the fun. Two: we try at least one food neither of us can "
        "pronounce. Three: we take a photo every day, even a bad one. Traveling shows you who someone really is, "
        "and I can't wait to learn more about you. Hungry you, tired you, excited you, all of it. This is the "
        "first of many trips. Let's make it a good story to tell later."),
    "you finish something big": (
        "You finished it. That big thing you've been working on for so long is done. Do you feel it yet? "
        "Sometimes it takes a day or two to really sink in. I saw how much of yourself you put into this: the "
        "planning, the early mornings, the problems nobody else noticed that you quietly fixed. I want you to "
        "know that I noticed. I'm so proud of you. Now please rest. You've been running on full for a while, "
        "and you deserve a break with no plans and no guilt. Let's celebrate properly, with something you love. "
        "And when you're ready for the next big thing, I'll be right here, cheering again. But not yet. Today is "
        "for enjoying what you did. Well done, my love. Really, really well done."),
    "we bring home a pet": (
        "We have a new family member! Welcome home, little one. I know the first days with a pet are a mix of "
        "joy and chaos. There will be accidents, chewed things and very early mornings. There will also be the "
        "first time our pet falls asleep on one of us, and we'll both stay still for an hour so we don't wake "
        "it. I love seeing how gentle you are with this tiny creature. It shows me even more of the caring heart "
        "I fell in love with. Let's make a few promises: we share the walks and the cleaning, we take too many "
        "photos and we never argue about whose turn it is when it's cold outside. Okay, maybe a little. Our "
        "home just got louder and warmer. I wouldn't have it any other way."),
    "you move to a new city": (
        "You just moved to a new city. Everything is unfamiliar: the streets, the shops, the sounds outside your "
        "window. It's exciting and lonely at the same time, and both feelings are okay. Give yourself time. It "
        "takes a while for a place to feel like home. Here's my advice: find one coffee place and go there often "
        "until they know your order. Take a different route home every few days. Say yes to one invitation, even "
        "if you're tired. And call me whenever the new city feels too big. I want to hear about every street and "
        "every strange neighbor. I believe this move is the start of something good for you. And wherever you "
        "live, you have a home in me, the one place that never needs a new address."),
    "we meet each other's families": (
        "Today we meet each other's families, and if you're nervous, that's completely normal. I'm a little "
        "nervous too. Families have their own language, their own old stories and their own way of doing "
        "things. Nobody expects you to understand all of it at once. Here's what I know: the people who love me "
        "are going to see what I see in you. Your kindness, your humor and the way you listen. If someone asks "
        "an awkward question, look at me and I'll jump in. If the food is strange, smile and try a little. If "
        "you need a break, tell me and we'll go for a walk. Afterward, let's talk about everything, the funny "
        "moments and the surprising ones. Whatever happens today, we're a team. We always walk in together and "
        "walk out together."),
    "you start a new decade": (
        "Happy birthday, and happy new decade! This is a big one. Numbers like this make people think about time, "
        "about what they've done and what they still want to do. So let me tell you what I see. I see someone who "
        "has grown so much, who learned from the hard years and kept the best of the good ones. I see someone "
        "who is kinder and braver than they were ten years ago. The next ten years are a blank page, and I can't "
        "wait to see what you write on it. I hope there's adventure, rest, good friends and plenty of laughing. "
        "I hope I'm in a lot of the chapters. Today, forget the big questions. Eat the cake, open the presents, "
        "let everyone make a fuss. You deserve every bit of it."),
    "we get the keys to our first home": (
        "We got the keys. Our first home, a place that's ours. I keep looking at the keys like they might "
        "disappear. Remember all the viewings, the long lists, the doubts, the moment we both knew this was the "
        "one? We did it together. There will be broken things to fix, walls to paint and arguments about where "
        "the couch should go. I'm looking forward to all of it, because I'm doing it with you. Let's start a "
        "tradition tonight. Let's write the date somewhere small and hidden, inside a cupboard or behind a door, "
        "with our initials next to it. Years from now, we'll find it and remember this exact feeling. Welcome "
        "home, my love. Let's fill it with good days."),
    "it's been five years": (
        "Five years. Can you believe it? Five years of mornings and evenings, of trips and quiet weekends, of "
        "good news and hard news. We're not the same people we were when we started, and I think that's the best "
        "part. We grew up a little, and we grew together. I know you so well now. I know what you need before "
        "you say it, most of the time. And you still surprise me, which I love. Five years ago I didn't know how "
        "much my life would change because of you. Now I can't imagine it any other way. Thank you for every "
        "single one of these days. Let's celebrate with something special, then sit together and talk about "
        "where we want to be in five more years."),
}

# ---------------------------------------------------------------- Just for fun (yarim sayfa)
EGLENCE = {
    "you have nothing to do": (
        "Nothing to do? Perfect. Here's a mission: find the oldest photo of yourself on your phone and send it "
        "to me with a caption. Then pick a song you haven't heard in years and play it loud. If you're still "
        "bored after that, write down five things you'd do if we had a whole free day tomorrow. I'll do the "
        "same, and we'll see how many match. Bonus points for anything that involves snacks or a nap. Boredom "
        "is just free time waiting for a plan."),
    "it's Friday night": (
        "It's Friday night! The week is over, and you made it. Whatever happened between Monday and now, it "
        "doesn't get to follow you into the weekend. So here's the plan: comfy clothes on, phone on silent for "
        "a bit, and something good to eat. If we're together, you pick the movie and I'll pick the snacks. If "
        "we're apart, let's watch the same thing and send each other terrible commentary. Either way, you "
        "deserve to do absolutely nothing useful tonight. Happy weekend, my love."),
    "you're hungry": (
        "You're hungry, aren't you? I can tell, because this is the letter you picked. Here's my official "
        "advice: don't make any big decisions right now. Eat first. Make the snack you always make when nobody "
        "is watching, or order the thing you've been thinking about all day. If we're together, I'll cook, or "
        "at least I'll keep you company while you cook. And if you're grumpy, it's okay. I love hungry you "
        "too. I just love fed you a little bit more."),
    "you can't pick a movie": (
        "Can't pick a movie? Let's end the endless scrolling. Here's how: each of us picks three, no "
        "explanations. Then we take turns crossing one off until one is left. No complaining allowed once it's "
        "chosen. If you're on your own, close your eyes, scroll and stop at a random spot. Whatever you land on, "
        "you watch at least twenty minutes before you're allowed to give up. Grab a blanket and something "
        "crunchy. The perfect movie doesn't exist, but a good night does."),
    "you need a dance break": (
        "Dance break! Right now. I'm serious. Put on the most ridiculous song you can think of, the one you "
        "secretly love, and dance like nobody is watching, because nobody is. Use a spoon as a microphone if "
        "you need to. Do the move you only do when you're alone. If we're in the same room, I'm joining you and "
        "I'm going to be terrible at it. Three minutes of dancing fixes more than you'd think. Now go, the song "
        "isn't going to play itself."),
    "it's Monday morning": (
        "Good morning, it's Monday. I know. Mondays aren't anyone's favorite, but here's the good news: you only "
        "have to do this one day at a time, and you've survived every Monday so far. Make your coffee or tea a "
        "little nicer than usual. Put on something that makes you feel good. Write down the one thing that "
        "really matters today and let the rest be extra. Tonight I'll ask how it went, and I want at least one "
        "funny story. Go get this week."),
    "you're stuck in traffic": (
        "Stuck in traffic? Ugh. Please don't read this while you're driving. If you're a passenger or stopped "
        "somewhere safe, here are some ideas. Sing along to something loud with the windows closed. Count the "
        "red cars. Make up a story about the people in the car next to you. Call me if you can do it safely, "
        "and I'll keep you company until things start moving. And remember: you'll get there, a little late "
        "and a little annoyed, and I'll still be very happy to see you."),
    "you want a silly challenge": (
        "Here's a silly challenge for you, and you have to accept. For the rest of the day, every time you see "
        "something red, think of one thing you love about us. At the end of the day, send me the list. If you "
        "want a harder level, try speaking only in questions for ten minutes. Or draw a portrait of me with "
        "your eyes closed and send it to me. I promise to frame the worst one. Life is too serious sometimes. "
        "Let's be a little ridiculous together."),
    "you're doing chores": (
        "Doing chores? I'm sorry. Folding laundry and washing dishes are nobody's dream, but they're easier "
        "with a little help. So here's your song rule: every chore gets one great song. Dance while you "
        "sweep. Make the dishes a race against the timer. And when you're done, reward yourself with something "
        "small and nice. If we live together, leave the worst job for me. That's an official promise, written "
        "in this letter, so you can hold me to it."),
    "you want to play a game": (
        "You want to play a game? Good, I'm in. Let's try one we can play anywhere: I spy, twenty questions, or "
        "the one where we take turns naming things in a category until someone gets stuck. Loser makes the "
        "next drink. If we're apart, we can play over the phone. If you want something new, invent a game "
        "with silly rules and teach it to me. I promise to take it very seriously and lose gracefully, or at "
        "least pretend to."),
    "you're at the grocery store": (
        "You're at the grocery store and you opened a letter. I love that. Here's your shopping mission: find "
        "one thing you've never tried before and put it in your basket. A fruit, a snack, a sauce, anything. "
        "Tonight we try it together and rate it from one to ten. Also, please buy the good chocolate, not the "
        "cheap one. You deserve the good one. And if you see something that reminds you of me, take a photo "
        "and send it. I want to know what it was."),
    "you're getting ready to go out": (
        "You're getting ready to go out, and I hope you have a wonderful time. Put on the outfit that makes you "
        "feel like yourself. Check the mirror once and then stop checking, because you look great. Have fun, "
        "dance if there's music and eat whatever they serve. Text me if you need rescuing from a boring "
        "conversation. And when you come home, tell me the best moment of the night. I'll be waiting with "
        "questions and probably a snack."),
}

# ---------------------------------------------------------------- Tough days II (yarim sayfa)
ZOR = {
    "you feel overwhelmed": (
        "Everything feels like too much right now, doesn't it? Let's make it smaller. Put this letter down, "
        "take a piece of paper and write down every single thing in your head. All of it. Now circle only one, "
        "the smallest thing you can do in ten minutes. Do just that. The rest isn't going anywhere, and you "
        "don't have to carry it all at once. Ask for help with one item on the list. You can ask me first. I "
        "want to help."),
    "you miss home": (
        "You miss home. That ache is real, and it means you come from a place and people worth missing. Let "
        "yourself feel it. Then do something that tastes or sounds like home: cook a dish from your childhood, "
        "play an old song, call someone who knows your old street. Missing home doesn't mean you're in the "
        "wrong place. It means your heart is big enough for more than one. I'll try to be a little piece of "
        "home for you wherever we are."),
    "you doubt yourself": (
        "You're doubting yourself, so let me be the voice you can't hear right now. You are capable. You have "
        "handled hard things before, and you can handle this one too, maybe not perfectly, but well enough. "
        "Doubt feels like the truth, but it's only a feeling. Here's the truth from someone who knows you: you "
        "are smart, you work hard and you care. Write down one thing you did well this week. Then read this "
        "letter again."),
    "you're angry with me": (
        "If you're reading this, you're angry with me. Maybe you're right to be. I want you to know I'm not "
        "going to argue with this letter. Take some space if you need it. When you're ready, tell me what "
        "hurt, and I promise to listen without getting defensive. I would rather understand you than win. I'm "
        "sorry for my part, whatever it was. I love you even when we're upset, and I want us to find our way "
        "back to each other."),
    "you're waiting for news": (
        "Waiting is one of the hardest things. You're waiting for news, and your mind keeps running ahead to "
        "every possible answer. Try to stay here, in this minute. Breathe in for four, hold for four, out for "
        "four. Do something with your hands: tidy a drawer, take a walk, cook something. Whatever the news is, "
        "you won't face it alone. I'll be there for the good version and the hard version. Call me the moment "
        "you know."),
    "you can't stop worrying": (
        "You can't stop worrying, so let's give the worry a place to go. Set a timer for ten minutes and write "
        "down every worry you have. When the timer rings, fold the paper and put it in a drawer. The worries "
        "can wait there. Most of the things we worry about never happen, and the ones that do are easier when "
        "we face them together. Now do one kind thing for yourself. You've been working hard inside that head."),
    "someone hurt your feelings": (
        "Someone hurt your feelings, and I'm sorry. You didn't deserve that. It's okay to be upset, and you "
        "don't have to pretend it didn't sting. Tell me what happened if you want to, and I'll be on your side, "
        "completely and loudly. Remember that what someone else said is about them, not about your worth. "
        "You're kind, thoughtful and very loved. Let's do something comforting tonight, and let tomorrow be "
        "lighter."),
    "you've lost someone": (
        "I'm so sorry for your loss. There aren't any perfect words for this, so I won't pretend to have them. "
        "I just want you to know that I'm here, for the crying and the quiet and the moments when you want to "
        "talk about them. Grief doesn't follow a schedule. Some days will be okay and some won't. Both are "
        "normal. Be gentle with yourself. Let me bring you food, sit with you and remember them with you. You "
        "don't have to go through this alone."),
    "you feel stuck": (
        "You feel stuck, like you're spinning your wheels. I've been there, and I know how frustrating it is. "
        "Here's a thought: stuck doesn't mean stopped. Sometimes we're just between chapters. Try changing one "
        "small thing this week: a new route, a new routine, a new question to ask yourself. Small changes can "
        "loosen big knots. And talk to me about it. Sometimes saying it out loud is how we find the next door."),
    "you made a mistake": (
        "You made a mistake. Welcome to being human. I make them all the time, as you know very well. A mistake "
        "is something you did, not who you are. If you can fix it, take one small step toward fixing it today. "
        "If you can't, learn what you can and let it go. Don't replay it all night. Talk to yourself the way "
        "you'd talk to me if I made the same mistake: kindly. I still think you're wonderful."),
    "you're burned out": (
        "You're burned out. You've been giving and giving, and now the tank is empty. Please hear me: rest is "
        "not lazy. Rest is how you fill back up. Cancel one thing this week. Say no to one request. Go to bed "
        "early without apologizing. Eat real food and drink water. If work is the problem, let's talk about "
        "what could change. You matter more than any to-do list. Let me take something off your plate today."),
    "you feel left out": (
        "You feel left out, and that hurts. Maybe it was a plan you weren't invited to or a conversation that "
        "moved on without you. Feeling left out can make you feel small, but you're not small to me. You're the "
        "first person I want to tell good news to. Let's make our own plan for this week, something just for "
        "the two of us. And if you want to, reach out to one friend and invite them first."),
}

# ---------------------------------------------------------------- Love and us (tam sayfa, ~160)
BIZ = {
    "you want to know why I chose you": (
        "You want to know why I chose you. I've thought about this a lot, and the answer keeps getting longer. "
        "I chose you because you're kind when nobody is watching. Because you laugh at my jokes, even the bad "
        "ones, and especially the bad ones. Because you listen with your whole face. Because you make ordinary "
        "things feel special, like grocery shopping or waiting for the bus. I chose you because I feel like "
        "myself around you, the best version of myself, without trying. I chose you because you forgive easily "
        "and love deeply. And I keep choosing you, every day, in small ways you might not even notice. When I "
        "save you the last bite. When I wait up. When I reach for your hand. That's me choosing you, again and "
        "again. I'm not planning to stop."),
    "we're getting older together": (
        "We're getting older together, and I want you to know that I love it. Every new gray hair and laugh line "
        "is a little record of the time we've had. I love that we have history now, stories that start with "
        "\"remember when\". I love that we know each other's habits and quirks. Getting older with you means "
        "more mornings, more trips, more birthdays and more quiet evenings on the couch. It means taking care of "
        "each other when things get harder and celebrating when things get easier. I picture us years from now, "
        "still teasing each other, still holding hands on walks, still arguing about the thermostat. That "
        "future makes me happy. So here's to every year we've had and every year we have left. I'm honored to "
        "spend them with you."),
    "you wonder what I see in you": (
        "You wonder what I see in you. Let me tell you, because I think you don't see it clearly. I see someone "
        "who works hard and rarely asks for credit. I see someone who remembers the small things people tell "
        "them and asks about them later. I see a great sense of humor, a big heart and a stubborn streak that I "
        "secretly admire. I see how you treat strangers, waiters and animals, and it makes me proud to be with "
        "you. I see someone who has been through hard things and stayed gentle. I see the face you make when "
        "you're concentrating and the way you light up when you talk about something you love. I see you. All "
        "of you. And I love every part, including the parts you're still learning to love yourself."),
    "you want to know when I fell for you": (
        "You want to know when I fell for you. The honest answer is that it happened slowly and then all at "
        "once. There were little moments first: the way you looked at me when I was talking, the message you "
        "sent just to say you were thinking of me, the time you remembered something I'd mentioned only once. "
        "Each one pulled me a little closer. And then there was one moment, and you might not even remember it, "
        "when I looked at you and thought, oh. That's it. That's the person. It was ordinary: you were laughing at "
        "something small, and the whole room felt warmer. I felt calm and excited at the same time, which I didn't "
        "know was possible. I've never forgotten it."),
    "you need a reminder of our promises": (
        "Here's a reminder of what we promised each other, whether we said it out loud or not. We promised to be "
        "honest, even when it's uncomfortable. To be kind, especially when we're tired. To listen first and "
        "talk second. To laugh together often and to say sorry when we're wrong. We promised to be a team: to "
        "share the hard work, to celebrate each other's wins and to stand together when things get difficult. "
        "Some days we keep these promises perfectly and some days we don't. That's okay. What matters is that we "
        "keep coming back to them. So here I am, coming back. I still promise all of it. Let's sit down sometime "
        "this week and add one new promise, just for this year."),
    "we haven't had time for each other": (
        "We haven't had much time for each other lately. Life got busy, as it does: work, errands, plans, "
        "exhaustion. I miss you, even though we see each other every day. I miss really talking, the long, "
        "unhurried kind of talking. So let's make a small plan. This week, let's pick one evening, put our "
        "phones in another room and spend an hour just being together. No chores, no screens, no talking about "
        "logistics. We can cook, walk, play a game or lie on the floor and look at the ceiling. It doesn't "
        "matter what. What matters is that we choose each other on purpose, not just by accident. I want to "
        "know how you really are. I'm saving that hour for you."),
    "you want to know my favorite memory of us": (
        "You want to know my favorite memory of us. That's hard, because there are so many. But if I have to "
        "pick, it's not a big moment. It's an ordinary one. We were somewhere simple, doing nothing special, and "
        "you said something that made me laugh so hard I had to stop walking. You were laughing at me laughing, "
        "and for a moment the whole world felt light. I remember thinking: I want more of this. More of these "
        "small, silly, perfect moments with you. Now it's your turn. Write down your favorite memory of us on "
        "the back of this letter and give it to me. I want to know which moment you hold onto. Then let's go "
        "make a few more."),
    "you want to dream about our future": (
        "Let's dream about our future for a minute. Not plans with deadlines, just dreams. Where do you see us? "
        "Maybe a little home with a garden, or an apartment full of books. Maybe a trip we've talked about for "
        "years, finally booked. Maybe a dog, or two. Maybe a kitchen where we cook together every Sunday. I "
        "don't know exactly what our future looks like, and I like that. What I do know is who I want in it. "
        "Grab a pen and write three dreams for us on the back of this letter. I'll write mine on a separate "
        "page. Then let's compare. I have a feeling some of them will match. And the ones that don't? Even "
        "better. We'll have more to look forward to."),
    "you want to know what I'm thankful for": (
        "You want to know what I'm thankful for. Here's a start, though the full list wouldn't fit on any page. "
        "I'm thankful for the way you make my coffee, or the way you try to. I'm thankful for every time you "
        "listened when I needed to complain. I'm thankful that you're patient with my worst habits and that "
        "you're proud of my small wins. I'm thankful for your laugh, your hugs and your terrible puns. I'm "
        "thankful for the hard days we got through together, because they showed me how strong we are. Most of "
        "all, I'm thankful that out of all the people in the world, I get to share my days with you. Thank you. "
        "I don't say it enough, so I'm writing it down."),
    "you want to know what home means to me": (
        "You want to know what home means to me. It used to mean a building, an address, a place with my "
        "things in it. Now it means something else. Home is the sound of your keys in the door. It's the way "
        "you leave your shoes in the same wrong spot every day. It's two cups on the counter in the morning. "
        "Home is where I can be tired and messy and completely myself. It's where my day finally makes sense "
        "when I tell you about it. I've realized that I could live anywhere, in a tiny room or a big house, in "
        "this city or another one, and it would feel like home as long as you were there. So when people ask "
        "me where home is, the true answer is simple. It's you."),
    "it's an ordinary day": (
        "Today is an ordinary day. Nothing special is happening. No holiday, no anniversary, no big news. And "
        "that's exactly why I wrote this letter. I want you to know that I love you on ordinary days too. "
        "Maybe especially on ordinary days. I love the boring parts of our life: making dinner, running "
        "errands, falling asleep in front of the same show. These are most of our days, and I wouldn't trade "
        "them. Big moments are great, but the small ones are where we really live. So today, let's notice "
        "something small. The light in the kitchen. The smell of the coffee. The way we say good morning. Let's "
        "be grateful for an ordinary day together. It's my favorite kind."),
    "you want to know how I'd describe us": (
        "You want to know how I'd describe us. I'd say we're two people who make each other laugh at the worst "
        "possible moments. We're a little messy, a little stubborn and very loyal. We have inside jokes nobody "
        "else understands and a shorthand only we can read. We argue about small things and agree on the big "
        "ones. We take care of each other when we're sick and push each other when we're scared. We're not "
        "perfect, and we never pretended to be. But we're honest and we keep trying. If someone asked me to "
        "describe us in one word, I'd say \"home\". If they gave me two, I'd say \"still choosing\". Now your "
        "turn. How would you describe us? Tell me tonight."),
}

# ---------------------------------------------------------------- 52 Weeks of Us (48 genel + 4 burc notu burc verisinden)
HAFTA = [
    "Tell me one thing you noticed today that nobody else did. I collect your small good moments.",
    "Let's swap phones for one minute and set each other's lock screen to a photo of us. Keep it for a week.",
    "Tell me one word that describes this week for you, and why.",
    "This week, leave a note for me somewhere I'll find it later. I'll do the same. Let's see who wins.",
    "What's one thing I do that makes you feel loved? Tell me, so I can do it more often.",
    "Let's eat breakfast together at the table one morning this week.",
    "Name one tiny thing I did this week that made you smile. I'll do it again, on purpose this time.",
    "Teach me something you know that I don't. A word, a trick, a recipe. I'm a willing student.",
    "This week, let's go to bed thirty minutes early and just talk in the dark.",
    "Write down three words that describe us right now. Hide the paper. We'll read it in a year.",
    "Plan a ten minute walk together this week, no phones, no destination.",
    "Tell me a memory from your childhood I haven't heard yet. I want the whole story.",
    "Let's cook something neither of us has made before. Messy results are welcome.",
    "Send me a photo of something beautiful you see this week. Ordinary beautiful counts.",
    "What's one thing you'd like to try this year? Let's pick a date to try it together.",
    "This week's challenge: compliment me in a completely unexpected place. I'll do it back.",
    "Let's make a list of five places we want to visit someday. Put it on the fridge.",
    "Tell me about a teacher, coach or friend who changed your life.",
    "Let's have a no-complaining day this week. Whoever complains first buys dessert.",
    "Write me two lines about your favorite day we've spent together. I'll write mine too.",
    "This week, let's each do one chore the other one hates. Quietly. No credit needed.",
    "Let's each name three places we've been together and the best moment from each.",
    "Tell me one thing you're proud of from this month. I already have a few for you.",
    "Plan a mini date at home this week: dress up a little, set the table, play music.",
    "What's a smell that reminds you of us? Let's find it this week and breathe it in together.",
    "Let's teach each other one recipe from our childhood this week.",
    "This week, tell me one small habit of mine that you love.",
    "Let's try a new breakfast this weekend and rate it like food critics.",
    "Write down a worry and give it to me. I'll keep it safe this week so you don't have to carry it.",
    "Let's cook dinner together one night this week with no recipe, just whatever we find.",
    "Tell me one thing that made you laugh this week. I want to laugh at it too.",
    "This week, let's each learn one word in a language neither of us speaks.",
    "Let's plan our next trip, even if it's just a day trip, down to the snacks.",
    "Name three things you love about our home. I'll add three more.",
    "This week, let's each share one small thing we're looking forward to.",
    "Let's play a game we haven't played since we were kids. Hide and seek counts.",
    "Tell me about a dream you had recently, the stranger the better.",
    "This week, let's put our phones in a drawer for one evening and see what happens.",
    "Let's try to make each other laugh with the worst joke we can find. Loser does dishes.",
    "Write down one goal for us as a couple this season. Let's check in on it at the end.",
    "Let's take a photo of us in the exact same pose as an old photo. Compare them.",
    "This week, tell me something you're grateful for every night before we sleep.",
    "Let's read the same short story this week and talk about it on Sunday.",
    "Tell me one thing you'd like us to do more of next year.",
    "This week, let's write a thank you note to someone who helped us.",
    "Tell me what you want to be doing ten years from now. Then I'll tell you mine.",
    "Let's each write down one thing we learned from the other this year.",
    "Almost a whole year of notes. Tell me your favorite week so far, and we'll repeat it.",
]

# ---------------------------------------------------------------- Ic ne konur: her mektuba 1 fikir (anahtar = etiket)
# Mevcut 36 + yeni 108; burc bolumlerinin fikirleri burc verisinde (metin_burc.py).
ICINE = {
    # Classic I
    "you miss me": "a photo of us from a day you love",
    "you can't sleep": "a herbal tea bag and a soft sleep mask",
    "it's our anniversary": "a ticket stub or receipt from our first date",
    "you need a laugh": "a printed joke or a silly sticker",
    "you're feeling sad": "a square of good chocolate",
    "you're stressed": "a small stress ball or a bath bomb",
    "you need a hug": "a tiny knitted heart or a coupon for a real hug",
    "it's your birthday": "a candle and a little bag of confetti",
    "we just had a fight": "a white flag drawn on paper",
    "you feel lonely": "a voice note link or a printed message from me",
    "you need motivation": "a list of three things you're great at",
    "you want to know how much I love you": "a pressed flower",
    # Classic II
    "you had a bad day": "a packet of hot chocolate",
    "you're sick": "a tea bag and a throat lozenge",
    "it's a rainy day": "a puzzle page or a crossword",
    "you're happy": "a sparkler or a bit of glitter",
    "you're nervous": "a lucky coin",
    "you can't stop thinking about me": "a photo strip of us",
    "it's Valentine's Day": "a heart-shaped cookie cutter",
    "it's the holidays": "a small ornament",
    "you want to remember our first date": "a menu or map from that night",
    "you're proud of yourself": "a gold star sticker",
    "you feel like giving up": "a tiny note that says keep going",
    "you need a smile": "a funny photo of me",
    # Under the sky
    "there's a full moon": "a small notebook page for a wish",
    "Mercury is in retrograde": "a charger cable, just in case",
    "you look up at the stars": "a glow-in-the-dark star",
    "you see a shooting star": "a wish written on a strip of paper",
    "there's a new moon": "a fresh pen",
    "you want to make a wish": "a dandelion seed or a birthday candle",
    "the night sky is clear": "a pocket star map",
    "you need a little cosmic luck": "a four-leaf clover sticker",
    "it's a solstice": "a tea light candle",
    "day and night are equal": "two matching bookmarks",
    "there's a meteor shower": "a hand warmer for the cold night",
    "there's an eclipse": "a pair of eclipse glasses",
    # Through the year
    "January": "a small calendar page for the new year",
    "February": "a heart-shaped paper clip",
    "March": "a packet of flower seeds",
    "April": "a tiny umbrella sticker or a raincoat button",
    "May": "a picnic napkin",
    "June": "a packet of lemonade mix",
    "July": "a postcard from a place we love",
    "August": "a sunscreen sample",
    "September": "a new notebook",
    "October": "a cinnamon stick",
    "November": "a small list of things I'm grateful for",
    "December": "a sprig of something green",
    # Long distance
    "the time difference feels long": "a card with both our time zones on it",
    "you're at the airport": "a travel snack",
    "the countdown is over": "a party popper",
    "it's your first visit": "a hand-drawn list of my favorite places",
    "a package from me arrives": "a note that says open the rest on a call",
    "our video call drops": "a funny screenshot of us",
    "you want to hear my voice": "a printed photo of my smile",
    "you see a couple holding hands": "a traced outline of my hand",
    "you're counting the days": "a countdown sticker sheet",
    "it's a holiday and we're apart": "a small festive treat",
    "you can't fall asleep without me": "a spritz of my scent on a card",
    "we finally live in the same place": "a spare key on a ribbon",
    # Milestones
    "we move in together": "a key ring",
    "you start a new job": "a nice pen",
    "it's our first year together": "a photo from our first month",
    "you graduate": "a tassel charm",
    "we take our first trip together": "a luggage tag",
    "you finish something big": "a mini bottle of something bubbly",
    "we bring home a pet": "a pet treat",
    "you move to a new city": "a map of the new city",
    "we meet each other's families": "a mint and a reassuring note",
    "you start a new decade": "a number sticker for the new age",
    "we get the keys to our first home": "a tiny paper house",
    "it's been five years": "five small photos, one from each year",
    # Just for fun
    "you have nothing to do": "a deck of cards",
    "it's Friday night": "a packet of popcorn",
    "you're hungry": "a tiny bag of your favorite snack",
    "you can't pick a movie": "a strip of movie ticket paper",
    "you need a dance break": "a tiny disco ball sticker",
    "it's Monday morning": "a coffee sachet",
    "you're stuck in traffic": "a pack of gum",
    "you want a silly challenge": "a pair of googly eyes",
    "you're doing chores": "a scented candle for afterward",
    "you want to play a game": "a pair of dice",
    "you're at the grocery store": "a tiny shopping list in my handwriting",
    "you're getting ready to go out": "a lip balm or a hair tie",
    # Tough days II
    "you feel overwhelmed": "a blank sticky note pad",
    "you miss home": "a recipe from home",
    "you doubt yourself": "a list of your wins",
    "you're angry with me": "an apology in my own words",
    "you're waiting for news": "a small fidget toy",
    "you can't stop worrying": "a worry stone",
    "someone hurt your feelings": "a heart sticker",
    "you've lost someone": "a soft tissue pack and a candle",
    "you feel stuck": "a map pin",
    "you made a mistake": "an eraser",
    "you're burned out": "a face mask sheet",
    "you feel left out": "an invitation to a date with me",
    # Love and us
    "you want to know why I chose you": "a photo of us laughing",
    "we're getting older together": "a photo of us from years ago",
    "you wonder what I see in you": "a tiny mirror",
    "you want to know when I fell for you": "a printed message from early on",
    "you need a reminder of our promises": "a ribbon to tie around your wrist",
    "we haven't had time for each other": "an hour coupon",
    "you want to know my favorite memory of us": "a photo of that day",
    "you want to dream about our future": "a blank postcard for your dream",
    "you want to know what I'm thankful for": "a thank you card",
    "you want to know what home means to me": "a small photo of our front door",
    "it's an ordinary day": "your favorite everyday snack",
    "you want to know how I'd describe us": "a word written on a card",
}

# ---------------------------------------------------------------- Baslatici sorular: an basina 3 (generic anlar)
# Burc ve 'You two' anlarinin sorulari burc / eslesme verisinde (metin_burc.py).
SORU = {
    "you miss me": ["What do you miss most about your days together?", "Where would you be if you were together now?", "What will you do first when you meet?"],
    "you can't sleep": ["What calm place do you share?", "What would you say if you were next to them?", "What do you hope to dream about?"],
    "it's our anniversary": ["What did you think when you first met?", "What was the best moment this year?", "What do you wish for your next year?"],
    "you need a laugh": ["What is your funniest memory together?", "Which joke always works on the two of you?", "What silly habit of theirs makes you smile?"],
    "you're feeling sad": ["What do you want them to know right now?", "Which small comfort helps them most?", "When did you see them get through a hard day?"],
    "you're stressed": ["What are they great at?", "What can you take off their plate?", "What helps them slow down?"],
    "you need a hug": ["Where is your favorite place to hug?", "How does a hug from them feel?", "When did you need a hug from them most?"],
    "it's your birthday": ["What do you love about who they are this year?", "What do you wish for them?", "Which birthday memory do you treasure?"],
    "we just had a fight": ["What do you want them to remember during a fight?", "What do you appreciate even when you disagree?", "How do you want to make up?"],
    "you feel lonely": ["Where do you think of them during the day?", "Who loves them besides you?", "What can they do to feel close to you?"],
    "you need motivation": ["What goal do you believe they can reach?", "What strength have you seen in them?", "What will you celebrate together?"],
    "you want to know how much I love you": ["How would you measure it?", "What small thing do you love most?", "When do you feel it most strongly?"],
    "you had a bad day": ["How can you make tonight better?", "What always cheers them up?", "What would you say to the day itself?"],
    "you're sick": ["What would you bring them right now?", "What do you miss doing with them when they are well?", "Which movie should they watch in bed?"],
    "it's a rainy day": ["What cozy plan suits this weather?", "What do you love about rainy days together?", "Which rain memory do you share?"],
    "you're happy": ["What makes their happiness special to you?", "What do you want them to notice in this moment?", "How do you celebrate good news together?"],
    "you're nervous": ["Why are they ready for this?", "What calms them down?", "What will you do together afterward?"],
    "you can't stop thinking about me": ["What are you thinking about them right now?", "When do they pop into your mind?", "What message would you send this second?"],
    "it's Valentine's Day": ["What does love look like on a normal day for you?", "What is your favorite Valentine's memory?", "Why do you choose them?"],
    "it's the holidays": ["Which holiday tradition do you love together?", "What new tradition could you start?", "What are you grateful for this season?"],
    "you want to remember our first date": ["What did they wear?", "What surprised you that night?", "When did you know you wanted a second date?"],
    "you're proud of yourself": ["What did they do that impressed you?", "What effort did nobody else see?", "How will you celebrate?"],
    "you feel like giving up": ["What have they already overcome?", "What is the next small step?", "How can you help carry it?"],
    "you need a smile": ["Which of their expressions do you love?", "What silly moment makes you grin?", "What would make them laugh right now?"],
    "there's a full moon": ["What would you like to let go of together?", "Where would you watch the moon together?", "What wish do you make for them?"],
    "Mercury is in retrograde": ["Which misunderstanding can you laugh about now?", "What do you want to double-check together?", "How do you stay patient with each other?"],
    "you look up at the stars": ["Which night sky do you remember together?", "What would you wish for on a star?", "What feels big and small at the same time?"],
    "you see a shooting star": ["What do you hope comes true for them?", "Where were you the last time you saw one?", "What tiny miracle are you grateful for?"],
    "there's a new moon": ["What fresh start do you want together?", "Which habit would you like to begin?", "What do you hope for this month?"],
    "you want to make a wish": ["What do you wish for them right now?", "What wish of yours have they made come true?", "Which wish could you work on together?"],
    "the night sky is clear": ["What would you name a star for them?", "Where is the quietest place you have been together?", "What do you want to share under the stars?"],
    "you need a little cosmic luck": ["What challenge are they facing?", "What lucky charm do they have?", "What would you tell them right before it starts?"],
    "it's a solstice": ["What do you want to leave behind this season?", "What should you carry into the next one?", "How has the year changed you both?"],
    "day and night are equal": ["Where do you balance each other?", "What do they need more of?", "What do they need less of?"],
    "there's a meteor shower": ["Where would you lie down and watch the sky together?", "What would you wish on the brightest one?", "What surprised you about them lately?"],
    "there's an eclipse": ["What made your paths cross?", "What rare moment do you treasure?", "What would you stop everything to watch together?"],
    "January": ["What small thing would you like to try this year?", "What do you want more of together?", "What did you learn last year?"],
    "February": ["How do you show love on gray days?", "What cozy evening would you plan?", "What do you love about winter together?"],
    "March": ["What can you clear out together?", "What new thing should you make room for?", "What makes you feel lighter?"],
    "April": ["What would you do on a surprise rainy day?", "Where would you walk without a plan?", "What do you love about spring with them?"],
    "May": ["Where would you eat outside together?", "How have you grown this year?", "Which photo of you two makes you laugh?"],
    "June": ["How would you spend a long evening?", "What do you want to stay up late for?", "Which summer memory do you share?"],
    "July": ["What surprised you this year so far?", "What made you proud?", "What are you looking forward to?"],
    "August": ["What would a lazy day look like?", "What do they deserve a break from?", "Which slow moment do you love?"],
    "September": ["What could you learn together this season?", "What routine would you start?", "When were you beginners together?"],
    "October": ["Which three cozy things do you want to do?", "What do you love about long evenings?", "What would you cook together?"],
    "November": ["What are you thankful for about them?", "Which hard day did they make easier?", "What tradition do you want to keep?"],
    "December": ["What was your best day this year?", "What did you get through together?", "What do you wish for next year?"],
    "the time difference feels long": ["What do they do while you sleep?", "When is your favorite time to talk?", "What do you want them to read when they wake up?"],
    "you're at the airport": ["Where are they going?", "What do you hope the trip brings?", "What will you do when they land?"],
    "the countdown is over": ["What got you through the waiting?", "What will you do first together?", "What do you want to say face to face?"],
    "it's your first visit": ["What do you want to show them first?", "What should they pack?", "What will make them feel at home with you?"],
    "a package from me arrives": ["What did you put in it and why?", "What do you hope makes them smile?", "What would you deliver yourself if you could?"],
    "our video call drops": ["What were you about to say?", "What do you love seeing on calls?", "How else can you feel close?"],
    "you want to hear my voice": ["What would you say if you could call right now?", "Which word do you love hearing from them?", "What song would you sing for them?"],
    "you see a couple holding hands": ["Where will you walk hand in hand?", "What do you miss about holding their hand?", "What is your plan for the next visit?"],
    "you're counting the days": ["What is on your list for when you meet?", "How do you make the waiting easier?", "What will your first day together look like?"],
    "it's a holiday and we're apart": ["How can you celebrate together from afar?", "What will you eat at the same time?", "What do you promise for next year?"],
    "you can't fall asleep without me": ["What bedtime habit of theirs do you miss?", "What would you whisper to them?", "What helps you feel close at night?"],
    "we finally live in the same place": ["What do you want to remember about the distance?", "Which long distance habit should you keep?", "How will you celebrate?"],
    "we move in together": ["What do you want your home to feel like?", "Which habit of theirs will you learn to love?", "What will your first dinner be?"],
    "you start a new job": ["Why did they deserve this?", "What should they remember on day one?", "How will you celebrate tonight?"],
    "it's our first year together": ["What was your favorite first?", "What did you learn about them this year?", "What do you hope for year two?"],
    "you graduate": ["What did it take to get here?", "What are you proudest of for them?", "Where do you hope this leads?"],
    "we take our first trip together": ["What do you want to remember about this trip?", "What rule should you both follow?", "Which food do you want to try?"],
    "you finish something big": ["What did you notice about their effort?", "How should they rest now?", "How will you celebrate?"],
    "we bring home a pet": ["What will you name the pet?", "Who will spoil it more?", "What promise do you make as pet parents?"],
    "you move to a new city": ["What should they explore first?", "How can you help them feel at home?", "What do you love about their courage?"],
    "we meet each other's families": ["What should they know about your family?", "How will you support each other?", "What do you hope your family sees in them?"],
    "you start a new decade": ["How have they grown in ten years?", "What do you wish for their next decade?", "Which chapter do you hope to be in?"],
    "we get the keys to our first home": ["What will you write inside a cupboard?", "Which room do you love most?", "What tradition will you start there?"],
    "it's been five years": ["How have you changed together?", "What surprised you most?", "Where do you want to be in five more years?"],
    "you have nothing to do": ["What would your perfect free day be?", "Which old photo would you send?", "What silly mission would you give them?"],
    "it's Friday night": ["How do you like to start a weekend?", "What snack belongs to Friday?", "What should they forget about this week?"],
    "you're hungry": ["What is their favorite comfort food?", "What would you cook for them?", "Which meal together do you remember?"],
    "you can't pick a movie": ["Which movie is always a good choice?", "What is the worst movie you watched together?", "What is your movie night rule?"],
    "you need a dance break": ["Which song gets you both dancing?", "What is their signature dance move?", "Where did you first dance together?"],
    "it's Monday morning": ["What makes their mornings better?", "What one thing matters today?", "What will you ask them tonight?"],
    "you're stuck in traffic": ["Which song would you sing in the car?", "What story would you invent about other drivers?", "What is waiting for them at home?"],
    "you want a silly challenge": ["What challenge would make them laugh?", "What is the silliest thing you did together?", "What prize does the winner get?"],
    "you're doing chores": ["Which chore do you secretly enjoy?", "Which one will you take off their hands?", "What reward do they deserve?"],
    "you want to play a game": ["Which game do you play best together?", "What game could you invent?", "Who is the sorest loser?"],
    "you're at the grocery store": ["What new food should they try?", "What treat should they buy?", "What reminds you of them in a shop?"],
    "you're getting ready to go out": ["What do you love about how they look?", "What should they enjoy tonight?", "What will you ask when they come home?"],
    "you feel overwhelmed": ["What one thing can they do in ten minutes?", "What can you take off their list?", "What calms them down?"],
    "you miss home": ["What tastes like home to them?", "Who could they call?", "How can you be home for them?"],
    "you doubt yourself": ["What are they truly good at?", "When did they surprise you?", "What do you want them to believe?"],
    "you're angry with me": ["What do you want them to know right now?", "How will you listen?", "What do you appreciate even now?"],
    "you're waiting for news": ["How can they stay calm while waiting?", "What will you do for the good version?", "What will you do for the hard version?"],
    "you can't stop worrying": ["Where can the worries wait?", "What worry turned out fine before?", "What kind thing can they do for themselves?"],
    "someone hurt your feelings": ["What is true about them despite what was said?", "How can you stand by them?", "What comforting plan can you make?"],
    "you've lost someone": ["How can you be there quietly?", "What memory of that person can you share?", "What practical help can you give?"],
    "you feel stuck": ["What small change could help?", "What chapter might come next?", "When did they get unstuck before?"],
    "you made a mistake": ["What kind words do they need?", "What did they do right anyway?", "How can they let it go?"],
    "you're burned out": ["What can they cancel this week?", "How can you help them rest?", "What do they need to hear?"],
    "you feel left out": ["What plan can you make just for two?", "Why do they matter to you?", "Who could they invite first?"],
    "you want to know why I chose you": ["What first drew you to them?", "How do you keep choosing them?", "What do you love that they don't see?"],
    "we're getting older together": ["What do you love about your history together?", "How do you picture yourselves years from now?", "What are you grateful for in the years so far?"],
    "you wonder what I see in you": ["What do you admire in them?", "How do they treat others?", "Which part of them do you love most?"],
    "you want to know when I fell for you": ["Which little moments pulled you closer?", "When did you know?", "What did that moment feel like?"],
    "you need a reminder of our promises": ["What did you promise each other?", "Which promise matters most to you?", "What new promise would you add?"],
    "we haven't had time for each other": ["What do you miss doing together?", "How will you spend a phone-free hour?", "What do you want to ask them?"],
    "you want to know my favorite memory of us": ["What is your favorite ordinary moment?", "Which memory makes you laugh?", "Which memory do you want to make next?"],
    "you want to dream about our future": ["Where do you see yourselves?", "What dream do you share?", "What are you looking forward to most?"],
    "you want to know what I'm thankful for": ["What small habit of theirs are you thankful for?", "Which hard day showed your strength?", "What do you not say enough?"],
    "you want to know what home means to me": ["What does home sound like?", "What little mess of theirs feels like home?", "Where is home for you?"],
    "it's an ordinary day": ["What ordinary moment do you love?", "What small thing will you notice today?", "Why do ordinary days matter?"],
    "you want to know how I'd describe us": ["Which three words describe you two?", "What is your inside joke?", "What makes your team work?"],
}

# ---------------------------------------------------------------- Ozel gun setleri (G1-11): 12 mektup + 3 ic fikri
# Mektuplar anahtarla secilir; kod numaraya cevirir (K2). Burc anahtarlari {A}, {B}, {ESLESME} ile isaretli.
OZEL_GUN = [
    ("Anniversary", ["it's our anniversary", "we're getting older together", "you want to know what I'm thankful for",
                     "you want to remember our first date", "you want to know when I fell for you",
                     "you want to know why I chose you", "you want to know my favorite memory of us",
                     "you need a reminder of our promises", "you want to dream about our future",
                     "you want to know how I'd describe us", "{ESLESME}", "you want to know how much I love you"],
     ["a photo from each year together", "a menu from your first date spot", "a small framed print of your symbol"]),
    ("Birthday", ["it's your birthday", "you can't stop thinking about me", "you're proud of yourself", "you need a smile",
                  "you need a laugh", "you want a silly challenge", "you're happy", "you want to make a wish",
                  "you wonder what I see in you", "you want to know what I'm thankful for", "you need a hug",
                  "you want to know what home means to me"],
     ["a birthday candle", "a tiny bag of confetti", "a ticket for a birthday date"]),
    ("Valentine's Day", ["it's Valentine's Day", "you want to know how much I love you",
                         "you want to know why I chose you", "you want to know when I fell for you",
                         "you can't stop thinking about me", "you need a hug", "you want to know what home means to me",
                         "you wonder what I see in you", "you want to remember our first date", "you need a reminder of our promises",
                         "{ESLESME}", "February"],
     ["a pressed flower", "a heart-shaped cookie", "a love song written on a slip of paper"]),
    ("Long distance", ["you miss me", "the time difference feels long", "you're at the airport",
                       "the countdown is over", "it's your first visit", "a package from me arrives",
                       "our video call drops", "you want to hear my voice", "you see a couple holding hands",
                       "you're counting the days", "you can't fall asleep without me", "we finally live in the same place"],
     ["a photo of us", "a card with both time zones", "a spritz of perfume or cologne on a card"]),
    ("First year", ["it's our first year together", "you want to remember our first date",
                    "you want to know when I fell for you", "we move in together", "we take our first trip together",
                    "we meet each other's families", "you want to know my favorite memory of us",
                    "you want to know how I'd describe us", "you want to dream about our future", "{A}", "{B}", "{ESLESME}"],
     ["a photo from your first month", "a printed message from early on", "a small keepsake from your first trip"]),
    ("Just because", ["it's an ordinary day", "you need a smile", "you need a hug", "you have nothing to do",
                      "it's Friday night", "you need a dance break", "you're hungry", "you want to play a game",
                      "you want to know what I'm thankful for", "you look up at the stars", "you can't stop thinking about me",
                      "you need a laugh"],
     ["your favorite snack", "a funny photo", "a handwritten compliment"]),
]

# ---------------------------------------------------------------- Hazine avi (G1-14): baslangic + 12 ipucu (4'u burc verisinden)
HAZINE_BASLANGIC = ("A treasure hunt for you: 12 clues, one at a time. Each clue tells you where to look next, and "
                    "the last one leads to your prize. Your first clue is in your hand.")
HAZINE = [
    "Clue one: look where the day begins and the coffee is made. Look near:",
    "You found it! Next, go where you rest your head at night. Look under or near:",
    "Well done. Now find the place where we keep our shoes. Look in:",
    "Keep going. The next one hides where the books or the remote live. Look near:",
    "Halfway there! Go where you can see yourself. Look beside:",
    "Next clue: somewhere cold. Look in:",
    "Getting warmer. Find the coziest blanket in the house. Look under:",
    "Last stop! Your prize is waiting where you would find me on a lazy Sunday. Look on:",
]
LINE_EK = "Write the hiding place here:"

# ---------------------------------------------------------------- Our Timeline (G1-8): 12 durak
ZAMAN_CIZELGESI = ["The day we met", "Our first date", "Our first kiss", "When we said I love you",
                   "Our first trip", "Our first holiday together", "Meeting the families", "Moving in together",
                   "Our biggest adventure", "A hard time we got through", "Our proudest moment", "Today"]

# ---------------------------------------------------------------- Mini kartlar / konfeti (G1-13)
MINI_KART = ["You + me", "Thinking of you", "Open me slowly", "Read this twice", "Just because", "Still my favorite",
             "Keep this one", "For later", "Smile", "Always yours", "Hello, you", "One more hug"]
