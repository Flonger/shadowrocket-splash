"""Reviewed Plus 2 paths. No remote config, credentials, or unpinned script URLs."""

ASSET = "f4c01999403d3b2c370bdc5e40a370c8c2ec1d99"
BASE = "https://raw.githubusercontent.com/Flonger/shadowrocket-splash/" + ASSET + "/modules/"
DRAMA = [f"ads{i}-normal-{region}.zijieapi.com" for region in ("lf", "lq") for i in (0,1,2,4)]
TRACK = ["app-measurement.com", "www.google-analytics.com", "api.mixpanel.com",
         "data.flurry.com", "log0-applog-lf.fqnovel.com", "log3-applog-lf.fqnovel.com",
         "log5-applog-lf.fqnovel.com", "rtlog3-applog-lf.fqnovel.com", "rtlog5-applog-lf.fqnovel.com"]
OPTIONS = {
    "红果广告域名":"*", "统计追踪域名":"*", "番茄红果信息流":"true",
    "B站增强":"true", "小红书增强":"true", "隐藏直播":"false", "隐藏商品":"false",
    "微信公众号":"true", "微博增强":"true", "隐藏微博热推":"false", "知乎增强":"true",
    "高德增强":"true", "百度网盘":"true", "字幕语言":"zh-Hans", "双语字幕":"false",
    "精简导航":"false", "隐藏Shorts":"false", "隐藏上传":"false"
}
BILI = ('app.bilibili.com','app.biliapi.com','app.biliapi.net')
GRPC = BILI + ('grpc.biliapi.net',)
VIEW = r'/bilibili\.app\.viewunite\.v1\.View/'
XHS = tuple(p+'.'+d for d in ['xiaohongshu.com','rnote.com'] for p in ['edith','so','rec'])
FQ = ('api5-normal-sinfonlinea.fqnovel.com','api5-normal-sinfonlinec.fqnovel.com',
      'api5-normal-lf.fqnovel.com','api.fqnovel.com','reading.snssdk.com')
WECHAT = ('mp.weixin.qq.com',)
WEIBO = ('api.weibo.cn','api.weibo.com','mapi.weibo.cn','mapi.weibo.com')
ZHIHU = ('api.zhihu.com',)
AMAP = ('m5.amap.com',)
PAN = ('pan.baidu.com',)
HOSTS = set(GRPC + XHS + FQ + WECHAT + WEIBO + ZHIHU + AMAP + PAN + ('optimus-ads.amap.com',))

def var(key):
    return "{{{" + key + "}}}"

def metadata():
    return [
        "#!arguments=" + ",".join(k+":"+v for k,v in OPTIONS.items()),
        r"#!arguments-desc=红果广告域名和统计追踪域名用 * 开启，off 关闭。域名拦截跨应用。\n字幕语言填 zh-Hans、zh-Hant 或 off。双语仅用于中文翻译轨。\n其余参数 true 开、false 关。隐藏 Shorts 或上传需先打开精简导航。\n增强开关只影响对应新规则，不移除 HTTPS 主机。详细范围见仓库说明。"
    ]

def domains(blocked,active):
    # The first clause always restricts the switch to one exact hostname.
    return ["AND,((DOMAIN,"+h+"),(DOMAIN-WILDCARD,"+var(key)+")),REJECT"
            for key,items in [("红果广告域名",DRAMA),("统计追踪域名",TRACK)]
            for h in items if h in active and h not in blocked]

def pattern(flag, hosts, path):
    # Positive assertion leaves the literal https scheme intact. Only 'true' contains 't'.
    gate = "(?=h[" + var(flag) + "])"
    return '^' + gate + r'https://(?:' + '|'.join(h.replace('.',r'\.') for h in hosts) + r')(?::443)?' + path + r'/?(?:\?|$)'

REJECT = [
    ("小红书增强",('edith.xiaohongshu.com','edith.rnote.com'),r'/api/sns/v1/surprisebox/get_style'),
    ("微信公众号",WECHAT,r'/mp/cps_product_info'),
    ("知乎增强",ZHIHU,r'/commercial_api/app_float_layer'),
    ("高德增强",AMAP,r'/ws/(?:shield/dsp/app/startup/init|valueadded/alimama/splash_screen(?:_rt)?)'),
    ("高德增强",('optimus-ads.amap.com',),r'/uploadimg/[a-zA-Z0-9_-]+\.gif'),
    ("百度网盘",PAN,r'/rest/\d+\.\d+/pcs/(?:ad|adx)'),
    ("百度网盘",PAN,r'/act/v\d+/bchannel/list'),
]
FEEDS = [
    ('bili','B站增强',BILI,r'/x/v2/feed/index'),
    ('xhs','小红书增强',XHS,r'/api/sns/v\d+/(?:homefeed|followfeed|search/notes)'),
    ('wx','微信公众号',WECHAT,r'/mp/getappmsgad'),
    ('weibo','微博增强',WEIBO,r'/2/(?:cardlist|searchall|groups/timeline|statuses/(?:(?:unread_)?friends[/_]timeline|container_timeline(?:_hot)?|unread_hot_timeline|video_mixtimeline))'),
    ('zhihu','知乎增强',ZHIHU,r'/(?:topstory/(?:recommend|hot-lists/total)|moments_v3|questions/\d+/(?:answers|feeds)|(?:answers|articles)/v2/\d+)'),
    ('fq','番茄红果信息流',FQ,r'/(?:reading|novel|shortvideo|short_video|video|audio|book|series)/(?:[a-z0-9_-]+/)?(?:[a-z0-9_-]+/)?(?:[a-z0-9_-]+/)?(?:feed|recommend|recommend_list|feed_list|cell_list)(?:/v\d+)?'),
]
# No commas in Shadowrocket script patterns.
VIEW_PATTERN=pattern("B站增强",GRPC,VIEW+'(?:View|AIRelateAsync|RelatesFeed|ViewProgress)')
PAUSE=pattern("B站增强",GRPC,VIEW+'PlayPause')
SUBS=pattern("双语字幕",('www.youtube.com','youtubei.googleapis.com'),'/api/timedtext')

def rewrites():
    return [pattern(flag,hosts,path)+' - '+('reject' if 'gif' in path else 'reject-dict')
            for flag,hosts,path in REJECT]

def extra_sections():
    return {
        '[Header Rewrite]':['http-request '+VIEW_PATTERN+' header-replace grpc-accept-encoding identity'],
        '[Map Local]':[PAUSE+' data-type=base64 data="AAAAAAA=" status-code=200 header="Content-Type:application/grpc|Content-Length:5|grpc-status:0"']
    }

def scripts():
    def handler(label,p,filename,options=''):
        return ('plus_'+label+'=type=http-response,pattern='+p+',requires-body=1,max-size='+
                ('1048576,binary-body-mode=1' if label=='view' else '4194304')+
                ',timeout=5,script-path='+BASE+filename+'.js'+options)
    lines=[]
    for label,flag,hosts,path in FEEDS:
        arg=label
        if label=='xhs':
            arg+='|'+var('隐藏直播')+'|'+var('隐藏商品')
        if label=='weibo':
            arg+='|||'+var('隐藏微博热推')
        lines.append(handler(label,pattern(flag,hosts,path),'feed',',argument='+arg))
    return lines+[handler('view',VIEW_PATTERN,'view'),handler('subtitles',SUBS,'subtitles')]

def guide(rev):
    import youtube
    p=pattern('精简导航',('youtubei.googleapis.com',),'/youtubei/v1/guide')
    return ('flonger_guide=type=http-response,pattern='+p+
            ',requires-body=1,max-size=1048576,binary-body-mode=1,script-path=https://raw.githubusercontent.com/'+
            youtube.resource(rev)+',argument={"blockShorts":'+var('隐藏Shorts')+
            ',"blockUpload":'+var('隐藏上传')+',"blockImmersive":false}')

def build(lines,hosts,decrypt,rev,active):
    lines[0] += ' · 2.0'
    lines[1] = '#!desc=Plus 2.0 · 开屏、信息流、字幕与隐私过滤。编辑参数可调。新增 HTTPS 主机详见说明。YouTube '+rev[:8]
    lines[2:2]=metadata()
    def append_to(section,items):
        i=lines.index(section)-1
        lines[i:i]=items
    append_to('[URL Rewrite]',domains(hosts,ALLOWED if active is None else active))
    append_to('[Body Rewrite]',rewrites())
    for section,values in extra_sections().items():
        append_to('[Script]',['',section]+values)
    lines.extend([guide(rev)]+scripts())
    extra=sorted(HOSTS-set(decrypt))
    if set(extra)&hosts:
        raise ValueError('Blocked enhanced HTTPS host')
    decrypt.extend(extra)

# Remote input can only remove/reinstate reviewed hosts. Never import remote syntax.
SOURCES = {
    "extra_drama":"GooseAIAgent/ProxyRule/main/QuantumultX/hongguo-ads/hongguo-ads.list",
    "extra_novel":"taiji951906413/fanqie-loon/main/fanqie.plugin",
}
ALLOWED = set(DRAMA + TRACK)

def refresh(folder, previous):
    previous=set(previous)
    if not previous <= ALLOWED:
        raise ValueError("Unexpected Plus host")
    active=set(TRACK[:4])
    for name, known, rule in (
        ('extra_drama',set(DRAMA),'host,{},reject'),
        ('extra_novel',set(TRACK[4:]),'DOMAIN-SUFFIX,{},REJECT')
    ):
        try:
            content=(folder/name).read_text(encoding='utf-8-sig')
            if len(content)>100000:
                raise ValueError()
            exact=set(line.strip() for line in content.splitlines())
            found={h for h in known if rule.format(h) in exact}
            if len(found)<len(known)-2:
                raise ValueError()
        except (OSError,ValueError):
            print("::warning::Retaining reviewed hosts for",name)
            found=previous & known
        active.update(found)
    return sorted(active)
