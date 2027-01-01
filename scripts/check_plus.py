"""Regression tests for the exact subscription, including expanded Shadowrocket parameters."""
import base64
import os
import contextlib
import io
import fnmatch
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import plus
import youtube

def config(raw, overrides):
    line, = [line for line in raw.splitlines() if line.startswith('#!arguments=')]
    params=dict(p.split(':',1) for p in line.partition('=')[2].split(','))
    assert params == plus.OPTIONS
    assert set(re.findall(r'\{\{\{([^{}]+)\}\}\}',raw))==set(params)
    params.update(overrides)
    for k,v in params.items():
        raw=raw.replace(plus.var(k),v)
    assert '{{{' not in raw
    rules=[]
    section=''
    for line in raw.splitlines():
        if not line or line.startswith('#'): continue
        if line.startswith('['): section=line; continue
        if section=='[Script]':
            rules.append(re.compile(line.split('pattern=',1)[1].split(',',1)[0]))
            if line.startswith('flonger_'):
                arg=json.loads(line.split(',argument=')[1])
                if 'captionLang' in arg: assert arg['captionLang']==params['字幕语言']
                else: assert arg['blockUpload']==(params['隐藏上传']=='true') and arg['blockShorts']==(params['隐藏Shorts']=='true')
        if section in ('[Map Local]','[URL Rewrite]'):rules.append(re.compile(line.split()[0]))
        if section=='[Body Rewrite]':rules.append(re.compile(line.split()[1]))
    return lambda suffix:sum(bool(r.search('https://'+suffix)) for r in rules)

def verify(raw,sections,rev,active,blocked,baseline):
    assert set(active)<=plus.ALLOWED and len(set(active))==len(active)>=13
    assert not set(active)&(set(blocked)|plus.HOSTS|baseline)
    assert len(plus.HOSTS-baseline)==18
    assert sections['[Script]'][1:]==[plus.guide(rev)]+plus.scripts()
    assert sections['[Script]'][0]==youtube.handler_line(rev)
    for key,values in plus.extra_sections().items(): assert sections[key]==values
    assert base64.b64decode(re.search(r'data="([^"]+)"',sections['[Map Local]'][0])[1])==bytes(5)
    extras=plus.domains(blocked,active)
    assert sections['[Rule]'][-len(extras):]==extras and len(extras)==len(active)
    assert sections['[URL Rewrite]'][-len(plus.REJECT):]==plus.rewrites()
    for row in extras:
        host,key=re.fullmatch(r'AND,\(\(DOMAIN,([^,()]+)\),\(DOMAIN-WILDCARD,\{\{\{([^}]+)\}\}\}\)\),REJECT',row).groups()
        assert host in active and fnmatch.fnmatchcase(host,plus.OPTIONS[key])
        assert not fnmatch.fnmatchcase(host,'off')
    assert all(plus.BASE in line for line in sections['[Script]'][2:])
    assert re.fullmatch('[0-9a-f]{40}',plus.ASSET)
    assert raw.count('script-path=')==10
    defaults=config(raw,{})
    off=config(raw,{k:'false' for k,v in plus.OPTIONS.items() if v=='true'})
    opt=config(raw,{'双语字幕':'true','精简导航':'true','隐藏上传':'true','隐藏Shorts':'true','字幕语言':'zh-Hant'})
    tests={
        'bili':'/x/v2/feed/index','wx':'/mp/getappmsgad','weibo':'/2/statuses/friends_timeline',
        'xhs':'/api/sns/v6/homefeed','zhihu':'/topstory/recommend','fq':'/reading/feed/v1'
    }
    cases=[(flag,host+tests[label]) for label,flag,hosts,_ in plus.FEEDS for host in hosts]
    for host in plus.GRPC:
        for name in ['PlayPause','View','AIRelateAsync','RelatesFeed','ViewProgress']:
            cases.append(('B站增强',host+'/bilibili.app.viewunite.v1.View/'+name))
    cases += [(flag,row) for (flag,_,_),row in zip(plus.REJECT,[
        'edith.xiaohongshu.com/api/sns/v1/surprisebox/get_style','mp.weixin.qq.com/mp/cps_product_info',
        'api.zhihu.com/commercial_api/app_float_layer','m5.amap.com/ws/shield/dsp/app/startup/init',
        'optimus-ads.amap.com/uploadimg/a_0.gif','pan.baidu.com/rest/2.0/pcs/adx','pan.baidu.com/act/v1/bchannel/list'])]
    cases += [('微博增强','api.weibo.cn/2/searchall'),('小红书增强','so.rnote.com/api/sns/v1/search/notes'),
              ('番茄红果信息流','api.fqnovel.com/audio/recommend/v2'),('知乎增强','api.zhihu.com/questions/123/answers')]
    singles={flag:config(raw,{flag:'false'}) for flag in {f for f,_ in cases}}
    for flag,url in cases:
        assert defaults(url)==opt(url+'?uid=1')==1,url
        assert off(url)==0 and singles[flag](url)==0,url
        assert all(test(url)==1 for other,test in singles.items() if flag!=other),url
        assert defaults(url.replace('/','.invalid/',1))==defaults(url+'suffix')==0,url
    for path in ['www.youtube.com/api/timedtext','youtubei.googleapis.com/api/timedtext','youtubei.googleapis.com/youtubei/v1/guide']:
        assert defaults(path)==0 and opt(path+'?v=id')==1
    for url in ['pan.baidu.com/rest/2.0/pcs/file','pan.baidu.com/api/download','pan.baidu.com/pmall/order/privilege/info',
                'mp.weixin.qq.com/s?id=1','mp.weixin.qq.com/mp/profile_ext','api.zhihu.com/me','api.weibo.cn/2/account/login',
                'm5.amap.com/ws/mapapi/navigation','reading.snssdk.com/reading/book/detail','api.fqnovel.com/video/play',
                'grpc.biliapi.net/bilibili.app.playerunite.v1.Player/PlayViewUnite','youtubei.googleapis.com/youtubei/v1/account/get_setting',
                'app.bilibili.com/x/v2/reply','edith.xiaohongshu.com/api/sns/v1/login']:
        assert defaults(url)==opt(url)==0,url
    if os.environ.get("GITHUB_ACTIONS")=="true":
        # Only compare immutable asset bytes, never execute downloaded code.
        for name in ('feed.js','view.js','subtitles.js'):
            public=subprocess.check_output(['curl','-q','-fsS','--max-time','20','--retry','2',
                '--proto','=https','--max-filesize','100000',plus.BASE+name])
            assert public==Path('modules',name).read_bytes(), name
    with TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        root=Path(tmp)
        (root/'extra_drama').write_text('\n'.join('host,'+h+',reject' for h in plus.DRAMA[1:]+['example.com']))
        (root/'extra_novel').write_text('hostname = *')
        assert set(plus.refresh(root,plus.ALLOWED))==plus.ALLOWED-{plus.DRAMA[0]}
    subprocess.run(['node','scripts/test-plus.cjs'],check=True)
    print('Plus 2 routes',len(cases),'independent switches',len(singles),'extra domains',len(active))
