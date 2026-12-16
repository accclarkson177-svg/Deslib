import React, { useState } from 'react';
import {
  ArrowDownToLine,
  ArrowUpRight,
  Bookmark,
  Cpu,
  FolderOpen,
  Github,
  Layers,
  MousePointerClick,
  Palette,
  Sparkles
} from 'lucide-react';
import { LiveShelfDemo } from './components/LiveShelfDemo';
import {
  PixelBookshelfIcon,
  PixelExeBookIcon,
  PixelJsonScrollIcon,
  PixelLanternIcon,
  PixelUninstallIcon
} from './components/PixelIcons';

const REPO_URL = 'https://github.com/accclarkson177-svg/Deslib';
const RELEASES_URL = 'https://github.com/accclarkson177-svg/Deslib/releases';
const DOWNLOAD_ZIP_URL =
  'https://github.com/accclarkson177-svg/Deslib/releases/latest/download/Deslib-windows-x64.zip';

interface CaptureTab {
  id: string;
  label: string;
  caption: string;
  file: string;
}

const CAPTURES: CaptureTab[] = [
  {
    id: 'walnut',
    label: '胡桃木 · 3D 抽书',
    caption: '鼠标划过任意书脊，书本向上抬起并绕折边 80° 翻转露出真封面，左右邻居平滑让开，上方浮现章节目录卡片。',
    file: 'screenshots/03_full_hover.png'
  },
  {
    id: 'oak',
    label: '白橡木 · 浅色壁纸',
    caption: '清爽浅色壁纸下搭配温润白橡木隔板；1170 页的《建筑模式语言》拥有肉眼可见的厚重书脊与红色在读书签。',
    file: 'screenshots/04_oak_light.png'
  },
  {
    id: 'glass',
    label: '玻璃隔板 · 桌面倒影',
    caption: '偏爱现代通透感？一键切换玻璃材质，书脊与翻转出的封面会在隔板下方投出柔和渐隐的实时倒影。',
    file: 'screenshots/05_glass.png'
  },
  {
    id: 'rows',
    label: '多层隔板 · 导入占位',
    caption: '拖动木板右端即可自由伸缩书架宽度，藏书多了自动换到下一层；后台导入大体积 PDF 时先浮现微光虚线占位书。',
    file: 'screenshots/07_rows_ghost.png'
  },
  {
    id: 'empty',
    label: '初次启动 · 空架引导',
    caption: '首次打开只有一块干净的木质隔板与虚线书影，没有任何常驻横幅噪音，把 PDF 拖上去即刻开张。',
    file: 'screenshots/06_empty.png'
  }
];

interface ChestItem {
  key: 'exe' | 'json' | 'uninstall';
  name: string;
  tag: string;
  size: string;
  summary: string;
  bullets: string[];
}

const CHEST_ITEMS: ChestItem[] = [
  {
    key: 'exe',
    name: 'Deslib.exe',
    tag: '主程序 · 单文件免安装',
    size: '~44 MB',
    summary:
      '内置完整 PyQt6 自绘 3D 渲染引擎与 PyMuPDF 封面解析器，无需安装 Python 或任何运行库，解压双击即可摆上桌面。',
    bullets: [
      '单实例保护 + 系统托盘常驻，按 Win+D 后随时从托盘一键唤回',
      '拖入的 PDF 自动复制进同级 books/ 文件夹，原文件移动或删除也不丢书',
      '渲染好的高清封面与运行日志收纳在隐藏的 .deslib/ 缓存目录，保持目录清爽'
    ]
  },
  {
    key: 'json',
    name: 'library.json',
    tag: '本地映射账本 · 纯文本可读',
    size: 'JSON',
    summary:
      '你的整座书架完全由这一个透明可读的本地 JSON 文件驱动——记录每本书的文件哈希、书名、封面主色、页数比例、目录、阅读状态与窗口位置。',
    bullets: [
      '基于 SHA-1 内容哈希自动去重，同名不同内容的 PDF 自动安全编号不覆盖',
      '连同 books/ 文件夹一起拷进 U 盘或网盘，换台电脑打开整排藏书原样恢复',
      '采用临时文件原子替换写入（tmp + replace），断电或强退也不会损坏书库'
    ]
  },
  {
    key: 'uninstall',
    name: 'Uninstall.exe',
    tag: '纯净卸载器 · 保留藏书可选',
    size: '16 KB',
    summary:
      '使用 Windows 原生编译器构建的 16 KB 轻量卸载工具，零后台残留，告别流氓卸载器。',
    bullets: [
      '贴心双模式：默认“仅卸载程序并保留我的 books/ 书籍文件夹”，也可勾选彻底清理',
      '自动关闭正在运行的书架进程并清理 Windows 开机自启注册表项',
      '严格白名单删除：即便直接解压在桌面上，也绝不会误删目录里的任何个人文件'
    ]
  }
];

const SAMPLE_JSON = `{
  "app": "Deslib",
  "version": 2,
  "settings": {
    "theme": "walnut",
    "stay_on_bottom": true
  },
  "books": [
    {
      "id": "c8b5c3083d08babf",
      "file_name": "深入理解-AI-Agent.pdf",
      "title": "深入理解 AI Agent",
      "pages": 307,
      "color": "#415882",
      "status": "reading"
    }
  ]
}`;

export const App: React.FC = () => {
  const [activeCapture, setActiveCapture] = useState<string>('walnut');
  const [activeSlot, setActiveSlot] = useState<ChestItem['key']>('exe');

  const currentCapture = CAPTURES.find((c) => c.id === activeCapture) ?? CAPTURES[0];
  const currentChest = CHEST_ITEMS.find((c) => c.key === activeSlot) ?? CHEST_ITEMS[0];

  return (
    <div className="mc-study-stage min-h-screen text-[#f6ecd9]">
      {/* Sticky Top Oak-Beam Navigation — Wide & Evenly Distributed */}
      <header className="sticky top-3 z-50 px-3 sm:px-6">
        <div className="mc-spruce-panel mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-2.5 sm:px-7">
          <a href="#" className="flex shrink-0 items-center gap-2.5">
            <PixelBookshelfIcon className="h-7 w-7 shrink-0" />
            <div className="leading-tight">
              <span className="font-pixel text-[15px] font-bold tracking-wide text-[#ffe7b3]">
                DESLIB
              </span>
              <span className="ml-2 text-xs font-bold text-[#d4b68c]">桌面图书馆</span>
            </div>
          </a>

          <nav className="hidden flex-1 items-center justify-evenly text-[13.5px] font-semibold text-[#e6d3b5] md:flex">
            <a href="#studio" className="transition hover:text-[#ffd479]">
              在线试玩
            </a>
            <a href="#captures" className="transition hover:text-[#ffd479]">
              实机画廊
            </a>
            <a href="#features" className="transition hover:text-[#ffd479]">
              藏书细节
            </a>
            <a href="#package" className="transition hover:text-[#ffd479]">
              三件套书箱
            </a>
            <a href="#setup" className="transition hover:text-[#ffd479]">
              上手指南
            </a>
            <a
              href={REPO_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 transition hover:text-[#ffd479]"
            >
              <Github className="h-3.5 w-3.5" />
              GitHub
            </a>
          </nav>

          <a
            href={DOWNLOAD_ZIP_URL}
            className="mc-btn mc-btn-emerald shrink-0 px-4 py-1.5 text-xs sm:text-[13px]"
          >
            <ArrowDownToLine className="h-3.5 w-3.5" />
            下载 v0.2.0
          </a>
        </div>
      </header>

      {/* Hero Section */}
      <section className="mx-auto max-w-4xl px-5 pb-12 pt-10 text-center sm:pt-14">
        {/* Minecraft Advancement Badge */}
        <div className="mc-toast-badge mx-auto mb-6 inline-flex items-center gap-3 px-4 py-2 text-left">
          <PixelLanternIcon className="h-6 w-6 shrink-0" />
          <div className="leading-tight">
            <div className="font-pixel text-[11px] font-bold uppercase tracking-wider text-[#f7c95c]">
              Advancement Made! · 获得成就
            </div>
            <div className="text-xs font-semibold text-[#f5ead6]">
              把散落各处的待读 PDF，摆成桌面上的一排木架藏书
            </div>
          </div>
        </div>

        <h1 className="mx-auto mb-5 max-w-3xl font-serif text-[36px] font-bold leading-[1.18] tracking-tight text-[#fff5e2] drop-shadow-[0_4px_0_#120b06] sm:text-[54px]">
          书脊立在木架上，
          <br />
          划过如翻唱片柜。
        </h1>

        <p className="mx-auto mb-8 max-w-2xl text-[16px] leading-[1.75] text-[#decbb0] sm:text-[18px]">
          <strong className="font-semibold text-[#ffe6b3]">Deslib（桌面图书馆）</strong>{' '}
          是一款常驻 Windows 桌面的开源木质书架组件。把待读的 PDF 拖进来，它会按
          <strong className="font-semibold text-[#fff4de]">封面主色与真实页数厚度</strong>
          生成立体书脊；鼠标拂过时
          <strong className="font-semibold text-[#fff4de]"> 3D 抽出并翻转出封面</strong>
          ，让想看的书天天看得见、随手翻得开。
        </p>

        <div className="flex flex-wrap items-center justify-center gap-4">
          <a
            href={DOWNLOAD_ZIP_URL}
            className="mc-btn mc-btn-emerald px-6 py-3.5 text-[15px]"
          >
            <ArrowDownToLine className="h-4 w-4" />
            下载 Windows 便携版 v0.2.0 (.zip)
          </a>

          <a
            href="#studio"
            className="mc-btn mc-btn-oak px-5 py-3.5 text-[15px]"
          >
            <span>先在网页里拨动书架</span>
            <ArrowUpRight className="h-4 w-4" />
          </a>
        </div>

        <p className="mt-4 text-xs font-medium text-[#b9a080]">
          支持 Windows 10 / 11 (64-bit) · 纯净三件套（Deslib.exe + library.json + Uninstall.exe）· MIT 开源
        </p>
      </section>

      {/* Interactive Live 3D Shelf Studio */}
      <section id="studio" className="px-4 pb-16 sm:px-6">
        <LiveShelfDemo />
      </section>

      {/* Repeating Pixel Bookshelf Divider */}
      <div className="mc-bookshelf-strip" aria-hidden="true" />

      {/* Real Windows Desktop Screenshots Gallery */}
      <section id="captures" className="py-16 sm:py-20">
        <div className="mx-auto max-w-5xl px-5">
          <div className="mb-8 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <p className="font-pixel text-xs font-bold uppercase tracking-widest text-[#f7c95c]">
                Real Desktop Captures
              </p>
              <h2 className="mt-2 font-serif text-3xl font-bold text-[#fff4e0] sm:text-4xl">
                Windows 桌面实机渲染画廊
              </h2>
            </div>
            <p className="max-w-md text-sm text-[#cfb99a]">
              以下均为 PyQt6 桌面客户端在透明无边框模式下的真实画面——精致抗锯齿书脊、烫金压线与木纹隔板。
            </p>
          </div>

          {/* Tab selector */}
          <div className="mb-4 flex flex-wrap gap-2">
            {CAPTURES.map((tab) => {
              const active = tab.id === activeCapture;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveCapture(tab.id)}
                  className={`mc-btn px-3.5 py-2 text-xs sm:text-[13px] ${
                    active ? 'mc-btn-oak font-bold' : 'mc-btn-dark opacity-85'
                  }`}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>

          {/* Framed Screenshot */}
          <div className="mc-oak-panel p-3 sm:p-5">
            <div className="overflow-hidden border-[3px] border-[#1c1209] bg-[#161210]">
              <img
                src={`${import.meta.env.BASE_URL}${currentCapture.file}`}
                alt={currentCapture.label}
                className="mx-auto max-h-[520px] w-full object-contain"
              />
            </div>
            <div className="mc-parchment-card mt-3 flex flex-col justify-between gap-2 px-4 py-3 sm:flex-row sm:items-center">
              <span className="text-sm font-medium leading-relaxed text-[#352314]">
                {currentCapture.caption}
              </span>
              <span className="shrink-0 font-pixel text-[11px] font-bold text-[#7c5329]">
                PyQt6 · 60FPS
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* Core Craft & Reading Motivation Mechanics */}
      <section id="features" className="py-16">
        <div className="mx-auto max-w-5xl px-5">
          <div className="mb-10 max-w-2xl">
            <p className="font-pixel text-xs font-bold uppercase tracking-widest text-[#f7c95c]">
              Crafted For Book Collectors
            </p>
            <h2 className="mt-2 font-serif text-3xl font-bold text-[#fff4e0] sm:text-4xl">
              像真正摆在案头的木头书架一样有生命力
            </h2>
            <p className="mt-3 text-[15px] leading-relaxed text-[#d4be9e]">
              不只是把文件图标排成一排——每一本书的配色、厚度、折边光影乃至落灰程度，都来自这本 PDF 自身。
            </p>
          </div>

          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {[
              {
                icon: <Palette className="h-5 w-5 text-[#7a4b21]" />,
                title: '封面取色 & 真实页数厚度',
                body: '自动跳过纯白扉页寻找真封面，提取主色调染成布面书脊；1100 页巨著与 190 页小书厚薄立现，宋体竖排加英文 90° 混排。'
              },
              {
                icon: <Layers className="h-5 w-5 text-[#7a4b21]" />,
                title: '唱片柜式 3D 抽书转封面',
                body: '自研透视四边形映射（quadToQuad），悬停时书本抬起并转出高清封面，高光随翻转掠过书衣，左右藏书自动顺滑让位。'
              },
              {
                icon: <Bookmark className="h-5 w-5 text-[#a62c2b]" />,
                title: '红丝带书签 & 时光落灰',
                body: '正在读的书顶端露出红色丝带书签，读完后褪色烫印 ✓；超过三周没碰的待读书顶会悄悄落上一层微尘，温和提醒你开卷。'
              },
              {
                icon: <FolderOpen className="h-5 w-5 text-[#7a4b21]" />,
                title: '自由伸缩宽度 & 自动分层',
                body: '捏住木板右端圆点即可调整书架宽窄，书放满了自动换到下一层胡桃木、白橡木或玻璃隔板，末尾配有铁质书立。'
              },
              {
                icon: <MousePointerClick className="h-5 w-5 text-[#7a4b21]" />,
                title: '双击防误触 & 五维整理',
                body: '双击调用系统默认 PDF 阅读器打开并自动标为“在读”；支持左键拖拽排位、按颜色渐变/厚度/书名整理，移出书架 5 秒内可一键撤销。'
              },
              {
                icon: <Cpu className="h-5 w-5 text-[#2f6e3b]" />,
                title: '静止 0% CPU · 桌面底层常驻',
                body: '书脊与封面位图多级缓存，动画静止后计时器自动停止，日常待机零资源占用；后台线程池并发导入大书不卡界面。'
              }
            ].map((item) => (
              <div key={item.title} className="mc-parchment-card flex flex-col p-5">
                <div className="mb-3 flex h-10 w-10 items-center justify-center border-2 border-[#593a1e] bg-[#e6d3b1]">
                  {item.icon}
                </div>
                <h3 className="mb-2 font-serif text-lg font-bold text-[#26180c]">{item.title}</h3>
                <p className="text-[13.5px] leading-relaxed text-[#4a3520]">{item.body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <div className="mc-bookshelf-strip" aria-hidden="true" />

      {/* 3-File Portable Chest Architecture (#package) */}
      <section id="package" className="py-16 sm:py-20">
        <div className="mx-auto max-w-5xl px-5">
          <div className="mb-8 max-w-2xl">
            <p className="font-pixel text-xs font-bold uppercase tracking-widest text-[#f7c95c]">
              Portable Wooden Chest · 便携三件套
            </p>
            <h2 className="mt-2 font-serif text-3xl font-bold text-[#fff4e0] sm:text-4xl">
              打开压缩包，干干净净只有三样东西
            </h2>
            <p className="mt-3 text-[15px] leading-relaxed text-[#d4be9e]">
              不往系统盘乱塞碎片，也不绑定云端账号。点击下方木箱槽位查看每一件的职责：
            </p>
          </div>

          <div className="mc-oak-panel p-4 sm:p-6">
            <div className="mb-3 flex items-center justify-between">
              <span className="font-pixel text-xs font-bold text-[#2b1a0c]">
                📦 Deslib-v0.2.0-windows-x64.zip
              </span>
              <span className="text-xs font-bold text-[#3d2612]">点击槽位查看详情</span>
            </div>

            {/* 3 Minecraft Chest Inventory Slots */}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              {CHEST_ITEMS.map((item) => {
                const selected = item.key === activeSlot;
                return (
                  <button
                    key={item.key}
                    type="button"
                    onClick={() => setActiveSlot(item.key)}
                    className={`flex items-center gap-3.5 p-3.5 text-left transition ${
                      selected ? 'mc-slot-active' : 'mc-slot hover:brightness-105'
                    }`}
                  >
                    <div className="flex h-12 w-12 shrink-0 items-center justify-center border-2 border-[#2a1a0d] bg-[#3b2716]">
                      {item.key === 'exe' && <PixelExeBookIcon />}
                      {item.key === 'json' && <PixelJsonScrollIcon />}
                      {item.key === 'uninstall' && <PixelUninstallIcon />}
                    </div>
                    <div className="min-w-0">
                      <div className="truncate font-pixel text-sm font-bold text-[#fff6e3]">
                        {item.name}
                      </div>
                      <div className="mt-0.5 truncate text-xs text-[#ecd6b2]">{item.tag}</div>
                    </div>
                  </button>
                );
              })}
            </div>

            {/* Selected Slot Inspector */}
            <div className="mt-4 grid gap-4 lg:grid-cols-5">
              <div className="mc-parchment-card p-5 lg:col-span-3">
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <span className="font-pixel text-base font-bold text-[#2b1b0e]">
                    {currentChest.name}
                  </span>
                  <span className="border border-[#7c562e] bg-[#e5d2af] px-2.5 py-0.5 font-pixel text-[11px] font-bold text-[#4a3118]">
                    {currentChest.size}
                  </span>
                </div>
                <p className="mb-3.5 text-sm leading-relaxed text-[#3d2a18]">
                  {currentChest.summary}
                </p>
                <ul className="space-y-2 text-[13px] text-[#4b3520]">
                  {currentChest.bullets.map((b) => (
                    <li key={b} className="flex items-start gap-2">
                      <span className="mt-1.5 inline-block h-1.5 w-1.5 shrink-0 bg-[#8c4327]" />
                      <span>{b}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Live JSON mapping preview */}
              <div className="mc-spruce-panel flex flex-col justify-between p-4 lg:col-span-2">
                <div className="mb-2 flex items-center justify-between text-xs text-[#d6be9c]">
                  <span className="font-pixel font-bold text-[#f7c95c]">library.json 示例</span>
                  <span>同级 books/ 自动存书</span>
                </div>
                <pre className="overflow-x-auto rounded border border-black/40 bg-[#17100b] p-3 font-mono text-[11.5px] leading-relaxed text-[#e9dcc4]">
                  {SAMPLE_JSON}
                </pre>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3-Step Quick Start (#setup) */}
      <section id="setup" className="pb-20 pt-8">
        <div className="mx-auto max-w-5xl px-5">
          <div className="mc-spruce-panel p-6 sm:p-9">
            <div className="mb-8 text-center">
              <p className="font-pixel text-xs font-bold uppercase tracking-widest text-[#f7c95c]">
                30 Seconds Setup
              </p>
              <h2 className="mt-2 font-serif text-2xl font-bold text-[#fff4e0] sm:text-3xl">
                三步把书架摆上桌面
              </h2>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              {[
                {
                  step: 'STEP 01',
                  title: '下载并解压三件套',
                  desc: '下载 Deslib-windows-x64.zip，解压到你喜欢的任意文件夹（例如 D:\\Deslib）。'
                },
                {
                  step: 'STEP 02',
                  title: '双击运行 Deslib.exe',
                  desc: '桌面上会出现一块干净的胡桃木书架；右键可随时开启“开机自动启动”或更换木质。'
                },
                {
                  step: 'STEP 03',
                  title: '拖入待读的 PDF',
                  desc: '把任意一本或多本 PDF 拖到木架上，它们会自动复制进同级 books/ 并立起专属书脊。'
                }
              ].map((s) => (
                <div key={s.step} className="mc-parchment-card p-5">
                  <div className="font-pixel text-xs font-bold text-[#8c4327]">{s.step}</div>
                  <div className="mt-1.5 font-serif text-lg font-bold text-[#26180c]">{s.title}</div>
                  <p className="mt-2 text-[13.5px] leading-relaxed text-[#4a3520]">{s.desc}</p>
                </div>
              ))}
            </div>

            <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
              <a
                href={DOWNLOAD_ZIP_URL}
                className="mc-btn mc-btn-emerald px-7 py-3.5 text-[15px]"
              >
                <ArrowDownToLine className="h-4 w-4" />
                立即下载 Deslib v0.2.0 (.zip)
              </a>
              <a
                href={RELEASES_URL}
                target="_blank"
                rel="noreferrer"
                className="mc-btn mc-btn-dark px-5 py-3.5 text-sm"
              >
                <Sparkles className="h-4 w-4 text-[#f7c95c]" />
                查看 GitHub Releases 历史版本
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t-[3px] border-[#110b06] bg-[#140d09] py-8 text-xs text-[#a99274]">
        <div className="mx-auto flex max-w-5xl flex-col items-center justify-between gap-4 px-5 sm:flex-row">
          <div className="flex items-center gap-2.5">
            <PixelBookshelfIcon className="h-5 w-5" />
            <span>
              <strong className="text-[#ebd7b9]">Deslib · 桌面图书馆</strong> — MIT License · 献给每一本值得被读完的电子书
            </span>
          </div>
          <div className="flex items-center gap-5">
            <a href={REPO_URL} target="_blank" rel="noreferrer" className="hover:text-[#ffd479]">
              GitHub 源码
            </a>
            <a href={RELEASES_URL} target="_blank" rel="noreferrer" className="hover:text-[#ffd479]">
              Releases 下载
            </a>
            <a href="#" className="hover:text-[#ffd479]">
              返回顶部 ↑
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
};
