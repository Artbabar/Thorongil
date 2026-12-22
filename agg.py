import csv, json, re, sys
src = sys.argv[1]
rows = list(csv.DictReader(open(src + '/matches.csv')))
rk = json.load(open(src + '/champions.json'))['rank']
OV = {'MonkeyKing':'Wukong','DrMundo':'Dr. Mundo','KSante':"K'Santé",'Belveth':"Bel'Veth",'Chogath':"Cho'Gath",
      'Khazix':"Kha'Zix",'Nunu':'Nunu & Willump','Leblanc':'LeBlanc','FiddleSticks':'Fiddlesticks','RekSai':"Rek'Sai",
      'KogMaw':"Kog'Maw",'Velkoz':"Vel'Koz",'Kaisa':"Kai'Sa",'JarvanIV':'Jarvan IV'}
def nm(c): return OV.get(c) or re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', c)
RM = {'JUNGLE':'Jungle','MIDDLE':'Mid','TOP':'Top','BOTTOM':'ADC','UTILITY':'Support'}
adv = {}
for r in rows:
    k = nm(r['champion']) + '|' + RM.get(r['role'], r['role'])
    a = adv.setdefault(k, dict(g=0,w=0,k=0,d=0,a=0,cs=0,vis=0,gd=0,gn=0))
    a['g'] += 1; a['w'] += int(r['win']); a['k'] += int(r['kills']); a['d'] += int(r['deaths']); a['a'] += int(r['assists'])
    a['cs'] += float(r['cs_min']); a['vis'] += float(r['vision_min'])
    if r['gold_diff_15'] != '': a['gd'] += int(r['gold_diff_15']); a['gn'] += 1
out = {}
for k, a in adv.items():
    g = a['g']
    out[k] = [g, a['w'], round(a['k']/g,1), round(a['d']/g,1), round(a['a']/g,1), round((a['k']+a['a'])/max(a['d'],1),2),
              round(a['cs']/g,1), round(a['gd']/a['gn']) if a['gn'] else None, round(a['vis']/g,2)]
n = len(rows); K=sum(int(r['kills']) for r in rows); D=sum(int(r['deaths']) for r in rows); A=sum(int(r['assists']) for r in rows)
jg = [r for r in rows if r['role']=='JUNGLE' and r['gold_diff_15']!='']
peak = max((v for v in out.items() if v[1][0] >= 5), key=lambda x: x[1][6])
S = dict(n=n, w=sum(int(r['win']) for r in rows), k=round(K/n,1), d=round(D/n,1), a=round(A/n,1), kda=round((K+A)/D,2),
  cs=round(sum(float(r['cs_min']) for r in rows)/n,1), peak=[peak[0].split('|')[0], peak[1][6]],
  gd=round(sum(int(r['gold_diff_15']) for r in jg)/len(jg)), gdn=len(jg),
  vis=round(sum(float(r['vision_min']) for r in rows)/n,2), vsc=round(sum(int(r['vision']) for r in rows)/n),
  kp=round(sum(float(r['kill_part']) for r in rows)/n*100), first=rows[0]['date'], last=rows[-1]['date'])
solo = [x for x in rk if x['queue']=='RANKED_SOLO_5x5' and x['account'].startswith('Thorongil')][0]
S['rank'] = solo['tier'].capitalize() + ' ' + solo['rank']; S['lp'] = solo['lp']
json.dump({'S': S, 'ADV': out}, open('/home/claude/build/api.json','w'), ensure_ascii=False, separators=(',',':'))
print(json.dumps(S, ensure_ascii=False)); print(len(out), 'champion/role')
