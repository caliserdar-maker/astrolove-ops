# -*- coding: utf-8 -*-
"""G2 Love Coupons v6: burctan bagimsiz metinler (ONERI v6 bolum 4). Burc / eslesme kuponlari metin_burc.py'de.
Mevcut 18 klasik kupon ve 8 tekrar etmeyen date night karti zengin_g2.py'den gelir (onayli metin).
'5 Love Languages' adi kullanilmaz (v6 risk notu): kendi adimiz 'Love Styles'.
Kurallar (K6): cinsiyetsiz, kehanet ve siralama yok, uzun / orta tire yok."""

# ---------------------------------------------------------------- 12 yeni klasik kupon (G2-1)
KLASIK_YENI = [
    "Good for one handwritten love letter", "Good for one car wash or bike tune-up, done by me",
    "Good for one hour of your favorite show, no complaints from me", "Good for one shoulder to cry on, any time",
    "Good for one homemade smoothie or milkshake", "Good for one bike ride together",
    "Good for one photo shoot, with me as your photographer", "Good for one sing-along in the car",
    "Good for one silly selfie session", "Good for one ice cream run, any time of year",
    "Good for one pillow fight, rematch allowed", "Good for one trip to your favorite shop, I carry the bags",
]
# Mevcut 12 date night kartinin 4'u kuponlarla yakin tekrar (v6 bolum 0 madde 3): playlist, piknik, kahve, film. Kalan 8:
DATE_ESKI_TUT = [
    "Cook a dish from a place you both want to visit", "Look for your zodiac signs among the stars",
    "Play a board game, loser makes dessert", "Take a walk and snap one photo every ten minutes",
    "Have breakfast for dinner", "Plan your dream trip on paper, every detail",
    "Write each other a short note, then read them aloud", "Watch the sunset with your phones put away",
]
DATE_ESKI_CIKAN = ["Make a playlist of songs from the year you met", "Have a picnic on the living room floor",
                   "Try a coffee place neither of you has been to", "Build a blanket fort and watch an old favorite movie"]

# ---------------------------------------------------------------- 24 yeni genel date night (G2-12; 12 element + 8 burc veriden)
DATE_YENI = [
    "Cook a three-course dinner where each of you makes one course", "Go to a local event you would normally skip",
    "Go to an open mic night and cheer for every act", "Make homemade pizza with the strangest toppings you dare",
    "Have an indoor camping night with a flashlight and snacks", "Visit a local museum on a free day and pick a favorite piece each",
    "Do a two-person workout, then reward yourselves", "Learn three phrases in a new language together",
    "Build something from a kit, a model, a birdhouse or a lamp", "Make a one-minute film on your phone, then premiere it",
    "Make paper boats and race them in a stream or a bathtub", "Make a two-person comic strip about your week",
    "Order a cuisine neither of you has tried and rate every dish", "Have a themed dinner night, costumes optional",
    "Try a new sport for an hour, even if you are terrible", "Paint small rocks with kind messages and hide them on a walk",
    "Go to a quiz night and invent a team name", "Learn one card trick each and perform it",
    "Make a scrapbook page about this month", "Take a cooking challenge: one mystery ingredient each",
    "Go to a pick-your-own farm or orchard", "Build the tallest tower you can from paper cups",
    "Have a dessert-first dinner", "Hold a tiny talent show for two",
]

# ---------------------------------------------------------------- 24 ozel gun kuponu (G2-4), 6'sar
OZEL_GUN = {
    "Birthday": ["Good for one birthday breakfast, candles included", "Good for one birthday song, sung badly but loudly",
                 "Good for one birthday cake baked by me", "Good for one extra wish, granted by me",
                 "Good for one birthday dinner at the place you pick", "Good for one birthday week of tiny surprises"],
    "Anniversary": ["Good for one recreated first date", "Good for one night with our photos from the very start",
                    "Good for one anniversary toast with our favorite drink", "Good for one new tradition, started this year",
                    "Good for one weekend getaway planned by me", "Good for one dance to our song"],
    "Valentine's Day": ["Good for one love song sung to you, slightly off-key", "Good for one red outfit date night",
                        "Good for one candlelit dessert for two", "Good for one dinner where you don't lift a finger",
                        "Good for one proper \"Be my Valentine?\" question", "Good for one rose and a reason"],
    "Long distance": ["Good for one 2-hour video date", "Good for one care package in the mail",
                      "Good for one movie watched together on a call", "Good for one surprise food delivery to your door",
                      "Good for one good-morning call in your time zone", "Good for one countdown calendar to our next visit"],
}

# ---------------------------------------------------------------- 80 Love Styles kuponu (G2-11), 5 x 16
STIL = ["Kind Words", "Helping Hands", "Little Gifts", "Time Together", "Close and Cozy"]
STIL_ACIKLAMA = {
    "Kind Words": "Feels loved through words: praise, thanks and things said out loud.",
    "Helping Hands": "Feels loved when someone lightens the load and helps without being asked.",
    "Little Gifts": "Feels loved through small, thoughtful things chosen with care.",
    "Time Together": "Feels loved through undivided attention and shared time.",
    "Close and Cozy": "Feels loved through hugs, touch and being physically close.",
}
LOVE_STYLES = {
    "Kind Words": [
        "Good for one sticky note trail of compliments around the house", "Good for one voice message about why I love you",
        "Good for three things I admire about you, said out loud", "Good for one toast in your honor at dinner",
        "Good for one bedtime list of the best parts of your day", "Good for one proud brag about you to a friend",
        "Good for one thank-you note for something you always do", "Good for one story told in your honor",
        "Good for one morning text that makes you smile", "Good for one pep talk before a big day",
        "Good for one list of ten reasons I'm proud of you", "Good for one letter about what I've learned from you",
        "Good for one encouraging note tucked in your bag", "Good for one \"I believe in you\" speech, on demand",
        "Good for one compliment about something nobody else notices", "Good for one written promise for the year ahead"],
    "Helping Hands": [
        "Good for one week of taking out the trash", "Good for one fully cleaned kitchen after dinner",
        "Good for one load of laundry, washed, folded and put away", "Good for one fixed thing from your list",
        "Good for one packed lunch for your busy day", "Good for one grocery run, list in hand",
        "Good for one tidy-up of your desk or workspace", "Good for a made bed every morning for a week",
        "Good for one meal prep for the week ahead", "Good for one plant care week, watering included",
        "Good for one wrapped gift for someone on your list", "Good for one phone call you dread, made by me",
        "Good for one organized closet or drawer", "Good for an emptied dishwasher every day for a week",
        "Good for one ironed outfit for a special day", "Good for one appointment booked for you"],
    "Little Gifts": [
        "Good for one bouquet of flowers, picked by me", "Good for one favorite snack, delivered",
        "Good for one small book I think you'll love", "Good for one handmade card",
        "Good for one mug of your favorite drink, brought to you", "Good for one souvenir from my next trip",
        "Good for one pair of cozy socks", "Good for one framed photo of us",
        "Good for one new plant, picked out together", "Good for one treat from your favorite bakery",
        "Good for one candle in a scent you choose", "Good for one bookmark made by me",
        "Good for one magazine or comic of your choice", "Good for one jar of homemade cookies",
        "Good for one keychain that reminds me of you", "Good for one postcard mailed to you, even if we live together"],
    "Time Together": [
        "Good for one afternoon at a farmers market", "Good for one frisbee afternoon in the park",
        "Good for one day trip to a town we've never visited", "Good for one baking afternoon",
        "Good for one afternoon of flying a kite", "Good for one trip to the zoo",
        "Good for one mini golf match", "Good for one trip to a fair or an amusement park",
        "Good for one hike on a trail you pick", "Good for one bowling night",
        "Good for one afternoon of thrift shopping", "Good for one phone-free dinner out",
        "Good for one volunteering day together", "Good for one afternoon at a bookstore cafe",
        "Good for one ice skating or roller skating date", "Good for one tour of our own city, like tourists"],
    "Close and Cozy": [
        "Good for one back-to-back reading hour", "Good for one head scratch while we watch something",
        "Good for one foot rub with lotion", "Good for one forehead kiss on demand",
        "Good for one hand held for the whole walk", "Good for one nap together on a lazy afternoon",
        "Good for one hair brushing or braiding session", "Good for one warm blanket wrapped around you, by me",
        "Good for one goodnight kiss, extra long", "Good for one spooning position of your choice",
        "Good for one quiet minute, forehead to forehead", "Good for one warm towel straight from the dryer",
        "Good for one arm around you at the movies", "Good for one evening of sitting as close as possible",
        "Good for one nose-to-nose good morning", "Good for one hug from behind while you cook"],
}

# Stil testi (G2-11): 12 soru, A-E = STIL sirasi
STIL_TEST = [
    ("After a long day, what feels best?", ["Hearing that I did well", "Dinner already made for me",
                                           "A small treat waiting for me", "An evening with no screens, just us",
                                           "A long hug on the couch"]),
    ("Which surprise would make you smile most?", ["A note telling me why I'm loved", "A chore I hate, already done",
                                                  "A little gift that shows you know me", "A day planned just for us",
                                                  "Being pulled in for a cuddle"]),
    ("When you feel low, what helps?", ["Kind, encouraging words", "Someone taking a task off my plate",
                                       "A thoughtful little something", "Company and full attention", "Being held"]),
    ("What hurts most?", ["Harsh words or no praise at all", "Being left to do everything alone",
                          "A forgotten special day", "Plans canceled or half attention", "Distance and no touch"]),
    ("Your ideal birthday includes:", ["A heartfelt speech or card", "Everything organized for me",
                                       "A gift chosen with care", "A whole day together", "Lots of hugs"]),
    ("Which memory do you treasure?", ["Something kind someone told me", "A time someone helped me through a mess",
                                       "A small gift I still keep", "A trip or day spent side by side",
                                       "A moment of holding hands"]),
    ("How do you show love without thinking?", ["I compliment people", "I help with things",
                                               "I bring little presents", "I make time for people", "I hug people"]),
    ("Which coupon would you redeem first?", ["A pep talk on demand", "An emptied dishwasher all week", "A treat delivered",
                                             "A day trip together", "A long nap together"]),
    ("On a busy week, what do you need?", ["Encouragement", "Practical help", "A small pick-me-up",
                                           "One protected evening together", "A hug at the door"]),
    ("What makes you feel noticed?", ["Being thanked out loud", "Someone fixing what I mentioned once",
                                      "A gift that remembers a detail", "Someone putting the phone away",
                                      "A hand on my back"]),
    ("Pick a perfect Sunday:", ["Long talks and compliments", "A clean, calm home", "Breakfast with a surprise",
                                "Doing something new together", "Staying close all day"]),
    ("Which words mean the most?", ["I'm proud of you", "Let me do that", "I saw this and thought of you",
                                    "I cleared my day for you", "Come here"]),
]

# ---------------------------------------------------------------- 9 ozel kart (G2-6) + sahip / arka / kural karti
OZEL_KART = [
    ("WILD CARD", "Good for anything you want"), ("WILD CARD", "Good for anything you want"),
    ("WILD CARD", "Good for anything you want"),
    ("RAIN CHECK", "Play this card to move a coupon to a better day. Later, not never."),
    ("PAUSE BUTTON", "Pause any disagreement for ten minutes, then try again kindly."),
    ("DO-OVER", "Redo one moment that didn't go the way we hoped."),
    ("DOUBLE UP", "Use with any coupon to enjoy it twice."),
    ("SWAP", "Trade one coupon for any other coupon in this book."),
    ("SURPRISE ME", "Hand this over and I'll pick a coupon to surprise you with."),
]
KURALLAR = [
    "Coupons never expire, unless a date is written on them.", "Show the coupon to use it, then hand it over.",
    "One coupon at a time. A Double Up card lets you enjoy one coupon twice.", "No coupon can be refused. To move one to another day, play a Rain Check.",
    "A promise made with a coupon is a promise kept.", "Coupons are used with a smile and honored with a thank you.",
    "Blank coupons are filled in by the giver.", "Lost coupons can be replaced, because love is generous.",
]

# ---------------------------------------------------------------- 12 kapak (G2-8); burc kapaklari koddan (Happy <Burc> Season)
KAPAK = ["Love Coupons", "Happy Valentine's Day", "Happy Anniversary", "Happy Birthday", "Merry Christmas",
         "For the One I Love", "Long Distance Love", "Just Because", "Our First Year", "Just Married"]

# ---------------------------------------------------------------- 48 soru karti (G2-13)
SORU_DESTE = {
    "Get to Know": [
        "What was your favorite toy as a kid?", "Which smell takes you straight back to childhood?",
        "What is a skill you wish you had?", "What was your very first job?", "What food could you eat every day?",
        "Which place in the world do you most want to see?", "What song do you know every word to?",
        "What was the best day of your childhood?", "What are you secretly great at?",
        "Which book or film changed how you see things?", "Who was your favorite teacher, and why?",
        "What is your perfect weekend morning?"],
    "Deep Talk": [
        "When do you feel most like yourself?", "What is something you have changed your mind about?",
        "What does a good life look like to you?", "What fear would you like to let go of?",
        "What lesson did you learn the hard way?", "When were you most proud of us?",
        "What do you need more of from me?", "What does trust mean to you?", "Which moment shaped who you are?",
        "What do you hope people remember about you?", "What makes you feel loved on a hard day?",
        "What dream have you told very few people?"],
    "Playful": [
        "If we were a famous duo, who would we be?", "What would our team name be?",
        "Which superpower would you want for one day?", "What would you name a pet dragon?",
        "Which animal am I most like?", "If our life were a movie, what would it be called?",
        "What is the worst haircut you have ever had?", "If you could eat only one color of food for a week, which color?",
        "What would you do with an extra hour every day?", "Which fictional world would you live in?",
        "What is your most useless talent?", "If we opened a shop together, what would it sell?"],
    "Zodiac": [
        "Which trait of your sign do you see in yourself?", "Which trait of my sign do you see in me?",
        "Do you believe in astrology a little, a lot or not at all?", "If our two signs were a meal, what would it be?",
        "Fire, earth, air or water: which element feels like you?", "What would a perfect day in {a} season look like?",
        "What would a perfect day in {b} season look like?", "If we named a star together, what would we call it?",
        "Which planet matches your mood today?", "What would your sign order on a first date?",
        "Which zodiac animal would you want as a pet?", "What do you love most about our signs together?"],
}

# ---------------------------------------------------------------- oyunlar (G2-14)
TEST_GENEL = ["What is their go-to comfort food?", "What would they do with a free Saturday?",
              "Which smell do they love?", "What is their biggest pet peeve?",
              "Who do they call first with good news?", "What did they want to be as a kid?",
              "What makes them laugh every time?", "What is their favorite way to relax?"]
BINGO = [
    "Use a Kind Words coupon", "Use a coupon on a Monday", "Use a coupon before 9 am", "Use a coupon at a new place",
    "Use a Helping Hands coupon", "Use a coupon outdoors", "Use a sign coupon", "Play a Wild Card",
    "Use a Little Gifts coupon", "Use a coupon in the rain", "Use a date night card", "Use a coupon written just for you",
    "Use a Time Together coupon", "Use a coupon on a weekend", "Use a You two coupon", "Answer three question cards",
    "Use a Close and Cozy coupon", "Use a coupon at someone else's home", "Play the Pause Button", "Use a coupon at night",
    "Use a birthday or anniversary coupon", "Use two coupons in one day", "Spin the zodiac wheel", "Take the style quiz together",
]
# Burc carki: 12 dilim, yalniz isaret + etkinlik (K8 oyun sayfasinda gecerli degil; ad yazilmaz)
CARK = {"ARIES": "Race to the door", "TAURUS": "Share a snack", "GEMINI": "Tell a joke", "CANCER": "Look at an old photo",
        "LEO": "Give a compliment", "VIRGO": "Tidy one thing", "LIBRA": "Slow dance", "SCORPIO": "Share one secret",
        "SAGITTARIUS": "Plan a trip", "CAPRICORN": "Set a goal", "AQUARIUS": "Try something odd", "PISCES": "Hum a love song"}

# ---------------------------------------------------------------- planlayici, kutu, rehber
PLANLAYICI = ["Idea", "Date", "Budget", "Who plans", "Best moment", "Rating"]
