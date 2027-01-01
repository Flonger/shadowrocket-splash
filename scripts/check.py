import re,json,subprocess
from pathlib import Path
from urllib.parse import urlsplit
import youtube
import plus as extras
from check_plus import verify
from update import RULES, ROOT, render, MITM
import os
os.chdir(ROOT)
rev = youtube.previous()["script_commit"]
if not __debug__:
    raise RuntimeError("Run without -O")
active = json.loads(Path('status.json').read_text())['plus_domains']
expected = json.loads(Path("status.json").read_text())["domains"]
assert len(MITM)==35
assert len({h for r in RULES[:3] for h in r["hosts"]})==6

for edition in ['Duo','Plus']:
    f=Path('Splash-'+edition+'.module')
    raw=f.read_text()
    sec={}
    for line in raw.splitlines():
        if not line or line[0]=='#':continue
        if line[0]=='[':
            assert line not in sec
            section=line; sec[line]=[]
        else:sec[section].append(line)
    plus = edition == "Plus"
    required = ['[Rule]', '[URL Rewrite]', '[Body Rewrite]']
    assert list(sec) == required + (['[Header Rewrite]', '[Map Local]', '[Script]'] if plus else []) + ['[MITM]']
    assert not any(x in raw for x in ('ca-p12','enable=true','FINAL,','ca-passphrase'))
    if plus:
        verify(raw,sec,rev,active,core,MITM)
        sec['[Script]']=sec['[Script]'][:1]
        sec['[Rule]']=sec['[Rule]'][:-len(active)]
        sec['[URL Rewrite]']=sec['[URL Rewrite]'][:-len(extras.REJECT)]
        youtube.validate(sec, rev)
        assert raw.count('DOMAIN-SUFFIX') == 1
        sec['[Rule]'] = sec['[Rule]'][len(youtube.UDP):]
        sec['[URL Rewrite]'] = sec['[URL Rewrite]'][len(youtube.REWRITES):]
    else:
        assert not any(x in raw for x in ('script-path','DOMAIN-SUFFIX','googlevideo.com','youtube.com','youtubei.googleapis.com'))
    assert len(sec['[MITM]'])==1
    hosts=sec['[MITM]'][0].split('%APPEND% ')[1].split(',')
    if plus:
        assert hosts[-5:] == ['-redirector*.googlevideo.com','*.googlevideo.com','s.youtube.com','www.youtube.com','youtubei.googleapis.com']
        hosts=hosts[:-5]
        extra=sorted(extras.HOSTS-MITM)
        assert hosts[-len(extra):]==extra
        hosts=hosts[:-len(extra)]
    assert len(hosts)==len(set(hosts)) and all(re.fullmatch('[a-z0-9.-]+',x) for x in hosts)
    blocked=set(); udp=set()
    for l in sec['[Rule]']:
        m=re.fullmatch('DOMAIN,([a-z0-9.-]+),REJECT',l)
        if m:blocked.add(m[1]);continue
        m=re.fullmatch(r'AND,\(\(DOMAIN,([a-z0-9.-]+)\),\(PROTOCOL,UDP\)\),REJECT',l)
        assert m,l
        udp.add(m[1])
    assert len(udp)==2 and udp<=set(hosts)
    assert len(blocked)==expected and not blocked.intersection(hosts) and len(sec['[Rule]'])==expected+2
    assert not any(x.endswith(('googlevideo.com','youtube.com','youtubei.googleapis.com')) for x in blocked)
    rules=RULES if edition=="Plus" else RULES[:3]
    assert raw==render(edition, blocked, rules, rev, active)
    assert set(hosts)=={h for rule in rules for h in rule["hosts"]}
    if edition=="Duo":
        core=blocked
    else:
        assert core==blocked
    assert set('tmead.y.qq.com tmeadcomm.y.qq.com tmeadquic.y.qq.com tmeadbak.y.qq.com ads3-normal-lq.zijieapi.com ads5-normal-hl.zijieapi.com'.split())<=blocked
    patterns=[]; filters=[]
    for l in sec['[URL Rewrite]']:
        p,sep,act=l.split()
        assert sep=='-' and act in ['reject-dict','reject']
        patterns.append(re.compile(p))
    for l in sec['[Body Rewrite]']:
        typ,p,act=l.split(' ',2)
        assert typ=='http-response-jq' and act[0]==act[-1]=="'"
        patterns.append(re.compile(p));filters.append(act[1:-1])
    def match(u):
        h=urlsplit(u).hostname
        return int(h in blocked)+sum(1 for pattern in patterns if pattern.search(u))
    urls=set(); neg=set()
    for rule in rules:
        hs,sample=rule["hosts"],rule["sample"]
        for h in hs:
            for port in ['',':443']:
                urls.add('https://'+h+port+sample+('&' if '?' in sample else '?')+'test=1')
            neg.add('https://'+h+'.example.org'+sample)
            if h not in udp:neg.add('https://'+h+'/not-the-ad-path?a=1')
    for h in ['app.bilibili.com','app.biliapi.net','app.biliapi.com']:
        urls.update('https://'+h+'/x/v2/splash/'+p for p in ['list','show','brand/list','event/list2'])
        neg.update('https://'+h+p for p in ['/x/v2/splash/listener','/x/v2/splash/event/list22','/x/v2/feed/index','/x/player/playurl','/x/v2/search/type','/x/v2/account/myinfo'])
    neg.update('https://'+p for p in ['u.y.qq.com/cgi-bin/musicu.fcg','y.gtimg.cn/music/common/upload/cover/a.jpg','y.gtimg.cn/music/photo_new/T001.jpg','www.youtube.com/watch?v=a','youtubei.googleapis.com/youtubei/v1/player','api.m.jd.com/client.action?functionId=startVideo','api.m.jd.com/client.action?functionId=login','api.pinduoduo.com/api/cappuccino/splashing','www.google.com','www.bilibili.com','api.bilibili.com/x/player/playurl','example.invalid/','api3-normal-lf.zijieapi.com/video/play','v3-dy-o.zjcdn.com/video/tos/sample'])
    assert {urlsplit(u).hostname for u in urls}==set(hosts)
    for u in urls:assert match(u)==1,(u,match(u))
    for u in neg:assert match(u)==0,(u,match(u))
    fixtures=[
    ({"code":0,"data":{"show":[1],"account":{},"event_list":[1],"preload":[1],"list":[2],"keep":5}},{"code":0,"data":{"show":[],"event_list":[],"list":[],"keep":5}}),
    ({"images":[2],"showTimesDaily":2,"x":5},{"images":[],"showTimesDaily":0,"x":5}),
    ({"errorCode":0,"adSlots":[2],"splashUiConfig":{},"splashLottieFile":"abc","x":3},{"errorCode":0,"x":3}),
    ({"code":0,"data":{"splash":{},"x":3}},{"code":0,"data":{"x":3}}),
    ({"data":{"splash":{},"ads_groups":[2],"loading_img":"abc","x":3}},{"data":{"ads_groups":[],"x":3}}),
    ({"data":{"taobao-splash":{"data":[1],"z":4},"x":3}},{"data":{"taobao-splash":{"data":[],"z":4},"x":3}})]
    assert len(filters)==(1 if edition=='Duo' else 6)
    checks=0
    for ix,j in enumerate(filters):
        pairs=[fixtures[ix]]+[(v,v) for v in [None,[],{"data":42},{"code":-1,"message":"login failed"},"",{"data":{"items":[1],"keep":True}}]]
        val=subprocess.run(['jq','-c',j],input='\n'.join(json.dumps(x) for x,y in pairs),text=True,capture_output=True,check=True)
        got=list(map(json.loads,val.stdout.splitlines()))
        assert got==[y for x,y in pairs],(ix,got)
        checks+=len(got)
    print(edition,'domains',len(blocked),'hosts',len(hosts),'URL targets',len(urls),'pass-through',len(neg),'jq fixtures',checks)
