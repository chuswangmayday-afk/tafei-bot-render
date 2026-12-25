# 把塔菲 bot 搬到 Render 免费版（不用绑卡）

搬家目的：bot 现在跑在大肥鱼的云机器上，机器闲置时会被回收，消息最多等约 6 分钟才回复。搬到 Render 后 bot 独立运行，配合大肥鱼这边每 8 分钟 ping 一次保活，基本秒回。

全程不用绑卡。需要你做的就是：注册两个免费账号、把代码放上 GitHub、在 Render 填 7 个值、最后点一个链接切换。密钥只填在 Render 后台，**不要发到聊天里，也不要写进 GitHub**。

---

## 第 0 步：先备份（1 分钟）

私聊 @TaFeiYongChu_bot 发 `/backup`，把 bot 发回的状态文件保存到手机文件里。搬家后靠它把记忆、待办、@mizunoyuki 的权限等全部带过去。

## 第 1 步：注册 Upstash（存 bot 记忆，免费）

Render 免费版的硬盘是临时的，重启就清空，所以 bot 的记忆要存在外面。

1. 打开 https://console.upstash.com ，用 GitHub 或邮箱注册（不用绑卡）。
2. Create Database → 类型选 Redis，区域选离你近的（如 Singapore），套餐选 Free。
3. 建好后在数据库页面找到 **REST API** 一栏，记下两个值：
   - `UPSTASH_REDIS_REST_URL`（形如 `https://xxx.upstash.io`）
   - `UPSTASH_REDIS_REST_TOKEN`（用 Standard token，不要用 Read Only 的）

免费额度够不够：免费档每月 50 万次命令、250MB。bot 的状态只有约 6KB，保存做了节流合并（2 秒内的多次保存只写一次），哪怕每天聊 1000 条，一个月也就几万次写入、几百 MB 流量，远用不完。

## 第 2 步：把代码放上 GitHub

Render 免费版从 Git 仓库部署，不能直接上传 zip。

1. 打开 https://github.com/new ，新建仓库，名字随意（如 `tafei-bot`），选 **Private**，不要勾选添加 README。
2. 把这个部署包解压后的**所有文件**（包括 `vendor` 文件夹）上传到仓库。电脑浏览器里拖拽整个文件夹最方便；手机上 GitHub 网页可以逐个上传，但文件较多，建议用电脑，或让大肥鱼帮你推（你建好空仓库后告诉大肥鱼仓库名即可）。
3. 确认仓库根目录能看到 `render.yaml`、`Dockerfile`、`service.py`。

包里没有任何密钥，Private 是双保险。

## 第 3 步：在 Render 部署

1. 打开 https://render.com 注册账号（可用 GitHub 登录，不用绑卡）。
2. Dashboard → **New** → **Blueprint** → 连接你的 GitHub，选中刚才的仓库。Render 会读 `render.yaml`，自动建一个免费 Web Service（Docker、Singapore 区域）。
3. 部署过程中会让你填 7 个环境变量，逐个填好：

   | 变量 | 去哪拿 |
   |---|---|
   | `TELEGRAM_BOT_TOKEN` | Telegram 里找 @BotFather → `/mybots` → 选你的 bot → API Token。建议顺手点 Revoke 生成新 token 再填（旧 token 曾在截图里露过，正好换掉；换了之后旧 bot 立刻失效，所以这一步要在第 4 步切换前不久做，或先填旧的、搬完再换） |
   | `DEEPSEEK_API_KEY` | https://platform.deepseek.com → API Keys，新建一个 |
   | `GLM_API_KEY` | https://open.bigmodel.cn → API Keys，新建一个 |
   | `MIMO_API_KEY` | https://platform.xiaomimimo.com → API Keys，新建一个 |
   | `WEBHOOK_SECRET` | 自己编一串长随机字符（如用密码管理器生成 32 位），记下来，第 4 步要用 |
   | `UPSTASH_REDIS_REST_URL` | 第 1 步记下的 |
   | `UPSTASH_REDIS_REST_TOKEN` | 第 1 步记下的 |

   模型 key 新建而不是复用旧的：这样 Render 和旧 bot 互不影响，搬完确认没问题后，旧 key 可以在各平台删掉。
4. 等部署完成，状态变成 **Live**。点开服务给你的网址（形如 `https://tafei-telegram-bot.onrender.com`），看到 `{"ok": true, ... "state": "upstash"}` 就说明起来了。如果 `state` 显示 `local-file`，说明 Upstash 两个值没填对，回去检查 Environment 页。

这时先**不要**切换，旧 bot 还在正常回复。

## 第 4 步：切换（和大肥鱼配合，约 2 分钟）

顺序很重要，避免两个 bot 同时抢消息：

1. 告诉大肥鱼「Render 部署好了」，大肥鱼会停掉本地 bot 和保活。
2. 大肥鱼确认停好后，在手机浏览器打开（把网址和 secret 换成你的）：
   `https://你的服务.onrender.com/setup-webhook?key=你的WEBHOOK_SECRET`
   看到 `{"ok": true, ...}` 就是切换成功。这个链接带 secret，不要截图外发。
3. 私聊 bot 发 `/start`（让它认你做主人），然后把第 0 步保存的备份文件发给 bot，文件说明（caption）写 `/restore`。看到「已从备份恢复」后，记忆、待办、权限、模型选择就都回来了。
4. 随便聊两句、发个 `/status`、再发个 `/rate usd` 测试。都正常就告诉大肥鱼，搬家完成。

切换期间发的消息 Telegram 会排队，不会丢，bot 上线后会补处理。

## 保活（大肥鱼负责，你不用管）

Render 免费版闲置 15 分钟会休眠，下次消息进来要约 1 分钟唤醒。大肥鱼这边会设一个每 8 分钟 ping 一次健康检查的定时任务，让它不休眠。免费额度 750 小时/月，一个服务全天运行一个月最多 744 小时，刚好够（所以这个 Render 账号不要再开第二个免费服务）。

提醒和群消息自动删除的定时线程在 Render 上照常跑；只要保活 ping 在，提醒不会迟到。

## 如果想搬回来（回滚）

1. 先私聊 bot 发 `/backup` 保存最新状态。
2. 打开 `https://你的服务.onrender.com/delete-webhook?key=你的WEBHOOK_SECRET`。
3. 告诉大肥鱼，大肥鱼重启本地 bot；把备份文件发给 bot 并写 caption `/restore`，状态就同步回来了。
4. Render 上的服务可以暂停或删除，Upstash 数据留着不花钱。

## 已知限制

- **冷启动**：保活 ping 若中断超过 15 分钟，下一条消息要等约 1 分钟唤醒，之后恢复正常。
- **性能**：免费版 0.1 CPU / 512MB，聊天转发足够；图片、语音处理会比现在稍慢一点。
- **/fetch 网页抓取**：Render 上没有 Lightpanda，改用普通抓取，JS 渲染的页面可能抓不全；搜索和其他功能不受影响。
- **本地备份文件**：bot 的每日状态备份存在 Render 临时硬盘上，重启即失；重要记忆靠 Upstash 保存，建议偶尔发 `/backup` 自己存一份。
- **免费政策**：Render/Upstash 免费档可能调整；真变了再搬，代码和状态都能带走。
- 没填 Upstash 时 bot 也能跑，但重启丢全部记忆，日志会警告——不建议。

## 文件说明

- `service.py`：bot 主程序。`python3 service.py webhook` 是 Render 用的 webhook 模式；不带参数是旧的长轮询模式（本地回滚用）。有环境变量就用环境变量，没有就回退本地凭据方式。
- `render.yaml`：Render Blueprint 配置（免费档、Docker、环境变量占位）。
- `Dockerfile`：带 ffmpeg（语音）、poppler（PDF）、中文字体（/q 贴纸），功能不缩水。
- `vendor/`：二维码库 segno，已打包，无需安装。
- `import_state.py`：有电脑时可把 state.json 直接导入 Upstash（凭据走环境变量）；手机用户用 /backup + /restore 即可，不用跑它。
- `test_service.py` / `test_webhook.py`：回归与 webhook 测试，`python3 test_webhook.py` 可自检。
