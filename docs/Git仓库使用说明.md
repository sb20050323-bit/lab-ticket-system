# Git 仓库使用说明（代码与每周进展留痕）

## 1. 当前仓库状态

| 项 | 值 |
|---|---|
| 仓库位置 | `F:\实验室工单系统\02-系统-Java\.git`（交付目录内，随项目一起拷贝） |
| 分支 | `master` |
| 提交数 | 23 次（按阶段拆分，见 `docs/每周进展.md` 第二节） |
| 跟踪文件 | 107 个（源码、脚本、SQL、文档、前端源码与打包产物） |
| 仓库体积 | 约 0.7 MB（**未**跟踪 jar / node_modules / .m2repo / .venv，保持轻量） |
| 远端 | GitHub 公开仓库 `https://github.com/sb20050323-bit/lab-ticket-system`（已推送） |
| 提交作者 | `sb20050323-bit <319491398+sb20050323-bit@users.noreply.github.com>` |

## 2. 分支与提交信息规范

**分支**：`master`（主）＋ 需要时开 `feature/xxx`，合并回主分支。

**提交信息格式**（前缀 + 范围 + 摘要，中文）：

| 前缀 | 用在哪 |
|---|---|
| `feat(模块):` | 新增功能，如 `feat(ticket): 增加转派责任段结算` |
| `fix(模块):` | 修复缺陷，如 `fix(startup): 脚本改 GBK + CRLF` |
| `docs:` | 文档、论文、说明 |
| `test:` | 测试脚本与测试记录 |
| `build:` / `chore:` | 构建产物、脚本、配置 |
| `refactor:` | 不改变行为的重构 |

## 3. 远端仓库（已配置完成）

| 项 | 值 |
|---|---|
| 平台 | GitHub（**公开**仓库） |
| 地址 | https://github.com/sb20050323-bit/lab-ticket-system |
| 克隆地址 | https://github.com/sb20050323-bit/lab-ticket-system.git |
| 远端名 | `origin`（本地已配置，**不需要再 `remote add`**） |
| 已推送内容 | `master` 分支 + 5 个阶段标签（`v0.1-skeleton` ~ `v0.5-docs`） |

**日常推送**（本机已授权，直接执行即可）：

```powershell
cd "F:\实验室工单系统\02-系统-Java"
git add -A
git commit -m "feat(weekN): 本周完成内容摘要"
git push origin master
git push origin --tags        # 新建过标签时才需要
```

**换机器 / 换账号时的一次性配置**：

```powershell
git config user.name  "你的姓名"
git config user.email "你的 GitHub 邮箱"
git remote add origin https://github.com/<账号>/<仓库名>.git
git push -u origin master
```

**认证方式**：

- **OAuth（推荐，本机已用这种方式）**：`git push` 由 Git Credential Manager 打开浏览器点一次授权，
  令牌存进 Windows 凭据管理器，之后推送不再询问。
- **私人令牌**：GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic) →
  勾 `repo` → 生成后当作密码使用（不要提交进仓库）。
- **SSH**：`ssh-keygen -t rsa -C "邮箱"` → 公钥贴到 GitHub → `git remote set-url origin git@github.com:<账号>/<仓库名>.git`。

**推送后核对**：

```powershell
git remote -v              # 确认远端地址
git log --oneline -5       # 确认本地历史
git status                 # 应为 clean
```

> 若报 `schannel: AcquireCredentialsHandle failed: SEC_E_NO_CREDENTIALS`，
> 说明当前终端拿不到 Windows 安全凭据（受限/沙箱终端常见），改用
> `git -c http.sslBackend=openssl push origin master` 即可绕过。

## 4. 每周的固定动作（满足"每周进展留痕"）

> **推送节奏：每周只推一次**（2026-12-17 指定）。日常改动只做本地提交，
> 把历史留在本机；到周更时双击仓库根目录的 `每周推送.bat`，一次把本周所有提交推上去。
> 也就是说：**不要每改一次就往 GitHub 推**。


```powershell
cd "F:\实验室工单系统\02-系统-Java"

git pull --rebase origin master          # 1) 先同步
git status                               # 2) 看改动
git add -A
git commit -m "feat(weekN): 本周完成内容摘要"   # 3) 提交（信息见第 2 节规范）
git push origin master                   # 4) 推送

# 5) 同步更新 docs/每周进展.md 的"第三节模板"，与代码一起提交
```

> 建议：每周至少 1 次提交 + 1 次周报更新；答辩前用 `git log --oneline` 与 `docs/每周进展.md` 对照，作为进度证据。

## 5. 离线交付备份（没有网络也能交出完整历史）

```powershell
cd "F:\实验室工单系统\02-系统-Java"
git bundle create ..\仓库备份-lab-ticket-system.bundle --all
# 校验可还原
git clone ..\仓库备份-lab-ticket-system.bundle 还原测试目录
```

U 盘交给老师时，`仓库备份-lab-ticket-system.bundle` 就是**带完整提交历史的单文件仓库**，对方执行
`git clone 仓库备份-xxx.bundle 某目录` 即可还原全部历史。

## 6. 不要提交的东西（`.gitignore` 已配置）

| 类型 | 原因 |
|---|---|
| `target/`、`*.jar` | 构建产物，可由 `build.bat` 重新生成 |
| `frontend/node_modules/` | 依赖目录，体积大，用 `npm install` 还原 |
| `.m2repo/`、`.npm-cache/` | 依赖缓存 |
| `.venv/`（Python 原型） | 虚拟环境 |
| `data/uploads/`、`*.log` | 运行期数据与日志 |

## 7. 常见问题

| 现象 | 处理 |
|---|---|
| `error: remote origin already exists` | `git remote set-url origin <新地址>` |
| `Authentication failed` | 用 Token 代替密码；或改用 SSH；本机走 OAuth 授权即可 |
| `SEC_E_NO_CREDENTIALS` | 加 `-c http.sslBackend=openssl` 重试（见第 3 节末尾） |
| 推送被拒（non-fast-forward） | `git pull --rebase origin master` 后重新 push |
| 中文文件名乱码 | 已加 `.gitattributes`；克隆端执行 `git config core.quotepath false` |
| 误提交了大文件 | `git rm --cached <文件>` 后提交，并把路径加进 `.gitignore` |
