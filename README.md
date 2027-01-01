# 开屏整合 · Plus + YouTube · 2.0

[![每日更新](https://github.com/Flonger/shadowrocket-splash/actions/workflows/sync.yml/badge.svg)](https://github.com/Flonger/shadowrocket-splash/actions/workflows/sync.yml)

已订阅 Plus 的用户直接更新原模块。小火箭的「配置 → 模块」显示名称末尾为 **2.0** 后，重新连接即可。首次使用只添加以下一个远程模块，停用重复的同类脚本。无需替换节点或分流配置。

**[复制或打开 Plus 订阅](https://raw.githubusercontent.com/Flonger/shadowrocket-splash/main/Splash-Plus.module)**

在「设置 → 自动更新 → 模块」开启后台更新，间隔选 1 天，并允许 iOS 后台刷新。手机刷新与仓库构建分别执行。粘贴模块正文保存的本地副本不能跟随订阅更新。

## 功能和开关

进入「配置 → 模块 → 选择 Plus → 编辑参数」，修改后保存、重连并重开目标 App。增强开关只控制 2.0 新增的对应处理。原有通用广告规则和开屏处理仍会生效。

| 参数 | 默认值 | 处理范围 |
| --- | --- | --- |
| 红果广告域名 | * | 最多 8 个审核过的字节广告候选域名，填 off 关闭。会影响访问同一域名的其他应用和激励广告 |
| 统计追踪域名 | * | 4 个通用统计域名和最多 5 个番茄日志域名，填 off 关闭。可能影响应用统计与归因 |
| 番茄红果信息流 | true | 尝试过滤红果、番茄小说、番茄畅听共用服务返回的广告卡片。仅覆盖匹配的列表，不自动上滑、不改变倒计时或解锁状态 |
| B站增强 | true | 首页推荐、轮播、播放暂停广告和部分视频相关推荐。建议启用 HTTP/2 解密。压缩或多帧 gRPC 响应原样放行 |
| 小红书增强 | true | 搜索、关注和首页的赞助卡片及部分弹窗 |
| 隐藏直播、隐藏商品 | false | 分别隐藏小红书直播和带商品标记的内容，需开启小红书增强 |
| 微信公众号 | true | 文章广告、商品推广，未添加聊天服务 |
| 微博增强、隐藏微博热推 | true、false | 过滤时间线及搜索推广标记，可额外隐藏部分搜索推荐 |
| 知乎增强 | true | 推荐、热榜、回答列表中明确标记的广告和推广弹窗 |
| 高德增强 | true | 启动推广及部分广告动图 |
| 百度网盘 | true | 广告位及推广列表，无下载、账号、会员或订单处理 |
| 字幕语言 | zh-Hans | YouTube 优先简体中文。繁体填 zh-Hant，恢复原字幕选择填 off。依赖视频字幕和自动翻译可用性 |
| 双语字幕 | false | 填 true 后处理中文翻译字幕的 JSON3 或 XML 响应。向 YouTube 额外请求同一字幕的原文，不转发请求头。仅拼接时间一致的片段，失败保留译文 |
| 精简导航 | false | 交给上游处理 YouTube 导航，开启后也会过滤上游指定的付费推广入口 |
| 隐藏Shorts、隐藏上传 | false | 需先打开精简导航。仅控制导航入口，与播放页去广告独立 |

两个域名开关的星号用于已经限定精确域名的 AND 条件。其余布尔项填 true 或 false。规则在小火箭连接、使用配置路由并成功加载时生效，无法删除 App 本地缓存的广告。

## HTTPS 解密和数据范围

域名拦截无需解密。URL、正文和脚本处理需要已启用 HTTPS 解密并信任自己的证书。模块不含证书、节点、账号、DNS 配置或外部翻译服务。**解密按主机生效，同一主机的其他请求也可能被解密，包括登录或个人数据。关闭功能开关不会移除解密主机。** 如无法接受范围、出现证书错误或登录、播放、下载异常，先停用 Plus 并重新连接。请勿上传证书、账号、带签名的字幕地址或完整日志。

Plus 保留原有 35 个开屏主机及 YouTube 范围，新增 18 个精确主机。完整清单见 [模块末尾](Splash-Plus.module)。

| 场景 | 新增主机 |
| --- | --- |
| 红果和番茄 | api.fqnovel.com、api5-normal-lf.fqnovel.com、api5-normal-sinfonlinea.fqnovel.com、api5-normal-sinfonlinec.fqnovel.com、reading.snssdk.com |
| B站 | grpc.biliapi.net |
| 小红书 | rec.rnote.com、rec.xiaohongshu.com、so.rnote.com、so.xiaohongshu.com |
| 微信公众号 | mp.weixin.qq.com |
| 微博 | api.weibo.com、mapi.weibo.cn、mapi.weibo.com |
| 知乎 | api.zhihu.com |
| 高德 | m5.amap.com、optimus-ads.amap.com |
| 百度网盘 | pan.baidu.com |

YouTube 保留 youtubei.googleapis.com、www.youtube.com、s.youtube.com 和 *.googlevideo.com，排除 redirector*.googlevideo.com。沿用 [iFansClub](https://github.com/akiralereal/ifansclub-toolkit) 的播放和 Shorts 脚本，涉及浏览、搜索、播放、相关推荐、画中画和后台播放字段。新增可选导航处理，不启用账号设置接口。[YouTube 服务说明](https://support.google.com/youtube/answer/14129599?hl=zh-Hans) 提示广告拦截可能影响播放。

## 自动更新与回退

- [GitHub Actions](https://github.com/Flonger/shadowrocket-splash/actions/workflows/sync.yml) 每天 UTC 20:23（北京时间次日 04:23）启动检查，排队可能延迟。通过检查后仅更新变化的产物。
- 通用清单按 [approved.txt](approved.txt) 及交叉来源筛选。增强清单只允许已审的红果 8 个、番茄 5 个主机随上游撤销或恢复，另外 4 个统计域名固定。候选异常时沿用该组旧记录。明细见 [status.json](status.json)。
- YouTube 仅接受指定仓库的固定提交，在无网络容器测试广告、字幕及导航后更新版本。失败时继续使用前一个通过测试的脚本。新增的三个[本仓库脚本](modules)使用固定提交，发布前核对公开内容。新脚本、HTTPS 主机和路径由维护者复核后发版，手机沿原链接更新。
- [2.0 前的 Plus 快照](https://raw.githubusercontent.com/Flonger/shadowrocket-splash/0d55e7fef2f8968a9f75394d44fc3d4180eafef2/Splash-Plus.module) 可临时替换故障版本，固定快照不再更新。不要同时开启两个版本。另有 [Duo 重点版](https://raw.githubusercontent.com/Flonger/shadowrocket-splash/main/Splash-Duo.module)，仅含原通用域名与红果、QQ 音乐、B站原有专项，6 个 HTTPS 主机，无脚本。
- 维护者依次运行 python3 scripts/test_release.py、python3 scripts/update.py 和 python3 scripts/check.py。需 Python 3.9+、Node.js 22+、curl、jq。新增脚本先提交，更新 scripts/plus.py 中的 ASSET 后再构建。仅改生成模块会被下次更新覆盖。
- 测试覆盖规则匹配、参数替换、模拟数据和异常放行。真机效果取决于小火箭版本、证书、服务端投放及 App 版本。域名拦截无法保证移除所有倒计时、贴片或原生广告。

## 数据来源和改动

- [iFansClub Toolkit](https://github.com/akiralereal/ifansclub-toolkit) 的通用与红果模块、[Startup Ads](https://github.com/osuphi/shadowrocket-startup-ads) 的开屏规则，提取域名，筛选并重写部分接口处理。
- [QQ 音乐专项](https://github.com/ddddsj1321918923/QuantumultX-QQMusic-AdBlock) 提供广告主机候选，[GMOogway](https://github.com/GMOogway/shadowrocket-rules) 用于交叉核对。后缀条目只作为同名主机参考。
- [Biliverse](https://github.com/Biliverse/ADBlock) 与 [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script/tree/master/script/startup) 用于核对开屏接口。B 站的响应处理在模块内使用 jq 实现。

- [BiliSR](https://github.com/bkmashiro/BiliSR)、[fmz200](https://github.com/fmz200/wool_scripts)、[GooseAIAgent](https://github.com/GooseAIAgent/ProxyRule)、[fanqie-loon](https://github.com/taiji951906413/fanqie-loon)、[DualSubs](https://github.com/DualSubs/YouTube) 用于核对应用广告标识、接口、域名及字幕格式。新增脚本按公开接口信息单独实现。

整合模块沿用上游 GPL v3 许可，修改包括精确匹配、去重、冲突处理、分版和离线校验。上游项目及各自贡献者保留其权利。详见 [LICENSE](LICENSE)。
