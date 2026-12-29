# Shadowrocket 开屏与 YouTube 过滤

[![每日更新](https://github.com/Flonger/shadowrocket-splash/actions/workflows/sync.yml/badge.svg)](https://github.com/Flonger/shadowrocket-splash/actions/workflows/sync.yml)

想同时过滤开屏和 YouTube 广告，只订阅 **Plus**。复制下表的链接到小火箭「配置 → 模块 → ＋」。保存并启用远程模块，无需替换配置文件。首页「全局路由」选「配置」，重新连接。已从文本粘贴过本地版的用户，请先停用旧副本和重复的去广告模块。已有 Plus 订阅请直接刷新，看到「开屏整合 · Plus + YouTube」后关闭独立 YouTube 模块。

| 订阅 | 适用范围 | HTTPS 解密范围 |
| --- | --- | ---: |
| [Plus + YouTube](https://raw.githubusercontent.com/Flonger/shadowrocket-splash/main/Splash-Plus.module) | 含三款重点应用、YouTube、京东、淘宝、拼多多、小红书、微博、网易云音乐等 | 35 个开屏主机及以下 YouTube 范围 |
| [Duo 重点版](https://raw.githubusercontent.com/Flonger/shadowrocket-splash/main/Splash-Duo.module) | B 站、QQ 音乐、红果短剧 | 6 个主机，无 YouTube 脚本 |

两版的通用域名拦截和三款重点应用规则相同。域名规则可能影响其他使用同一服务的应用。URL 和正文重写依赖当前配置的 HTTPS 解密，解密覆盖同一主机的其他请求。启用前请检查模块末尾的主机名单。订阅不包含证书、节点或 DNS 设置。小火箭断开时规则不再处理流量，本地已有广告也不会被删除。

## Plus 中的 YouTube 处理

- 来自 [iFansClub 的 YouTube 模块](https://github.com/akiralereal/ifansclub-toolkit/blob/main/dist/shadowrocket/youtube.module)。Plus 包含两条 UDP 规则、五条 URL 改写及一个二进制响应脚本。脚本跟随上游正式模块自动更新。每次发布使用测试通过的提交地址，版本变化会更新 Plus 中的脚本链接。小火箭刷新远程模块时会拿到新链接，无需单独订阅或改地址。
- 解密范围包含 `youtubei.googleapis.com`、`www.youtube.com`、`s.youtube.com` 和 `*.googlevideo.com`，排除 `redirector*.googlevideo.com`。脚本可读取和修改匹配的浏览、搜索、播放、相关推荐及 Shorts 响应，也会处理画中画与后台播放字段。未启用导航和账号设置处理。请在信任脚本与解密范围后使用。
- 需要当前配置正确开启 HTTPS 解密和脚本加载。上游接口变动、网络状况和服务端投放均会影响结果。[YouTube 对广告拦截的说明](https://support.google.com/youtube/answer/14129599?hl=zh-Hans) 提示播放可能受限。要仅撤销 YouTube 合并，可改用[上一个 Plus 快照](https://raw.githubusercontent.com/Flonger/shadowrocket-splash/dbd3356e15ef091c5866faab0f60fac0b3f8279b/Splash-Plus.module)，该快照不再自动更新。

## 更新与回退

- 远程模块在小火箭「设置 → 自动更新 → 模块」中开启自动后台更新，建议间隔 1 天。iOS 需要允许后台 App 刷新。只复制模块内容会变成本地副本。
- 每天 UTC 20:23（北京时间次日 04:23）由 GitHub Actions 检查上游，也可在 [Actions](https://github.com/Flonger/shadowrocket-splash/actions/workflows/sync.yml) 手动执行。平台排队可能导致延迟。无变化时保留原模块，按月记录检查月份。上游异常或测试失败时不发布。最新运行结果以 Actions 为准。
- 如登录、搜索、播放或续播异常，先停用订阅并重新连接。需要固定旧版时，从 [提交历史](https://github.com/Flonger/shadowrocket-splash/commits/main/) 找到正常版本，用该提交的完整 SHA 替换订阅链接中的 main。请勿提交证书、账号或完整请求日志。

## 更新范围

开屏规则生成器仅提取精确域名并去重。已有审核清单见 [approved.txt](approved.txt)。新增主机必须有广告特征、位于已审核的父域，并同时在候选源和交叉核对库出现。敏感服务、HTTPS 主机冲突、输入缺失、大量突变等检查会过滤候选或阻止发布。

[status.json](status.json) 列出候选域名、B 站开屏路径差异和 YouTube 当前脚本提交及校验值。

YouTube 更新任务每天只从 iFansClub 正式模块读取脚本版本号，限定仓库和文件路径。在只读任务中检查脚本格式和异常网络调用，再用断网容器验证模拟播放、Shorts 和异常响应。通过后将版本号和校验值传给发布任务。脚本下载、校验或模拟失败时保留旧版本，下次自动重试，其他规则仍可更新。自动检测无法保证第三方脚本安全或真实广告拦截率。上游格式变化可能使更新暂停。

YouTube 解密范围、URL 匹配和脚本触发接口固定在 [scripts/youtube.py](scripts/youtube.py)，不会随脚本自动扩大。新增 HTTPS 主机、正文处理和 URL 规则需人工审阅 [rules.json](rules.json) 后提交。前 3 条构成 Duo，Plus 使用全部并加入上述 YouTube 处理。本地运行 `python3 scripts/test_release.py`、`python3 scripts/update.py` 和 `python3 scripts/check.py`，依赖 Python 3.9+、curl 和 jq。本地默认沿用最近验证的脚本，自动升级由 Actions 执行。测试覆盖构造的开屏、正常业务和异常响应样例，实际效果以应用版本及设备为准。

## 数据来源和改动

- [iFansClub Toolkit](https://github.com/akiralereal/ifansclub-toolkit) 的通用与红果模块、[Startup Ads](https://github.com/osuphi/shadowrocket-startup-ads) 的开屏规则，提取域名，筛选并重写部分接口处理。
- [QQ 音乐专项](https://github.com/ddddsj1321918923/QuantumultX-QQMusic-AdBlock) 提供广告主机候选，[GMOogway](https://github.com/GMOogway/shadowrocket-rules) 用于交叉核对。后缀条目只作为同名主机参考。
- [Biliverse](https://github.com/Biliverse/ADBlock) 与 [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script/tree/master/script/startup) 用于核对开屏接口。B 站的响应处理在模块内使用 jq 实现。

整合模块沿用上游 GPL v3 许可，修改包括精确匹配、去重、冲突处理、分版和离线校验。上游项目及各自贡献者保留其权利。详见 [LICENSE](LICENSE)。
