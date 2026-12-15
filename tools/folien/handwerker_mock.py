"""Beispiel-Simulationen „Website für Handwerker“ (erfundene Betriebe, keine Kundendaten).
Erzeugt handwerker-web-bau*.webp und handwerker-web-elektro*.webp (Laptop + Handy). Aufruf: python3 handwerker_mock.py"""
import os, sys
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
BSP = {
 'bau': dict(name='Beispiel Bau GmbH', claim='Sanierung · Umbau · Neubau in Berlin', navy='#17324d', acc='#e8892b',
   h1='Wir bauen um, <b>was Sie brauchen.</b>', leist=['Sanierung', 'Dachausbau', 'Badumbau', 'Trockenbau'],
   steps=['Anfrage', 'Aufmaß', 'Festpreis', 'Bau'], btn='Baustelle anfragen'),
 'elektro': dict(name='Beispiel Elektrotechnik', claim='Installation · Smart Home · Wartung', navy='#12304a', acc='#f2b705',
   h1='Strom, der <b>einfach läuft.</b>', leist=['Elektroinstallation', 'Smart Home', 'E-Check', 'Wallbox'],
   steps=['Anfrage', 'Termin', 'Angebot', 'Montage'], btn='Termin anfragen'),
}
def page(b, mobile):
    cards = ''.join(f'<div class="c"><i></i><span>{x}</span></div>' for x in b['leist'])
    steps = ''.join(f'<div class="s"><em>{n+1}</em>{x}</div>' for n, x in enumerate(b['steps']))
    return f'''<html><body style="margin:0"><style>
*{{box-sizing:border-box;font-family:Barlow,Arial,sans-serif}}body{{width:{390 if mobile else 1280}px;background:#f4f6f7;color:#1a2a2a}}
.nav{{display:flex;justify-content:space-between;align-items:center;padding:{14 if mobile else 18}px {18 if mobile else 48}px;background:#fff}}
.logo{{font-weight:900;color:{b['navy']};font-size:{16 if mobile else 20}px;display:flex;gap:8px;align-items:center}}.logo:before{{content:"";width:22px;height:22px;border-radius:6px;background:{b['acc']}}}
.nav span{{font-size:14px;color:#456;display:{'none' if mobile else 'inline'};margin-left:22px}}
.hero{{background:linear-gradient(135deg,{b['navy']},#2b5a85);color:#fff;padding:{36 if mobile else 80}px {18 if mobile else 48}px;position:relative;overflow:hidden}}
.hero:after{{content:"";position:absolute;right:-60px;top:-60px;width:{260 if mobile else 520}px;height:{260 if mobile else 520}px;border-radius:50%;background:rgba(255,255,255,.07)}}
h1{{font-size:{34 if mobile else 60}px;line-height:1.05;margin:0 0 14px;font-weight:900;max-width:640px}}h1 b{{color:{b['acc']}}}
p{{margin:0 0 22px;font-size:{15 if mobile else 19}px;opacity:.9;max-width:520px}}
.btn{{display:inline-block;background:{b['acc']};color:#111;font-weight:800;padding:13px 24px;border-radius:10px;font-size:{15 if mobile else 17}px}}
.sec{{padding:{26 if mobile else 44}px {18 if mobile else 48}px}}h2{{margin:0 0 16px;font-size:{22 if mobile else 30}px;color:{b['navy']}}}
.g{{display:grid;grid-template-columns:repeat({2 if mobile else 4},1fr);gap:12px}}.c{{background:#fff;border-radius:12px;padding:16px;box-shadow:0 2px 8px #0001}}
.c i{{display:block;width:34px;height:34px;border-radius:9px;background:{b['acc']}33;border:2px solid {b['acc']};margin-bottom:10px}}.c span{{font-weight:700;font-size:15px}}
.st{{display:grid;grid-template-columns:repeat({2 if mobile else 4},1fr);gap:12px}}.s{{background:#fff;border-radius:12px;padding:14px;font-weight:700}}.s em{{display:inline-block;width:26px;height:26px;border-radius:50%;background:{b['navy']};color:#fff;text-align:center;line-height:26px;margin-right:8px;font-style:normal}}
.cta{{background:{b['acc']};padding:22px {18 if mobile else 48}px;font-weight:800;font-size:{17 if mobile else 22}px;color:#111}}
.tag{{position:absolute;left:0;right:0;bottom:0;background:#0008;color:#fff;font-size:11px;padding:4px 10px;text-align:center}}
</style><div class="nav"><div class="logo">{b['name']}</div><div>{'' if mobile else '<span>Leistungen</span><span>Projekte</span><span>Über uns</span><span>Kontakt</span>'}<span style="display:inline-block;background:{b['navy']};color:#fff;padding:8px 14px;border-radius:8px;margin-left:22px">{'☰' if mobile else 'Anfrage'}</span></div></div>
<div class="hero"><h1>{b['h1']}</h1><p>{b['claim']}</p><span class="btn">{b['btn']}</span></div>
<div class="sec"><h2>Leistungen</h2><div class="g">{cards}</div></div>
<div class="sec" style="padding-top:0"><h2>So arbeiten wir</h2><div class="st">{steps}</div></div>
<div class="cta">Kostenlos anfragen – wir melden uns schnell.</div></body></html>'''
def frame(b):
    return f'''<html><body style="margin:0;width:1500px;height:900px;background:linear-gradient(135deg,#eaf1f3,#cfdde2);position:relative;font-family:Arial">
<div style="position:absolute;left:60px;top:70px;width:1020px;height:660px;background:#1b1f24;border-radius:18px 18px 0 0;padding:14px 14px 0"><div style="width:100%;height:100%;border-radius:6px;overflow:hidden;background:#fff"><img src="d.png" style="width:1000px;display:block"></div></div>
<div style="position:absolute;left:20px;top:730px;width:1100px;height:26px;background:#aeb7bd;border-radius:0 0 40px 40px"></div>
<div style="position:absolute;left:1120px;top:150px;width:300px;height:620px;background:#111;border-radius:42px;padding:12px"><div style="width:100%;height:100%;border-radius:32px;overflow:hidden;background:#fff"><img src="m.png" style="width:276px;display:block"></div></div>
<div style="position:absolute;left:60px;bottom:40px;font-size:22px;color:#2a4a5a;font-weight:700">Beispiel-Entwurf · erfundener Betrieb · kein Kundenprojekt</div></body></html>'''
def frame_hoch():
    return '''<html><body style="margin:0;width:900px;height:1125px;background:linear-gradient(160deg,#eaf1f3,#cfdde2);position:relative;font-family:Arial;overflow:hidden">
<div style="position:absolute;left:40px;top:90px;width:820px;height:520px;background:#1b1f24;border-radius:16px 16px 0 0;padding:12px 12px 0"><div style="width:100%;height:100%;border-radius:5px;overflow:hidden"><img src="@d" style="width:796px;display:block"></div></div>
<div style="position:absolute;left:10px;top:610px;width:880px;height:22px;background:#aeb7bd;border-radius:0 0 34px 34px"></div>
<div style="position:absolute;left:300px;top:520px;width:300px;height:560px;background:#111;border-radius:42px;padding:12px;box-shadow:0 20px 50px #0005"><div style="width:100%;height:100%;border-radius:32px;overflow:hidden"><img src="@m" style="width:276px;display:block"></div></div>
<div style="position:absolute;left:40px;top:30px;font-size:22px;color:#2a4a5a;font-weight:700">Beispiel-Entwurf · erfundener Betrieb</div></body></html>'''
def main():
    import subprocess, json
    tmp = os.environ.get('TMPDIR', '/tmp') + '/hw/'; os.makedirs(tmp, exist_ok=True)
    jobs = []
    for k, b in BSP.items():
        for nm, mob, vw, vh in (('d', False, 1280, 800), ('m', True, 390, 844)):
            open(f'{tmp}{k}{nm}.html', 'w').write(page(b, mob)); jobs.append([f'{tmp}{k}{nm}.html', f'{tmp}{k}{nm}.png', vw, vh])
        open(f'{tmp}{k}f.html', 'w').write(frame(b).replace('d.png', f'{k}d.png').replace('m.png', f'{k}m.png'))
    shot = "const{chromium}=require('playwright');(async()=>{const b=await chromium.launch();for(const [h,o,w,v] of JSON.parse(process.argv[1])){const p=await b.newPage({viewport:{width:w,height:v}});await p.goto('file://'+h);await p.screenshot({path:o});await p.close()}await b.close()})()"
    def run(j): subprocess.run(['node', '-e', shot, json.dumps(j)], check=True)
    open(f'{tmp}hoch.html', 'w').write(frame_hoch().replace('@d', 'baud.png').replace('@m', 'baum.png'))
    run(jobs)
    run([[f'{tmp}hoch.html', f'{tmp}hoch.png', 900, 1125]])
    hi = Image.open(f'{tmp}hoch.png').convert('RGB')
    for suf, w in (('', 900), ('-720', 720), ('-540', 540), ('-360', 360)):
        (hi if w == 900 else hi.resize((w, int(1125 * w / 900)), Image.LANCZOS)).save(os.path.join(ROOT, f'handwerker-web-hero{suf}.webp'), quality=82)
    run([[f'{tmp}{k}f.html', f'{tmp}{k}f.png', 1500, 900] for k in BSP])
    for k in BSP:
        im = Image.open(f'{tmp}{k}f.png').convert('RGB')
        for suf, w in (('', 1500), ('-720', 720), ('-540', 540), ('-360', 360)):
            x = im if w == 1500 else im.resize((w, int(900 * w / 1500)), Image.LANCZOS)
            x.save(os.path.join(ROOT, f'handwerker-web-{k}{suf}.webp'), quality=82)
if __name__ == '__main__': main()
