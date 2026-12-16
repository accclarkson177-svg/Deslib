# Deslib — 桌面图书馆

> **把“待读”的 PDF 变成 Windows 桌面上一排立着的木架藏书**。拖入本地 PDF 即自动提取高清封面主色与页数厚度生成立体书脊；鼠标拂过时像翻唱片柜一样 **3D 抽出并翻转出封面**，停留浮现章节目录与阅读状态。

- **在线官网与交互试玩**：https://acxikaly.top/Deslib/
- **最新版本下载**：[Deslib v0.2.1 Windows 便携版 (.zip)](https://github.com/accclarkson177-svg/Deslib/releases/latest/download/Deslib-windows-x64.zip)
- **开源协议**：MIT License

---

## ✨ 核心特性（v0.2.1）

1. **书脊即书，还原实体质感**
   - 自动跳过纯白扉页寻找真封面，提取主色调染成布面书脊；
   - 书脊厚度与页数成正比，书高随纸张比例变化；中文采用宋体竖排、英文与数字自动旋转 90° 混排，辅以上下烫金压线。
2. **唱片柜式 3D 抽书转封面**
   - 基于透视四边形映射（`QTransform.quadToQuad`），鼠标划过时书本抬起并绕折边 80° 翻转露出封面，左右藏书自动顺滑让开；
   - 悬停片刻浮现详情卡片：展示阅读状态、作者、页数、上次打开时间及前 5 条目录。
3. **阅读状态与温和督促**
   - 支持 **待读 / 在读 / 读完** 三态：`在读` 书顶挂出红色丝带书签，`读完` 书脊微褪色并烫印 `✓`；超过三周未打开的待读书顶端会慢慢落上一层微尘。
4. **木架材质、自由伸缩与五维整理**
   - 内置 **胡桃木 / 白橡木 / 玻璃（带实时倒影）** 三种隔板材质，书尾配有铁质书立；
   - 拖动木板右端圆点可自由伸缩书架宽度，藏书多了自动换到下一层；支持左键拖拽排序，或右键按书名、在读优先、加入时间、厚度、颜色一键整理。
5. **纯净便携三件套架构**
   - 发行包解压后仅包含三样文件：
     - `Deslib.exe`：单文件免安装主程序（静止待机 0% CPU 占用，支持系统托盘与开机自启）；
     - `library.json`：纯文本可读的本地映射账本（记录书目元数据、排序、状态与设置；拖入的 PDF 自动复制进同级 `books/` 目录，封面缓存收纳于隐藏的 `.deslib/`）；
     - `Uninstall.exe`：16 KB 原生纯净卸载器（支持“保留 `books/` 藏书仅卸载程序”与“彻底清理”双模式，严格白名单绝不误删目录外或同目录个人文件）。

---

## 🗂️ 项目结构

```text
Deslib/
├── main.py                  # 桌面端入口
├── deslib/                  # PyQt6 + PyMuPDF 核心与自绘 3D 书架包
│   ├── app.py               # 单实例、系统托盘、目录同步与异常日志
│   ├── paths.py             # 便携式路径解析（library.json / books / .deslib）
│   ├── library.py           # 书库 JSON 原子持久化与增删改
│   ├── importer.py          # 后台线程池导入、SHA-1 去重与复制
│   ├── pdfmeta.py           # 智能封面页挑选、封面渲染与目录提取
│   ├── colors.py            # 封面主色提取与布面色度调校
│   └── ui/                  # 自绘 3D 书架、书脊位图缓存、详情卡片与提示条
├── tools/                   # 图标生成、Uninstall.cs 卸载器源码与三件套打包脚本
├── web/                     # Vite + React + Tailwind 像素木构风格宣传官网
└── .github/workflows/       # GitHub Pages 官网自动部署 & Windows Release 自动打包
```

---

## 🚀 本地开发与打包

### 1. 桌面客户端（Python 3.11+）

```powershell
# 安装依赖并启动桌面端（开发模式下数据存放在 ./userdata/）
python -m pip install -r requirements.txt
python main.py

# 一键编译三件套发行包（输出 dist\Deslib-v0.2.1-windows-x64.zip）
.\build.ps1
```

### 2. 宣传官网（Node.js 20+）

```powershell
npm install
npm run dev:web
npm run build:web
```
