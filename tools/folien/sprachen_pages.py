#!/usr/bin/env python3
"""Zentrale Landingpages auf Englisch, Arabisch und Türkisch (Inhaber, 16.12.2026: freigegeben).

Je Sprache eine Seite mit demselben Inhalt wie die deutsche Startseite in Kurzform – echte Übersetzung, keine Städte-Varianten.
Rahmen (Kopf, Navigation, Footer, Skripte) kommt aus schaufensterfolie-store-eroeffnung.html, damit alle Nachbearbeitungen greifen.
hreflang-Gruppe: de = Startseite, en/ar/tr = diese Seiten, x-default = Startseite; die Startseite bekommt dieselbe Gruppe und
eine Sprachauswahl (Marker sprachen:start/ende). Regeln: keine Preise (Listenpreise stehen nur auf den deutschen Seiten),
keine neuen Aussagen über Leistungen, Partnerhinweis wie auf Deutsch, kein eigener Standort außerhalb Berlins.
Den türkischen Text hat keine Person mit Türkisch als Muttersprache gegengelesen (Stand 16.12.2026).
Idempotent. Aufruf: python3 tools/folien/sprachen_pages.py
"""
import html, json, os, re, urllib.parse
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('MASAR_ROOT', os.path.abspath(os.path.join(HIER, '..', '..')))
VORLAGE = 'schaufensterfolie-store-eroeffnung.html'
BASIS = 'https://masar-werbeagentur.de'
OG = 'og/schaufensterfolie-store-eroeffnung.jpg'   # echtes Projektfoto, 1200 × 630
DATEI = {'en': 'advertising-agency-berlin.html', 'ar': 'werbeagentur-berlin-arabisch.html', 'tr': 'reklam-ajansi-berlin.html'}
NAME = {'de': 'Deutsch', 'en': 'English', 'ar': 'العربية', 'tr': 'Türkçe'}
URL = {'de': f'{BASIS}/', **{k: f'{BASIS}/{v}' for k, v in DATEI.items()}}
PFAD = {'de': '/', **{k: '/' + v for k, v in DATEI.items()}}
BILDER = ['referenzen/schaufensterfolie-store-hamburg-01', 'referenzen/praxis-schaufenster-berlin-02',
          'referenzen/leuchtreklame-berlin-08', 'referenzen/fahrzeugbeschriftung-berlin-01']
LINKS = ['/leuchtreklame-berlin.html', '/schilder-berlin.html', '/schaufensterbeschriftung-berlin.html', '/fensterfolie-berlin.html',
         '/fahrzeugbeschriftung-berlin.html', '/print.html', '/messebau-berlin.html', '/grafikdesign-berlin.html', '/webdesign-berlin.html']

T = {
 'en': dict(dir='ltr', locale='en_GB',
  titel='Advertising Agency Berlin: Signs & Window Graphics | Masar',
  desc='Owner-run advertising agency in Berlin: signs, illuminated signage, window and vehicle lettering, print and web design. We speak English and German.',
  badge='Advertising agency · Berlin-Wedding', h1='Advertising agency in Berlin', h1b='Signs, window graphics, print and design',
  intro='Masar Werbeagentur is a small, owner-run advertising agency in Berlin-Wedding. You have one contact person, from the first idea to the finished result. We speak English, German, Arabic and Turkish.',
  checks=['Small and large jobs welcome', 'Quote usually within 24 hours', 'One contact person'],
  wa_btn='Message us on WhatsApp', mail_btn='Send an e-mail', termin_btn='Book a free consultation',
  wa='Hello, I would like a quote. I will send you a photo and the measurements.',
  s1=('What we do', 'Our services'),
  dienste=[('Illuminated signs', 'Channel letters and light boxes for shop fronts.'), ('Signs', 'Company, practice and door signs.'),
           ('Shop window lettering', 'Logos, opening hours and campaign graphics on glass.'), ('Window films', 'Frosted privacy film and sun protection film.'),
           ('Vehicle lettering', 'Lettering for cars, vans and fleets.'), ('Banners and print', 'PVC banners, flyers, cards and stickers.'),
           ('Trade fair stands', 'Planning and graphics, in Berlin only.'), ('Logo and graphic design', 'Logos and printed matter from one source.'),
           ('Websites', 'Websites and social media for small businesses.')],
  dienst_hinweis='The linked pages are in German. Starting prices are listed there. You receive a written fixed-price quote.',
  s2=('How we work', 'One contact, from idea to handover'),
  arbeit='We are an advertising agency, not a craft business. We advise, design, plan and coordinate your project. Printing, cutting, signs and films are produced by our partner workshop in Berlin. Installation is carried out by qualified partner companies. Illuminated signs and electrical connections are built and installed by registered specialist companies. Your contact for the whole project is us.',
  s3=('Where we work', 'Berlin, Brandenburg, Hamburg and NRW'),
  orte='Our only location is the studio in Berlin-Wedding. In Hamburg and North Rhine-Westphalia (Cologne, Düsseldorf, Dortmund, Essen, Bochum) we work with partner companies on site and have no branch offices there. Trade fair stands, express print and photo or video are offered in Berlin only.',
  s4=('For your quote', 'What we need from you'),
  brauchen=['A photo of the place (shop front, window, vehicle)', 'Approximate measurements', 'Your logo or design file, if you have one', 'The address or city', 'Your preferred date'],
  s5=('From our work', 'Real projects'),
  bild=['Window film before a store opening, Hamburg', 'Window lettering for a practice, Berlin', 'Illuminated sign for a shop, Berlin', 'Vehicle lettering, Berlin'],
  ref='Project example: window film before a store opening in Hamburg', ref_link='See the project (German)',
  s6=('Contact', 'Write to us in English'), kontakt='Send us a photo and a short description by WhatsApp or e-mail. We reply in English.',
  tel='Phone and WhatsApp', sprachen='Language'),
 'ar': dict(dir='rtl', locale='ar_AR',
  titel='وكالة دعاية وإعلان في برلين: لوحات وواجهات محلات | Masar',
  desc='وكالة دعاية وإعلان في برلين يديرها صاحبها: لوحات، لوحات مضيئة، كتابة واجهات المحلات والسيارات، طباعة وتصميم مواقع. نتحدث العربية والألمانية.',
  badge='وكالة دعاية وإعلان · برلين', h1='وكالة دعاية وإعلان في برلين', h1b='لوحات، واجهات محلات، طباعة وتصميم',
  intro='مسار (Masar Werbeagentur) وكالة دعاية وإعلان صغيرة يديرها صاحبها في برلين-فيدينغ. تتعامل مع شخص واحد من الفكرة الأولى حتى العمل الجاهز. نتحدث العربية والألمانية والإنجليزية والتركية.',
  checks=['نرحب بالطلبات الصغيرة والكبيرة', 'عرض السعر عادةً خلال 24 ساعة', 'شخص واحد تتواصل معه'],
  wa_btn='راسلنا على واتساب', mail_btn='أرسل بريداً إلكترونياً', termin_btn='احجز استشارة مجانية',
  wa='مرحباً، أريد عرض سعر. سأرسل لكم صورة والمقاسات.',
  s1=('ماذا نقدم', 'خدماتنا'),
  dienste=[('لوحات مضيئة', 'حروف مضيئة وصناديق ضوئية لواجهات المحلات.'), ('لوحات', 'لوحات للشركات والعيادات والأبواب.'),
           ('كتابة واجهات المحلات', 'شعار، أوقات الدوام وإعلانات على الزجاج.'), ('أفلام الزجاج', 'فيلم مصنفر للخصوصية وفيلم للحماية من الشمس.'),
           ('كتابة على السيارات', 'للسيارات، الفانات وأساطيل الشركات.'), ('بانرات وطباعة', 'بانرات PVC، فلايرات، كروت وملصقات.'),
           ('أجنحة المعارض', 'تخطيط وتصميم، في برلين فقط.'), ('شعار وتصميم غرافيكي', 'شعارات ومطبوعات من جهة واحدة.'),
           ('مواقع إلكترونية', 'مواقع وسوشيال ميديا للشركات الصغيرة.')],
  dienst_hinweis='الصفحات المرتبطة باللغة الألمانية، والأسعار الابتدائية مذكورة هناك. تحصل منا على عرض سعر مكتوب بسعر ثابت.',
  s2=('كيف نعمل', 'شخص واحد من الفكرة حتى التسليم'),
  arbeit='نحن وكالة دعاية وإعلان ولسنا ورشة حرفية. نقدم الاستشارة والتصميم والتخطيط وتنسيق المشروع. الطباعة والقص واللوحات والأفلام تُصنع في ورشة شريكة لنا في برلين. التركيب تنفذه شركات شريكة مؤهلة. اللوحات المضيئة والتوصيلات الكهربائية تبنيها وتركبها شركات متخصصة مسجلة. والمسؤول عن تواصلك في كل المشروع هو نحن.',
  s3=('أين نعمل', 'برلين، براندنبورغ، هامبورغ وشمال الراين-وستفاليا'),
  orte='مقرنا الوحيد هو الاستوديو في برلين-فيدينغ. في هامبورغ وشمال الراين-وستفاليا (كولن، دوسلدورف، دورتموند، إيسن، بوخوم) نعمل مع شركات شريكة في المكان، وليس لنا فروع هناك. أجنحة المعارض والطباعة السريعة والتصوير متوفرة في برلين فقط.',
  s4=('لعرض السعر', 'ماذا نحتاج منك'),
  brauchen=['صورة للمكان (الواجهة، الشباك أو السيارة)', 'المقاسات التقريبية', 'شعارك أو ملف التصميم إن وُجد', 'العنوان أو المدينة', 'الموعد الذي تفضله'],
  s5=('من أعمالنا', 'مشاريع حقيقية'),
  bild=['فيلم واجهة قبل افتتاح متجر، هامبورغ', 'كتابة واجهة عيادة، برلين', 'لوحة مضيئة لمحل، برلين', 'كتابة على سيارة، برلين'],
  ref='مثال: فيلم واجهة قبل افتتاح متجر في هامبورغ', ref_link='شاهد المشروع (بالألمانية)',
  s6=('تواصل', 'راسلنا بالعربية'), kontakt='أرسل لنا صورة ووصفاً قصيراً على واتساب أو بالبريد الإلكتروني. نرد عليك بالعربية.',
  tel='هاتف وواتساب', sprachen='اللغة'),
 'tr': dict(dir='ltr', locale='tr_TR',
  titel='Berlin Reklam Ajansı: Tabela ve Vitrin Yazıları | Masar',
  desc="Berlin'de sahibi tarafından yönetilen reklam ajansı: tabela, ışıklı reklam, vitrin ve araç yazıları, baskı ve web tasarımı. Türkçe ve Almanca konuşuyoruz.",
  badge='Reklam ajansı · Berlin-Wedding', h1="Berlin'de reklam ajansı", h1b='Tabela, vitrin yazıları, baskı ve tasarım',
  intro="Masar Werbeagentur, Berlin-Wedding'de sahibi tarafından yönetilen küçük bir reklam ajansıdır. İlk fikirden bitmiş işe kadar tek bir muhatabınız olur. Türkçe, Almanca, İngilizce ve Arapça konuşuyoruz.",
  checks=['Küçük ve büyük işler kabul edilir', 'Teklif genellikle 24 saat içinde', 'Tek muhatap'],
  wa_btn="WhatsApp'tan yazın", mail_btn='E-posta gönderin', termin_btn='Ücretsiz görüşme randevusu',
  wa='Merhaba, teklif almak istiyorum. Size bir fotoğraf ve ölçüleri göndereceğim.',
  s1=('Ne yapıyoruz', 'Hizmetlerimiz'),
  dienste=[('Işıklı tabelalar', 'Mağaza cepheleri için ışıklı harfler ve ışıklı kutular.'), ('Tabelalar', 'Firma, muayenehane ve kapı tabelaları.'),
           ('Vitrin yazıları', 'Camda logo, çalışma saatleri ve kampanya grafikleri.'), ('Cam filmleri', 'Buzlu mahremiyet filmi ve güneş koruma filmi.'),
           ('Araç yazıları', 'Otomobil, minibüs ve filolar için.'), ('Afiş ve baskı', 'PVC afiş, el ilanı, kartvizit ve etiket.'),
           ('Fuar standları', "Planlama ve grafik, yalnızca Berlin'de."), ('Logo ve grafik tasarım', 'Logo ve basılı işler tek elden.'),
           ('Web siteleri', 'Küçük işletmeler için web sitesi ve sosyal medya.')],
  dienst_hinweis='Bağlantılı sayfalar Almancadır. Başlangıç fiyatları orada yazılıdır. Sizden yazılı, sabit fiyatlı bir teklif alırsınız.',
  s2=('Nasıl çalışıyoruz', 'Fikirden teslime tek muhatap'),
  arbeit="Biz bir reklam ajansıyız, zanaat işletmesi değiliz. Danışmanlık, tasarım, planlama ve proje koordinasyonunu biz yaparız. Baskı, kesim, tabela ve filmler Berlin'deki partner atölyemizde üretilir. Montajı yetkin partner firmalar yapar. Işıklı tabelaları ve elektrik bağlantılarını kayıtlı uzman firmalar kurar ve monte eder. Tüm projede muhatabınız biziz.",
  s3=('Nerede çalışıyoruz', 'Berlin, Brandenburg, Hamburg ve NRW'),
  orte="Tek yerimiz Berlin-Wedding'deki stüdyodur. Hamburg ve Kuzey Ren-Vestfalya'da (Köln, Düsseldorf, Dortmund, Essen, Bochum) yerinde partner firmalarla çalışıyoruz, orada şubemiz yoktur. Fuar standı, ekspres baskı ve fotoğraf veya video yalnızca Berlin'de sunulur.",
  s4=('Teklif için', 'Sizden neye ihtiyacımız var'),
  brauchen=['Yerin bir fotoğrafı (cephe, cam veya araç)', 'Yaklaşık ölçüler', 'Varsa logonuz veya tasarım dosyanız', 'Adres veya şehir', 'İstediğiniz tarih'],
  s5=('İşlerimizden', 'Gerçek projeler'),
  bild=['Mağaza açılışı öncesi vitrin filmi, Hamburg', 'Muayenehane vitrin yazısı, Berlin', 'Mağaza için ışıklı tabela, Berlin', 'Araç yazısı, Berlin'],
  ref="Örnek proje: Hamburg'da mağaza açılışı öncesi vitrin filmi", ref_link='Projeyi görün (Almanca)',
  s6=('İletişim', 'Bize Türkçe yazın'), kontakt='WhatsApp veya e-posta ile bir fotoğraf ve kısa bir açıklama gönderin. Türkçe yanıt veriyoruz.',
  tel='Telefon ve WhatsApp', sprachen='Dil'),
}

CSS = '''<style id="lp-sprache">
.lp-hero{background:linear-gradient(150deg,#0d2035 0%,#132e50 60%,#0d4a4a 100%);color:#fff;padding:calc(var(--nav-h,96px) + 2.4rem) 0 2.6rem}
.lp-grid{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);gap:2.4rem;align-items:center}
.lp-badge{display:inline-block;border:1px solid rgba(88,208,189,.5);color:#58d0bd;border-radius:6px;padding:.35rem .8rem;font-size:13px;font-weight:600;letter-spacing:.4px;margin-bottom:1rem}
.lp-hero h1{font:900 clamp(2rem,4.6vw,3.2rem)/1.08 'Barlow Condensed',sans-serif;margin:0 0 .5rem;color:#fff}
.lp-hero h1 span{display:block;color:#58d0bd;font-size:.62em;margin-top:.35rem}
[lang=ar] .lp-hero h1,[lang=ar] .lp-sec h2{font-family:system-ui,'Segoe UI',Tahoma,sans-serif;font-weight:800;line-height:1.3}
.lp-hero p{font-size:1.08rem;line-height:1.7;color:rgba(255,255,255,.86);margin:0 0 1.1rem;max-width:620px}
.lp-checks{list-style:none;padding:0;margin:0 0 1.4rem;display:grid;gap:.4rem}.lp-checks li{position:relative;padding-inline-start:1.7rem;color:#fff}
.lp-checks li:before{content:"";position:absolute;inset-inline-start:0;top:.3em;width:1.05em;height:1.05em;border-radius:50%;background:#58d0bd}
.lp-btns{display:flex;flex-wrap:wrap;gap:.7rem}
.lp-btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:.75rem 1.3rem;border-radius:9px;font-weight:700;text-decoration:none;font-size:16px}
.lp-btn.a{background:#58d0bd;color:#132e50}.lp-btn.b{border:2px solid rgba(255,255,255,.55);color:#fff}
.lp-hero img{width:100%;height:auto;border-radius:14px;display:block;box-shadow:0 18px 44px rgba(0,0,0,.35)}
.lp-lang{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;margin:0 0 1.2rem;font-size:14px;color:rgba(255,255,255,.75)}
.lp-lang a,.lp-lang b{padding:.3rem .7rem;border-radius:999px;border:1px solid rgba(255,255,255,.35);color:#fff;text-decoration:none;font-weight:600}
.lp-lang b{background:#58d0bd;border-color:#58d0bd;color:#132e50}
.lp-sec{padding:3rem 0}.lp-sec.alt{background:#f4f7f7}
.lp-sec .ey{display:block;color:#177567;font-weight:700;font-size:13px;letter-spacing:1.4px;text-transform:uppercase;margin-bottom:.4rem}
.lp-sec h2{font:900 clamp(1.6rem,3.2vw,2.2rem)/1.15 'Barlow Condensed',sans-serif;color:#132e50;margin:0 0 1.2rem}
.lp-sec p,.lp-sec li{font-size:1.04rem;line-height:1.75;color:#1a2a2a}.lp-sec p{max-width:820px;margin:0 0 1rem}
.lp-karten{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:.9rem;margin-bottom:1rem}
.lp-karte{display:block;background:#fff;border:1px solid #e0eaea;border-radius:12px;padding:1rem 1.1rem;text-decoration:none;color:#1a2a2a}
.lp-karte b{display:block;color:#132e50;font-size:1.08rem;margin-bottom:.25rem}.lp-karte span{font-size:.96rem;line-height:1.55;color:#445}
.lp-karte:hover{border-color:#58d0bd}
.lp-liste{padding-inline-start:1.3rem;margin:0}
.lp-bilder{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem}
.lp-bilder figure{margin:0;background:#fff;border:1px solid #e0eaea;border-radius:12px;overflow:hidden}
.lp-bilder img{width:100%;aspect-ratio:4/3;object-fit:cover;display:block}.lp-bilder figcaption{padding:.7rem .9rem;font-size:.95rem;color:#445}
.lp-sec a.tl{color:#177567;font-weight:700}
.lp-kontakt{background:linear-gradient(135deg,#0d2035,#132e50,#0d4a4a);color:#fff;padding:3rem 0;text-align:center}
.lp-kontakt h2{font:900 clamp(1.6rem,3.2vw,2.2rem)/1.15 'Barlow Condensed',sans-serif;color:#fff;margin:0 0 .7rem}
[lang=ar] .lp-kontakt h2{font-family:system-ui,'Segoe UI',Tahoma,sans-serif;font-weight:800;line-height:1.3}
.lp-kontakt p{color:rgba(255,255,255,.86);max-width:640px;margin:0 auto 1.3rem;line-height:1.7}.lp-kontakt .lp-btns{justify-content:center}
.lp-kontakt .tel{margin-top:1.1rem;font-size:1.02rem}.lp-kontakt .tel a{color:#58d0bd;font-weight:700;text-decoration:none}
@media (max-width:820px){.lp-grid{grid-template-columns:1fr;gap:1.4rem}.lp-hero{padding:calc(var(--nav-h,96px) + 1.4rem) 0 2rem}.lp-sec{padding:2.2rem 0}.lp-btn{flex:1 1 100%}}
</style>'''


def e(t):
    return html.escape(t, quote=True)


def masse(pfad):
    return Image.open(os.path.join(ROOT, pfad)).size


def sprachzeile(aktiv, label):
    teile = ''.join(f'<b lang="{k}">{NAME[k]}</b>' if k == aktiv else f'<a href="{PFAD[k]}" hreflang="{k}" lang="{k}">{NAME[k]}</a>' for k in ('de', 'en', 'ar', 'tr'))
    return f'<div class="lp-lang" dir="ltr" aria-label="{e(label)}">{teile}</div>'


def hreflang():
    z = ''.join(f'<link rel="alternate" hreflang="{k}" href="{URL[k]}">\n' for k in ('de', 'en', 'ar', 'tr'))
    return z + f'<link rel="alternate" hreflang="x-default" href="{URL["de"]}">'


def haupt(k):
    t = T[k]
    wa = 'https://wa.me/491785143918?text=' + urllib.parse.quote(t['wa'])
    b0 = BILDER[0]; w0, h0 = masse(b0 + '-720.webp')
    karten = ''.join(f'<a class="lp-karte" href="{l}" hreflang="de"><b>{e(n)}</b><span>{e(d)}</span></a>' for (n, d), l in zip(t['dienste'], LINKS))
    bilder = ''
    for b, cap in zip(BILDER, t['bild']):
        w, h = masse(b + '-720.webp')
        bilder += f'<figure><img src="/{b}-720.webp" width="{w}" height="{h}" alt="{e(cap)}" loading="lazy" decoding="async"><figcaption>{e(cap)}</figcaption></figure>'
    knoepfe = (f'<a class="lp-btn a" href="{wa}" target="_blank" rel="noopener noreferrer">{e(t["wa_btn"])}</a>'
               f'<a class="lp-btn b" href="mailto:info@masar-werbeagentur.de">{e(t["mail_btn"])}</a>'
               f'<a class="lp-btn b" href="/termin.html" hreflang="de">{e(t["termin_btn"])}</a>')
    return f'''<main id="main-content" lang="{k}" dir="{t['dir']}">
<section class="lp-hero">
  <div class="container"><div class="lp-grid">
    <div>
      {sprachzeile(k, t['sprachen'])}
      <div class="lp-badge">{e(t['badge'])}</div>
      <h1>{e(t['h1'])}<span>{e(t['h1b'])}</span></h1>
      <p>{e(t['intro'])}</p>
      <ul class="lp-checks">{''.join(f'<li>{e(c)}</li>' for c in t['checks'])}</ul>
      <div class="lp-btns">{knoepfe}</div>
    </div>
    <div><img src="/{b0}-720.webp" width="{w0}" height="{h0}" alt="{e(t['bild'][0])}" fetchpriority="high" decoding="async"></div>
  </div></div>
</section>
<section class="lp-sec"><div class="container"><span class="ey">{e(t['s1'][0])}</span><h2>{e(t['s1'][1])}</h2>
  <div class="lp-karten">{karten}</div><p>{e(t['dienst_hinweis'])}</p></div></section>
<section class="lp-sec alt"><div class="container"><span class="ey">{e(t['s2'][0])}</span><h2>{e(t['s2'][1])}</h2><p>{e(t['arbeit'])}</p></div></section>
<section class="lp-sec"><div class="container"><span class="ey">{e(t['s3'][0])}</span><h2>{e(t['s3'][1])}</h2><p>{e(t['orte'])}</p></div></section>
<section class="lp-sec alt"><div class="container"><span class="ey">{e(t['s4'][0])}</span><h2>{e(t['s4'][1])}</h2>
  <ul class="lp-liste">{''.join(f'<li>{e(x)}</li>' for x in t['brauchen'])}</ul></div></section>
<section class="lp-sec"><div class="container"><span class="ey">{e(t['s5'][0])}</span><h2>{e(t['s5'][1])}</h2>
  <div class="lp-bilder">{bilder}</div>
  <p style="margin-top:1.2rem">{e(t['ref'])}: <a class="tl" href="/projekt-schaufensterfolie-hamburg.html" hreflang="de">{e(t['ref_link'])}</a></p></div></section>
<section class="lp-kontakt" id="kontakt"><div class="container"><h2>{e(t['s6'][1])}</h2><p>{e(t['kontakt'])}</p>
  <div class="lp-btns">{knoepfe}</div>
  <p class="tel">{e(t['tel'])}: <a href="tel:+491785143918" dir="ltr">0178 514 3918</a></p></div></section>
</main>'''


def jsonld(k):
    t = T[k]
    return ('<script type="application/ld+json">\n' + json.dumps({
        '@context': 'https://schema.org', '@type': 'WebPage', '@id': URL[k] + '#webpage', 'url': URL[k], 'name': t['titel'],
        'description': t['desc'], 'inLanguage': k, 'isPartOf': {'@id': f'{BASIS}/#website'}, 'about': {'@id': f'{BASIS}/#identity'},
        'primaryImageOfPage': f'{BASIS}/{BILDER[0]}.webp'}, ensure_ascii=False, indent=2) + '\n</script>')


def setze_meta(kopf, muster, wert):
    neu, n = re.subn(muster, lambda m: m.group(1) + e(wert) + m.group(2), kopf)
    if not n:
        raise SystemExit('sprachen_pages.py: Muster fehlt in der Vorlage: ' + muster)
    return neu


def seite(k, vorlage):
    t = T[k]
    assert len(t['titel']) <= 60, (k, len(t['titel'])); assert 50 <= len(t['desc']) <= 160, (k, len(t['desc']))
    s = vorlage
    i, j = s.index('<main'), s.index('</main>') + len('</main>')
    kopf, fuss = s[:i], s[j:]
    kopf = kopf.replace('<html lang="de">', f'<html lang="{k}">', 1)
    kopf = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', kopf, flags=re.S)
    fuss = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', fuss, flags=re.S)
    kopf = re.sub(r'<link rel="preload"[^>]*as="image"[^>]*>\n?', '', kopf)
    kopf = re.sub(r'<title>.*?</title>', lambda m: f'<title>{e(t["titel"])}</title>', kopf, count=1, flags=re.S)
    for name in ('<meta name="description" content="', '<meta property="og:description" content="', '<meta name="twitter:description" content="'):
        kopf = setze_meta(kopf, '(' + re.escape(name) + ')[^"]*(")', t['desc'])
    for name in ('<meta property="og:title" content="', '<meta name="twitter:title" content="', '<meta property="og:image:alt" content="'):
        kopf = setze_meta(kopf, '(' + re.escape(name) + ')[^"]*(")', t['titel'])
    kopf = setze_meta(kopf, r'(<meta property="og:url" content=")[^"]*(")', URL[k])
    kopf = setze_meta(kopf, r'(<meta property="og:locale" content=")[^"]*(")', t['locale'])
    kopf = setze_meta(kopf, r'(<link rel="canonical" href=")[^"]*(")', URL[k])
    kopf = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">\n?', '', kopf)
    kopf = kopf.replace(f'<link rel="canonical" href="{URL[k]}">', f'<link rel="canonical" href="{URL[k]}">\n{hreflang()}', 1)
    kopf = kopf.replace('</head>', CSS + '\n' + jsonld(k) + '\n</head>', 1)
    # WhatsApp-Knopf der Vorlage: Nachricht in der Sprache der Seite
    wa = 'https://wa.me/491785143918?text=' + urllib.parse.quote(t['wa'])
    kopf = re.sub(r'https://wa\.me/491785143918\?text=[^"]*', wa, kopf)
    fuss = re.sub(r'https://wa\.me/491785143918\?text=[^"]*', wa, fuss)
    return kopf + haupt(k) + fuss


def startseite():
    """hreflang-Gruppe und Sprachauswahl auf der Startseite (idempotent)."""
    p = os.path.join(ROOT, 'index.html'); s = alt = open(p, encoding='utf-8').read()
    s = re.sub(r'(<link rel="alternate" hreflang="[^"]*" href="[^"]*">\n?)+', hreflang() + '\n', s, count=1)
    zeile = ('<!-- sprachen:start --><p class="hero-sprachen" style="margin:1rem 0 0;font-size:14px;color:rgba(255,255,255,.8)">'
             + ' · '.join(f'<a href="{PFAD[k]}" hreflang="{k}" lang="{k}" style="color:#58d0bd;font-weight:600;text-decoration:underline;text-underline-offset:3px">{NAME[k]}</a>' for k in ('en', 'ar', 'tr'))
             + '</p><!-- sprachen:ende -->')
    if '<!-- sprachen:start -->' in s:
        s = re.sub(r'<!-- sprachen:start -->.*?<!-- sprachen:ende -->', lambda m: zeile, s, count=1, flags=re.S)
    else:
        m = re.search(r'(<div class="hero-btns">.*?</div>)', s, flags=re.S)
        if not m:
            raise SystemExit('sprachen_pages.py: hero-btns auf der Startseite nicht gefunden')
        s = s[:m.end()] + '\n        ' + zeile + s[m.end():]
    if s != alt:
        open(p, 'w', encoding='utf-8').write(s)
    return s != alt


def main():
    vorlage = open(os.path.join(ROOT, VORLAGE), encoding='utf-8').read()
    for k, f in DATEI.items():
        neu = seite(k, vorlage); p = os.path.join(ROOT, f)
        alt = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        if neu != alt:
            open(p, 'w', encoding='utf-8').write(neu)
        print(f, len(neu), 'Zeichen')
    print('Startseite', 'geändert' if startseite() else 'unverändert')


if __name__ == '__main__':
    main()
