"""Canli ceviriden yeni ceviri: yalniz (eski -> yeni) parcalar degisir. {A}/{B}: burclarin Ingilizce adi (form kutusuna yazilacak soz)."""
import re

R = "Midnight Blue, Deep Black, Pure White, Burgundy Night, Emerald Night"
S = "5 x 7, 8 x 10, 11 x 14, 12 x 16, 12 x 18, 16 x 20, 16 x 24, 18 x 24, 20 x 30, 24 x 36"
K = "Two Signs, One Bond"
D = {
"de": [
 ("⭐ Wählen Sie Ihre Farbe und Größe.", f"⭐ Wählen Sie eine Farbe: {R} oder Light Cream.\n⭐ Wählen Sie eine Größe."),
 ("⭐ Geben Sie für jedes Sternzeichen einen Namen und Ihre Botschaft ein.", f"⭐ Füllen Sie alle drei Felder aus: einen Namen für jedes Sternzeichen und Ihre Botschaft oder ein Datum. Lieber die Namen der Sternzeichen? Schreiben Sie {{A}} in das erste Namensfeld und {{B}} in das zweite. Keine Idee für eine Botschaft? Schreiben Sie: {K}"),
 ("Namen: bis zu 11 Buchstaben, nur A bis Z", "Namen: bis zu 11 Zeichen einschließlich Leerzeichen, nur Buchstaben von A bis Z"),
 ("in Ihrem Etsy-Konto → „Käufe und Bewertungen“ zum Herunterladen bereit, im Webbrowser (nicht in der Etsy-App)", "in Ihrem Etsy-Konto unter „Käufe und Bewertungen“ zum Herunterladen bereit. Bitte laden Sie sie im Webbrowser herunter, nicht in der Etsy-App"),
 ("⭐ Eine hochauflösende JPG-Datei, 300 dpi in der gewählten Größe.", f"⭐ Eine hochauflösende JPG-Datei, 300 dpi, erstellt für die eine Größe, die Sie wählen.\n⭐ 13 Größen zur Auswahl. In Zoll: {S}. DIN-Formate: A4, A3, A2."),
 ("Farben können je nach Bildschirm und Drucker abweichen.", "Farben können je nach Bildschirm, Papier und Drucker abweichen."),
 ("Digitale Dateien können nach der Lieferung", "Personalisierte digitale Dateien können nach der Lieferung"),
],
"fr": [
 ("⭐ Choisissez votre couleur et votre taille.", f"⭐ Choisissez une couleur : {R} ou Light Cream.\n⭐ Choisissez une taille."),
 ("⭐ Saisissez un prénom pour chaque signe et votre message.", f"⭐ Remplissez les trois champs : un prénom pour chaque signe et votre message ou une date. Vous préférez les noms des signes ? Écrivez {{A}} dans le premier champ de prénom et {{B}} dans le second. Pas d'idée de message ? Écrivez : {K}"),
 ("Prénoms : jusqu'à 11 lettres, de A à Z uniquement", "Prénoms : jusqu'à 11 caractères, espaces compris, lettres de A à Z uniquement"),
 ("est disponible au téléchargement dans les 12 heures depuis votre compte Etsy → Achats et avis, sur un navigateur web (pas dans l'application Etsy)", "est disponible au téléchargement dans les 12 heures dans votre compte Etsy, rubrique Achats et avis. Merci de le télécharger depuis un navigateur web, pas dans l'application Etsy"),
 ("⭐ Un fichier JPG haute résolution, 300 dpi à la taille choisie.", f"⭐ Un fichier JPG haute résolution, 300 dpi, préparé pour la seule taille que vous choisissez.\n⭐ 13 tailles au choix. En pouces : {S}. Formats A : A4, A3, A2."),
 ("selon l'écran et l'imprimante.", "selon l'écran, le papier et l'imprimante."),
 ("Les fichiers numériques ne peuvent pas être retournés", "Les fichiers numériques personnalisés ne peuvent pas être retournés"),
],
"es": [
 ("⭐ Elige tu color y tamaño.", f"⭐ Elige un color: {R} o Light Cream.\n⭐ Elige un tamaño."),
 ("⭐ Escribe un nombre para cada signo y tu mensaje.", f"⭐ Rellena los tres campos: un nombre para cada signo y tu mensaje o una fecha. ¿Prefieres los nombres de los signos? Escribe {{A}} en el primer campo de nombre y {{B}} en el segundo. ¿No se te ocurre un mensaje? Escribe: {K}"),
 ("Nombres: hasta 11 letras, solo de la A a la Z", "Nombres: hasta 11 caracteres, espacios incluidos, solo letras de la A a la Z"),
 ("desde tu cuenta de Etsy → Compras y reseñas, en un navegador web (no en la app de Etsy)", "en tu cuenta de Etsy, en Compras y reseñas. Descárgalo en un navegador web, no en la app de Etsy"),
 ("⭐ Un archivo JPG de alta resolución, a 300 dpi en el tamaño que elijas.", f"⭐ Un archivo JPG de alta resolución, a 300 dpi, preparado para el único tamaño que elijas.\n⭐ 13 tamaños para elegir. En pulgadas: {S}. Formatos A: A4, A3, A2."),
 ("según la pantalla y la impresora.", "según la pantalla, el papel y la impresora."),
 ("Los archivos digitales no admiten devolución", "Los archivos digitales personalizados no admiten devolución"),
],
"it": [
 ("⭐ Scegli il colore e la misura.", f"⭐ Scegli un colore: {R} o Light Cream.\n⭐ Scegli una misura."),
 ("⭐ Scrivi un nome per ogni segno e il tuo messaggio.", f"⭐ Compila tutti e tre i campi: un nome per ogni segno e il tuo messaggio o una data. Preferisci i nomi dei segni? Scrivi {{A}} nel primo campo del nome e {{B}} nel secondo. Non hai in mente un messaggio? Scrivi: {K}"),
 ("Nomi: fino a 11 lettere, solo dalla A alla Z", "Nomi: fino a 11 caratteri, spazi inclusi, solo lettere dalla A alla Z"),
 ("dal tuo account Etsy → Acquisti e recensioni, da un browser web (non dall'app Etsy)", "nel tuo account Etsy, in Acquisti e recensioni. Scaricalo da un browser web, non dall'app Etsy"),
 ("⭐ Un file JPG ad alta risoluzione, 300 dpi nella misura che scegli.", f"⭐ Un file JPG ad alta risoluzione, 300 dpi, preparato per l'unica misura che scegli.\n⭐ 13 misure tra cui scegliere. In pollici: {S}. Formati A: A4, A3, A2."),
 ("a seconda dello schermo e della stampante.", "a seconda dello schermo, della carta e della stampante."),
 ("I file digitali non possono essere restituiti", "I file digitali personalizzati non possono essere restituiti"),
],
"nl": [
 ("⭐ Kies je kleur en formaat.", f"⭐ Kies een kleur: {R} of Light Cream.\n⭐ Kies een formaat."),
 ("⭐ Typ voor elk sterrenbeeld een naam, plus je boodschap.", f"⭐ Vul alle drie de velden in: een naam voor elk sterrenbeeld en je boodschap of een datum. Liever de namen van de sterrenbeelden? Typ {{A}} in het eerste naamveld en {{B}} in het tweede. Geen boodschap in gedachten? Typ: {K}"),
 ("Namen: tot 11 letters, alleen A tot Z", "Namen: tot 11 tekens, inclusief spaties, alleen de letters A tot Z"),
 ("staat je bestand binnen 12 uur klaar om te downloaden via je Etsy-account → Aankopen en beoordelingen, in een webbrowser (niet in de Etsy-app)", "staat je bestand binnen 12 uur klaar om te downloaden in je Etsy-account, onder Aankopen en beoordelingen. Download het in een webbrowser, niet in de Etsy-app"),
 ("⭐ Eén JPG-bestand in hoge resolutie, 300 dpi in het formaat dat je kiest.", f"⭐ Eén JPG-bestand in hoge resolutie, 300 dpi, gemaakt voor het ene formaat dat je kiest.\n⭐ 13 formaten om uit te kiezen. In inches: {S}. A-formaten: A4, A3, A2."),
 ("Kleuren kunnen per scherm en printer verschillen.", "Kleuren kunnen per scherm, papier en printer verschillen."),
 ("Digitale bestanden kunnen na levering", "Gepersonaliseerde digitale bestanden kunnen na levering"),
],
"sv": [
 ("⭐ Välj din färg och storlek.", f"⭐ Välj en färg: {R} eller Light Cream.\n⭐ Välj en storlek."),
 ("⭐ Skriv ett namn för varje tecken och ditt meddelande.", f"⭐ Fyll i alla tre fälten: ett namn för varje stjärntecken och ditt meddelande eller ett datum. Vill du hellre ha stjärntecknens namn? Skriv {{A}} i det första namnfältet och {{B}} i det andra. Har du inget meddelande i åtanke? Skriv: {K}"),
 ("Namn: upp till 11 bokstäver, endast A till Z", "Namn: upp till 11 tecken inklusive mellanslag, endast bokstäverna A till Z"),
 ("inom 12 timmar från ditt Etsy-konto → Köp och recensioner, i en webbläsare (inte i Etsy-appen)", "inom 12 timmar i ditt Etsy-konto, under Köp och recensioner. Ladda ner den i en webbläsare, inte i Etsy-appen"),
 ("⭐ En högupplöst JPG-fil, 300 dpi i den storlek du väljer.", f"⭐ En högupplöst JPG-fil, 300 dpi, gjord för den storlek du väljer.\n⭐ 13 storlekar att välja mellan. I tum: {S}. A-format: A4, A3, A2."),
 ("beroende på skärm och skrivare.", "beroende på skärm, papper och skrivare."),
 ("Digitala filer kan inte returneras", "Personligt anpassade digitala filer kan inte returneras"),
],
"pl": [
 ("⭐ Wybierz kolor i rozmiar.", f"⭐ Wybierz kolor: {R} lub Light Cream.\n⭐ Wybierz rozmiar."),
 ("⭐ Wpisz po jednym imieniu dla każdego znaku oraz dedykację.", f"⭐ Wypełnij wszystkie trzy pola: po jednym imieniu dla każdego znaku oraz dedykację lub datę. Wolisz nazwy znaków? Wpisz {{A}} w pierwszym polu na imię i {{B}} w drugim. Nie masz pomysłu na dedykację? Wpisz: {K}"),
 ("Imiona: do 11 liter, tylko od A do Z", "Imiona: do 11 znaków łącznie ze spacjami, tylko litery od A do Z"),
 ("na Twoim koncie Etsy → Zakupy i recenzje, w przeglądarce internetowej (nie w aplikacji Etsy)", "na Twoim koncie Etsy, w sekcji Zakupy i recenzje. Pobierz go w przeglądarce internetowej, nie w aplikacji Etsy"),
 ("⭐ Jeden plik JPG w wysokiej rozdzielczości, 300 dpi w wybranym rozmiarze.", f"⭐ Jeden plik JPG w wysokiej rozdzielczości, 300 dpi, przygotowany w jednym wybranym rozmiarze.\n⭐ 13 rozmiarów do wyboru. W calach: {S}. Formaty A: A4, A3, A2."),
 ("w zależności od ekranu i drukarki.", "w zależności od ekranu, papieru i drukarki."),
 ("Plików cyfrowych nie można zwrócić", "Spersonalizowanych plików cyfrowych nie można zwrócić"),
],
"ja": [
 ("⭐ 色とサイズをお選びください。", f"⭐ 色をお選びください：{R.replace(", ", "、")}、Light Cream。\n⭐ サイズをお選びください。"),
 ("⭐ それぞれの星座にお名前をひとつずつと、メッセージをご入力ください。", f"⭐ 3つの欄すべてにご入力ください：それぞれの星座の方のお名前をおひとりずつと、メッセージまたは日付。星座名をご希望の場合は、1つ目のお名前欄に{{A}}、2つ目に{{B}}とご入力ください。メッセージが思いつかない場合は、次のようにご入力ください：{K}"),
 ("お名前：11文字まで、AからZ（ローマ字）のみ、大文字で印刷します。", "お名前：スペースを含めて11文字まで、AからZ（ローマ字）のみ、大文字で印刷します。"),
 ("ご承認から12時間以内に、ウェブブラウザ（Etsyアプリ以外）でEtsyアカウント → 購入履歴とレビューからファイルをダウンロードできるようになります。", "ご承認から12時間以内に、Etsyアカウントの「購入履歴とレビュー」からファイルをダウンロードできるようになります。Etsyアプリではなく、ウェブブラウザでダウンロードしてください。"),
 ("⭐ 高解像度のJPGファイルひとつ、お選びのサイズで300 dpi。", f"⭐ 高解像度のJPGファイルひとつ、300 dpi。お選びいただいた1つのサイズに合わせてお作りします。\n⭐ サイズは13種類。インチ：{S.replace(", ", "、")}。Aサイズ：A4、A3、A2。"),
 ("画面やプリンターによって色味が", "画面、用紙、プリンターによって色味が"),
 ("デジタルファイルは、お届け後の返品はできません。", "名入れのデジタルファイルは、お届け後の返品はできません。"),
],
"ru": [
 ("⭐ Выберите цвет и размер.", f"⭐ Выберите цвет: {R} или Light Cream.\n⭐ Выберите размер."),
 ("⭐ Впишите по одному имени для каждого знака и вашу надпись.", f"⭐ Заполните все три поля: по одному имени для каждого знака и вашу надпись или дату. Хотите названия знаков вместо имён? Напишите {{A}} в первом поле для имени и {{B}} во втором. Нет идеи для надписи? Напишите: {K}"),
 ("Имена: до 11 букв, только латинские буквы от A до Z", "Имена: до 11 символов вместе с пробелами, только латинские буквы от A до Z"),
 ("в течение 12 часов в аккаунте Etsy → «Покупки и отзывы» (Purchases & Reviews), в веб-браузере (не в приложении Etsy)", "в течение 12 часов в вашем аккаунте Etsy, в разделе «Покупки и отзывы» (Purchases & Reviews). Скачивайте его в веб-браузере, а не в приложении Etsy"),
 ("⭐ Один файл JPG в высоком разрешении, 300 dpi в выбранном размере.", f"⭐ Один файл JPG в высоком разрешении, 300 dpi, подготовленный для одного выбранного вами размера.\n⭐ 13 размеров на выбор. В дюймах: {S}. Форматы A: A4, A3, A2."),
 ("в зависимости от экрана и принтера.", "в зависимости от экрана, бумаги и принтера."),
 ("Цифровые файлы не подлежат возврату", "Персонализированные цифровые файлы не подлежат возврату"),
],
}


IKI_KUTU = {        # iki ayri burc: birinci kutuya {A}, ikinciye {B}   ->   ayni burc: iki kutuya da {A}
"de": ("Schreiben Sie {A} in das erste Namensfeld und {B} in das zweite.", "Schreiben Sie {A} in beide Namensfelder."),
"fr": ("Écrivez {A} dans le premier champ de prénom et {B} dans le second.", "Écrivez {A} dans les deux champs de prénom."),
"es": ("Escribe {A} en el primer campo de nombre y {B} en el segundo.", "Escribe {A} en los dos campos de nombre."),
"it": ("Scrivi {A} nel primo campo del nome e {B} nel secondo.", "Scrivi {A} in entrambi i campi del nome."),
"nl": ("Typ {A} in het eerste naamveld en {B} in het tweede.", "Typ {A} in beide naamvelden."),
"sv": ("Skriv {A} i det första namnfältet och {B} i det andra.", "Skriv {A} i båda namnfälten."),
"pl": ("Wpisz {A} w pierwszym polu na imię i {B} w drugim.", "Wpisz {A} w obu polach na imię."),
"ja": ("1つ目のお名前欄に{A}、2つ目に{B}とご入力ください。", "両方のお名前欄に{A}とご入力ください。"),
"ru": ("Напишите {A} в первом поле для имени и {B} во втором.", "Напишите {A} в обоих полях для имени."),
}


# 12 Yengecli ilanin ilk cumlesinde urunu yalniz Yengec gibi anlatan fazla soz (Serdar 26 Ara 2026 05:22 UTC "Evet"); sonuc oteki 66 ilanin cumlesiyle birebir ayni
YENGEC = {
"de": ("personalisiertes Krebs Sternzeichen-Bild", "personalisiertes Sternzeichen-Bild"),
"fr": ("un zodiaque Cancer personnalisé à imprimer", "un zodiaque personnalisé à imprimer"),
"es": ("un zodiaco Cáncer personalizado para imprimir", "un zodiaco personalizado para imprimir"),
"it": ("uno zodiaco Cancro personalizzato da stampare", "uno zodiaco personalizzato da stampare"),
"nl": ("een gepersonaliseerd Kreeft sterrenbeeld om te printen", "een gepersonaliseerd sterrenbeeld om te printen"),
"sv": ("en personlig stjärnteckensbild med Kräftan att skriva ut", "en personlig stjärnteckensbild att skriva ut"),
"pl": ("spersonalizowany zodiak do druku ze znakiem Rak z oboma", "spersonalizowany zodiak do druku z oboma"),
"ja": ("名入れの蟹座アート（印刷用データ）", "名入れの星座アート（印刷用データ）"),
"ru": ("именной зодиак для печати со знаком Рак,", "именной зодиак для печати,"),
}


def yengec(dil, t):
    e, y = YENGEC[dil]
    if t.count(e) != 1:
        raise SystemExit(f"DUR: ceviri parcasi {dil}: {t.count(e)} kez bulundu: {e[:50]!r}")
    return t.replace(e, y)


def yeni(dil, t, A, B):
    """Her parca metinde TAM BIR kez gecmeli; yoksa DUR (ceviri tahmin edilmez)."""
    if "Cancer" in (A, B):
        t = yengec(dil, t)
    for e, y in D[dil]:
        if t.count(e) != 1:
            raise SystemExit(f"DUR: ceviri parcasi {dil}: {t.count(e)} kez bulundu: {e[:50]!r}")
        if "{A}" in y and A == B:
            iki, bir = IKI_KUTU[dil]
            assert y.count(iki) == 1, dil
            y = y.replace(iki, bir)
        t = t.replace(e, y.replace("{A}", A).replace("{B}", B))
    return t.replace("⭐", "✦")


# ---------------------------------------------------------------- surum 2 (30 Ara 2026): kalan 42 ilan (grup 4, 5, 6; planda "ceviri_surum": 2). Yazilmis 36 ilanin metni ve ozeti degismez.
# ARTWORK NOTE cumlesi (etsy_common) BILEREK yok: beyan kapisi o cumleyi birebir arar, degisirse yazim durur.
DUZELT = [        # her parca metinde TAM BIR kez gecmeli
('ru', "Мы отправим вам предпросмотр в Etsy Messages в течение 12 часов.", "Мы отправим вам предпросмотр в сообщениях Etsy в течение 12 часов."),
('fr', "un zodiaque personnalisé à imprimer", "une illustration zodiacale personnalisée à imprimer"),
('es', "un zodiaco personalizado para imprimir", "una ilustración zodiacal personalizada para imprimir"),
('it', "uno zodiaco personalizzato da stampare", "un'illustrazione zodiacale personalizzata da stampare"),
('nl', "een gepersonaliseerd sterrenbeeld om te printen", "een gepersonaliseerde sterrenbeeldillustratie om te printen"),
('pl', "spersonalizowany zodiak do druku", "spersonalizowana grafika zodiakalna do druku"),
('ru', "именной зодиак для печати", "именная зодиакальная иллюстрация для печати"),
# 30 Ara 2026, Merkez istedi (Serdar karari YOK, yazim onayinda soylenir): ilk cumle (24) ve 'for our shop' (23). Ingilizcesi planda "aciklama"
('de', "für unseren Etsy-Shop", "für unseren Shop"),
('de', "NUR DIGITALER DOWNLOAD (es wird kein gedrucktes Exemplar geliefert):", "PERSONALISIERTE DIGITALE DATEI, für Ihre Bestellung erstellt. Wir senden Ihnen innerhalb von 12 Stunden eine Vorschau, und Ihre Datei ist innerhalb von 12 Stunden nach Ihrer Freigabe fertig. Es wird kein gedrucktes Exemplar geliefert."),
('fr', "pour notre boutique Etsy", "pour notre boutique"),
('fr', "TÉLÉCHARGEMENT NUMÉRIQUE UNIQUEMENT (aucun tirage physique n'est envoyé) : art mural", "FICHIER NUMÉRIQUE PERSONNALISÉ, créé pour votre commande. Nous vous envoyons un aperçu dans les 12 heures, et votre fichier est prêt dans les 12 heures suivant votre validation. Aucun tirage physique n'est envoyé. Art mural"),
('es', "para nuestra tienda de Etsy", "para nuestra tienda"),
('es', "SOLO DESCARGA DIGITAL (no se envía ninguna lámina impresa): cuadro", "ARCHIVO DIGITAL PERSONALIZADO, hecho para tu pedido. Te enviamos una vista previa en un plazo de 12 horas, y tu archivo está listo en las 12 horas siguientes a tu aprobación. No se envía ninguna lámina impresa. Cuadro"),
('it', "per il nostro negozio Etsy", "per il nostro negozio"),
('it', "SOLO DOWNLOAD DIGITALE (nessuna stampa fisica viene inviata): quadro", "FILE DIGITALE PERSONALIZZATO, creato per il tuo ordine. Ti inviamo un'anteprima entro 12 ore e il tuo file è pronto entro 12 ore dalla tua approvazione. Nessuna stampa fisica viene inviata. Quadro"),
('nl', "voor onze Etsy-winkel", "voor onze winkel"),
('nl', "ALLEEN DIGITALE DOWNLOAD (er wordt geen fysieke print opgestuurd):", "GEPERSONALISEERD DIGITAAL BESTAND, gemaakt voor jouw bestelling. We sturen je binnen 12 uur een voorbeeld en je bestand is klaar binnen 12 uur na je goedkeuring. Er wordt geen fysieke print opgestuurd."),
('sv', "för vår Etsy-butik", "för vår butik"),
('sv', "ENDAST DIGITAL NEDLADDNING (vi skickar inget fysiskt tryck): väggkonst", "PERSONLIG DIGITAL FIL, gjord för din beställning. Vi skickar en förhandsvisning inom 12 timmar, och din fil är klar inom 12 timmar efter att du har godkänt den. Vi skickar inget fysiskt tryck. Väggkonst"),
('pl', "dla naszego sklepu na Etsy", "dla naszego sklepu"),
('pl', "TYLKO PLIK CYFROWY DO POBRANIA (nie wysyłamy żadnego wydruku): obraz", "SPERSONALIZOWANY PLIK CYFROWY, przygotowany na Twoje zamówienie. W ciągu 12 godzin wyślemy Ci podgląd, a plik będzie gotowy w ciągu 12 godzin od Twojej akceptacji. Nie wysyłamy żadnego wydruku. Obraz"),
('ja', "私たちのEtsyショップのために", "私たちのショップのために"),
('ja', "デジタルダウンロード専用（印刷物はお届けしません）。", "ご注文ごとにお作りする名入れデジタルファイルです。12時間以内にプレビューをお送りし、ご承認後12時間以内にファイルをご用意します。印刷物はお届けしません。"),
('ru', "для нашего магазина на Etsy", "для нашего магазина"),
('ru', "ТОЛЬКО ЦИФРОВОЙ ФАЙЛ ДЛЯ СКАЧИВАНИЯ (печатный экземпляр не высылается): картина", "ИМЕННОЙ ЦИФРОВОЙ ФАЙЛ, созданный для вашего заказа. Мы отправим вам предпросмотр в течение 12 часов, а файл будет готов в течение 12 часов после вашего одобрения. Печатный экземпляр не высылается. Картина"),
]
IT_HEDIYE = ("è un regalo significativo per {A} o per {B} per compleanni", "è un regalo significativo per i segni {A} e {B}, per compleanni")
IT_HEDIYE_AYNI = ("è un regalo significativo per {A} per compleanni", "è un regalo significativo per il segno {A}, per compleanni")
S12 = "Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces".split()
BURC = {'de':'Widder Stier Zwillinge Krebs Löwe Jungfrau Waage Skorpion Schütze Steinbock Wassermann Fische','fr':'Bélier Taureau Gémeaux Cancer Lion Vierge Balance Scorpion Sagittaire Capricorne Verseau Poissons',
'es':'Aries Tauro Géminis Cáncer Leo Virgo Libra Escorpio Sagitario Capricornio Acuario Piscis','it':'Ariete Toro Gemelli Cancro Leone Vergine Bilancia Scorpione Sagittario Capricorno Acquario Pesci',
'nl':'Ram Stier Tweelingen Kreeft Leeuw Maagd Weegschaal Schorpioen Boogschutter Steenbok Waterman Vissen','sv':'Väduren Oxen Tvillingarna Kräftan Lejonet Jungfrun Vågen Skorpionen Skytten Stenbocken Vattumannen Fiskarna',
'pl':'Baran Byk Bliźnięta Rak Lew Panna Waga Skorpion Strzelec Koziorożec Wodnik Ryby','ja':'牡羊座 牡牛座 双子座 蟹座 獅子座 乙女座 天秤座 蠍座 射手座 山羊座 水瓶座 魚座','ru':'Овен Телец Близнецы Рак Лев Дева Весы Скорпион Стрелец Козерог Водолей Рыбы'}
BURC = {d: dict(zip(S12, x.split(), strict=True)) for d, x in BURC.items()}
# baslik, poster es, takvim, tek burc poster, tek burc dijital
BAG = {
'de': ('MEHR FÜR {A} & {B}', 'Wandposter-Version:', 'Paarkalender 2027:', 'Wandposter {X}:', '{X} zum Ausdrucken:'),
'fr': ('PLUS POUR {A} & {B}', 'Version affiche murale :', 'Calendrier de couple 2027 :', 'Affiche murale {X} :', 'Fichier {X} à imprimer :'),
'es': ('MÁS PARA {A} Y {B}', 'Versión en póster:', 'Calendario de pareja 2027:', 'Póster de {X}:', 'Archivo de {X} para imprimir:'),
'it': ('ALTRO PER {A} E {B}', 'Versione poster da parete:', 'Calendario di coppia 2027:', 'Poster da parete {X}:', 'File {X} da stampare:'),
'nl': ('MEER VOOR {A} & {B}', 'Wandposterversie:', 'Koppelkalender 2027:', 'Wandposter {X}:', 'Printbaar bestand {X}:'),
'sv': ('MER FÖR {A} & {B}', 'Väggposterversion:', 'Kalender för par 2027:', 'Väggposter {X}:', 'Utskrivbar fil {X}:'),
'pl': ('WIĘCEJ DLA PARY {A} I {B}', 'Wersja jako plakat na ścianę:', 'Kalendarz dla par 2027:', 'Plakat na ścianę {X}:', 'Plik do druku {X}:'),
'ja': ('{A}と{B}の関連商品', 'ポスター版：', '2027年カップルカレンダー：', '{X}のポスター：', '{X}の印刷用データ：'),
'ru': ('ЕЩЁ ДЛЯ ПАРЫ {A} И {B}', 'Версия в виде постера:', 'Календарь для пары на 2027 год:', 'Постер {X}:', 'Файл для печати {X}:'),
}


def _tek(dil, t, e, y):
    if t.count(e) != 1:
        raise SystemExit(f"DUR: ceviri parcasi {dil}: {t.count(e)} kez bulundu: {e[:50]!r}")
    return t.replace(e, y)


def baglar(dil, en, A, B):
    """Ilanin KENDI Ingilizce metnindeki MORE FOR blogu, cevrilmis etiketlerle. Adres uretilmez; taninmayan satirda DUR."""
    bas = f"MORE FOR {A.upper()} & {B.upper()}\n"
    s = [x.strip() for x in en.split(bas)[1].strip().split("\n")] if en.count("MORE FOR") == en.count(bas) == 1 else []
    if len(s) != (8 if A == B else 12):
        raise SystemExit(f"DUR: Ingilizce link blogu beklenen gibi degil: {A} {B}: {len(s)} satir")
    n, h = BURC[dil], BAG[dil]
    ad = {"Wall Poster Version:": h[1], "2027 Couple Calendar:": h[2], **{f"{x} Wall Poster:": h[3].format(X=n[x]) for x in (A, B)}, **{f"{x} Printable:": h[4].format(X=n[x]) for x in (A, B)}}
    o = [h[0].format(A=n[A].upper(), B=n[B].upper())]
    for k, u in zip(s[::2], s[1::2]):
        k = k.removeprefix("✦ ")
        if k not in ad or not re.fullmatch(r"https://www\.etsy\.com/listing/\d{10}", u):
            raise SystemExit(f"DUR: Ingilizce link blogu taninmadi: {k!r} {u!r}")
        o += ["✦ " + ad.pop(k), u]
    return "\n".join(o)


def yeni2(dil, t, A, B, en):
    """yeni() + dil duzeltmeleri + Ingilizce metindeki magaza ici linkler."""
    t = yeni(dil, t, A, B)
    for d, e, y in DUZELT:
        if d == dil:
            t = _tek(dil, t, e, y)
    if dil == "it":
        e, y = (x.format(A=BURC["it"][A], B=BURC["it"][B]) for x in (IT_HEDIYE_AYNI if A == B else IT_HEDIYE))
        t = _tek(dil, t, e, y)
    if "etsy.com" in t:
        raise SystemExit(f"DUR: ceviride zaten link var: {dil}")
    return t.rstrip() + "\n\n" + baglar(dil, en, A, B)
