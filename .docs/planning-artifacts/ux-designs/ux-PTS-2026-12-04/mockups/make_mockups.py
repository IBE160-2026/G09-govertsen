import sys, random
from pathlib import Path
out=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).parent); random.seed(4)
ST=["Material","Sveiset","Kontrollert","Sandblåst","Malt","Sluttkontroll"]
ROOMS=[("Område A","0101",14,3.6),("Område A","0102",22,2.2),("Område B","0201",18,1.1),("Område C","0301",9,4.8)]
jobs=[];n=0
for area,room,count,avg in ROOMS:
    for i in range(count):
        n+=1; k=max(0,min(6,round(random.gauss(avg,1.2))))
        jobs.append(dict(id=f"PTS-{n:04}",area=area,room=room,drw=f"DEMO-{room}-A{i+1:03}",rev=random.choice("AAAB"),k=k,
            stop=n in (3,27),late=n in (3,19,40),new=n==2,sup=random.choice(["Alfa","Beta","Gamma"]),w=f"{random.randint(8,180)},{random.randint(0,9)}" if k>1 else "–"))
N=len(jobs)
CSS="""*{box-sizing:border-box}body{margin:0;font:14px system-ui,'Segoe UI',sans-serif;background:#F3F5F3;color:#14241D;display:flex;min-height:100vh}
nav{width:210px;flex:none;background:#10271F;color:#CFE0D8;padding:16px 12px}nav b{display:block;background:#D8F288;color:#10271F;border-radius:6px;padding:6px 10px;width:max-content;margin-bottom:20px}
nav a{display:block;color:inherit;text-decoration:none;padding:10px 12px;border-radius:8px}nav a.on{background:#27463A;color:#D8F288;font-weight:600}
main{flex:1;padding:20px 32px;min-width:0}.top{display:flex;justify-content:space-between;align-items:center}h1{font-size:30px;margin:8px 0 4px}h2{font-size:16px;margin:0 0 10px}.m{color:#55665E}
.btn{display:inline-block;border:1px solid #CBD6D0;background:#fff;border-radius:8px;padding:8px 14px;font-weight:600;color:inherit;text-decoration:none;margin-left:8px}.btn.p{background:#10271F;color:#fff}
.card{background:#fff;border:1px solid #DDE5E0;border-radius:12px;padding:16px;margin-top:14px}.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:14px}.num{font-size:26px;font-weight:700}
.hero{background:#17352A;color:#fff;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap}.ring{width:96px;height:96px;border-radius:50%;display:grid;place-items:center;margin:6px auto}.ring i{width:72px;height:72px;border-radius:50%;background:#17352A;display:grid;place-items:center;font-style:normal;font-weight:700}
.rings{display:flex;gap:28px;text-align:center}.bar{height:8px;background:#DDE6E1;border-radius:4px;overflow:hidden}.bar i{display:block;height:100%;background:#1B6B4A}
.line{display:grid;grid-template-columns:150px 1fr 80px;gap:12px;align-items:center;padding:7px 0}
table{border-collapse:collapse;width:100%;white-space:nowrap;font-variant-numeric:tabular-nums}th{background:#E9F0EB;text-align:left}td,th{padding:9px 10px;border-bottom:1px solid #E4EAE6}
.tag{border-radius:12px;padding:2px 9px;font-size:12px;font-weight:600;background:#EAF0EC;margin-right:4px}.d{background:#FBE9E9;color:#9C1C1C}.w{background:#FFF1D6;color:#7A4B00}.i{background:#E8F4D4;color:#2F5200}
input,select{padding:8px;border:1px solid #6F8279;border-radius:8px;margin-right:8px}.two{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.steps{display:grid;grid-template-columns:repeat(6,1fr);gap:8px}.step{border-top:6px solid #DDE6E1;padding-top:6px}.step.done{border-color:#1B6B4A}"""
def page(name,on,title,sub,body,buttons='<a class="btn" href="endringsvisning.html">↑ Importer fil</a><a class="btn p" href="#">↓ Lag leverandørfil</a>'):
    menu="".join(f'<a class="{"on" if t==on else ""}" href="{h}">{t}</a>' for t,h in [("Oversikt","oversikt.html"),("Jobber","jobber.html"),("Importer","endringsvisning.html"),("Leverandører","#"),("Importlogg","#"),("Rapport","#")])
    (out/name).write_text(f'<!doctype html><html lang="no"><meta charset="utf-8"><title>PTS skisse – {title}</title><style>{CSS}</style><nav><b>PTS</b>{menu}</nav><main><div class="top"><span class="m">Skisse med fiktive data</span><span>{buttons}</span></div><h1>{title}</h1><div class="m">{sub}</div>{body}</main></html>')
def pct(a,b): return round(100*a/b) if b else 0
def ring(label,c,color): return f'<div>{label}<div class="ring" style="background:conic-gradient({color} {pct(c,N)}%,#3A5448 0)"><i>{pct(c,N)} %</i></div>{c} av {N}</div>'
def bar(label,v,total,txt): return f'<div class="line"><span>{label}</span><div class="bar"><i style="width:{pct(v,total)}%"></i></div><span><b>{txt}</b></span></div>'
done=[sum(j["k"]>i for j in jobs) for i in range(6)]
ready=sum(j["k"] in (2,5) and not j["stop"] for j in jobs)
cards="".join(f'<a class="card" style="text-decoration:none;color:inherit" href="jobber.html"><div>{t}</div><div class="num">{v}</div><div class="m">{s}</div></a>' for t,v,s in [("Klar for kontroll",ready,"Bestill inspeksjon"),("Stoppet",sum(j["stop"] for j in jobs),"Ring leverandøren"),("Forsinket",sum(j["late"] for j in jobs),"Følg opp frist"),("Ny revisjon / avvik",1,"Send ny fil"),("Importer som venter",1,"Gå gjennom")])
rooms="".join(bar(f"{a} · Rom {r}",sum(j["k"] for j in jobs if j["room"]==r),6*c,f"{pct(sum(j['k'] for j in jobs if j['room']==r),6*c)} %") for a,r,c,_ in ROOMS)
page("oversikt.html","Oversikt","Produksjonsoversikt",f"3 områder · 4 rom · {N} åpne jobber",
 f'<div class="card hero"><div><h1>Samlet fremdrift</h1>Andel jobber (åpne og leverte) per hovedsteg</div><div class="rings">{ring("Sveiset",done[1],"#5BA7E8")}{ring("Overflatebehandlet",done[4],"#BBA6F5")}{ring("Levert",0,"#D8F288")}</div></div><div class="row">{cards}</div><div class="two"><div class="card"><h2>Produksjonstrinn</h2>{"".join(bar(s,d,N,f"{d} · {pct(d,N)} %") for s,d in zip(ST,done))}</div><div class="card"><h2>Område og rom</h2>{rooms}<div class="m">Fremdrift = registrerte trinndatoer av seks mulige per jobb.</div></div></div>')
def flags(j):
    f=[]
    if j["stop"]: f.append('<span class="tag d">Stoppet</span>')
    if j["late"]: f.append('<span class="tag w">Forsinket</span>')
    if j["new"]: f.append('<span class="tag w">Ny revisjon</span>')
    if j["k"] in (2,5) and not j["stop"]: f.append('<span class="tag i">Klar for kontroll</span>')
    return "".join(f)
def pos(k): return "Klargjøring og forsendelse" if k==6 else ST[k]
rows="".join(f'<tr><td><a href="jobb.html">{j["id"]}</a></td><td>{j["drw"]}<br><span class="m">Rev. {j["rev"]}</span></td><td>{j["area"]}<br><span class="m">Rom {j["room"]}</span></td><td>{j["sup"]}</td><td><span class="tag">{pos(j["k"])}</span></td><td>{flags(j)}</td>'+"".join(f"<td>{f'{3+i*3:02}.11.2026' if j['k']>i else '–'}</td>" for i in range(6))+f'<td>{j["w"]}</td><td>{"Venter på levering av plate" if j["stop"] else "–"}</td><td>{"Ja – Mangler materiale" if j["stop"] else "Nei"}</td><td>{"27.11.2026" if j["late"] else "18.12.2026"}</td><td>{"09.12.2026" if j["late"] else "–"}</td><td>25.11.2026</td></tr>' for j in jobs[:14])
rows='<tr><td colspan="18" style="background:#F3F5F3"><b>▾ Område A · Rom 0101</b></td></tr>'+rows
page("jobber.html","Jobber","Jobber","Datoer for hvert trinn. Klikk en jobb for detaljer.",
 '<div class="card"><input placeholder="Søk: jobb, tegning, rom eller kommentar" size="40"><select><option>Alle områder</option></select><select><option>Alle rom</option></select><select><option>Alle leverandører</option></select><select><option>Alle flagg</option></select><label><input type="checkbox"> Vis lukkede jobber</label> <a class="btn" href="#">Nullstill</a></div>'
 f'<div class="card" style="overflow:auto"><table><tr>{"".join(f"<th>{h}</th>" for h in ["Jobb-ID","Tegningsnummer","Område / rom","Leverandør","Aktivt trinn","Flagg",*ST,"Vekt (kg)","Kommentar","Stoppet","Frist","Forventet","Sist sendt"])}</tr>{rows}</table><p class="m">Viser 14 av {N}</p></div>','<a class="btn" href="#">+ Ny jobb</a><a class="btn p" href="endringsvisning.html">↑ Importer fil</a>')
steps="".join(f'<div class="step {"done" if i<2 else ""}"><b>{s}</b><br><span class="m">{["10.11.2026","14.11.2026"][i] if i<2 else "–"}</span></div>' for i,s in enumerate(ST))
page("jobb.html","Jobber","PTS-0004","DEMO-0101-A004 · Rev. A · Område A · Rom 0101 · Leverandør Alfa",
 f'<div class="card"><span class="tag i">Klar for kontroll</span></div><div class="card"><h2>Fremdrift</h2><div class="steps">{steps}</div></div><div class="two"><div class="card"><h2>Detaljer</h2><p>Aktivt trinn: Kontrollert<br>Frist: 09.12.2026<br>Forventet dato levert: 07.12.2026<br>Vekt (kg): 42,5<br>Stoppet: Nei<br>Kommentar: –<br>Sist sendt: 25.11.2026</p></div><div class="card"><h2>Historikk</h2><table><tr><th>Når</th><th>Felt</th><th>Fra</th><th>Til</th><th>Kilde</th><th>Bruker</th></tr><tr><td>27.11.2026</td><td>Sveiset</td><td>–</td><td>14.11.2026</td><td>Import</td><td>Planlegger (demo)</td></tr></table></div></div>',
 '<a class="btn" href="#">Rediger</a><a class="btn" href="#">Ny revisjon</a><a class="btn p" href="#">Registrer levert</a>')
page("endringsvisning.html","Importer","Endringsvisning","Leverandør Alfa · EXP-20261125-0001 · lastet opp 27.11.2026 09:14",
 '<div class="row"><div class="card"><div class="num">3</div>endrede jobber</div><div class="card"><div class="num">2</div>uendrede</div><div class="card"><div class="num">1</div>avvist rad</div><div class="card"><div class="num">2</div>advarsler</div></div><div class="card"><a class="btn p" href="#">Alle</a><a class="btn" href="#">Endret</a><a class="btn" href="#">Avvist</a><a class="btn" href="#">Advarsler</a></div><div class="card"><h2>Avviste rader</h2><span class="tag d">R2</span> PTS-0005: Stoppet er Ja, men årsak til stopp mangler. Raden importeres ikke.</div><div class="card"><h2>Advarsler</h2><p><span class="tag w">W8</span> PTS-0002: Fila har revisjon A, gjeldende revisjon er B.</p><p><span class="tag w">W11</span> PTS-0003: Forventet dato levert 09.12.2026 er etter fristen 27.11.2026.</p></div><div class="card"><h2>Endringer</h2><table><tr><th>Jobb</th><th>Felt</th><th>I PTS nå</th><th>I fila</th></tr><tr><td>PTS-0001</td><td>Sandblåst</td><td>–</td><td><b>23.11.2026</b></td></tr><tr><td>PTS-0002</td><td>Sveiset</td><td>–</td><td><b>24.11.2026</b></td></tr><tr><td>PTS-0003</td><td>Forventet dato levert</td><td>01.12.2026</td><td><b>09.12.2026</b></td></tr></table></div><div class="card"><h2>Ingen endring</h2>PTS-0004, PTS-0006</div><div class="card" style="text-align:right"><a class="btn" href="#">Avvis import</a><a class="btn p" href="oversikt.html">Godkjenn import</a></div>','')
