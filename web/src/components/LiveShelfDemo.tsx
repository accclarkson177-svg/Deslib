import React, { useState } from 'react';
import { BookOpen, Layers, Plus, Sparkles } from 'lucide-react';

type BookStatus = 'to_read' | 'reading' | 'done';
type ShelfMaterial = 'walnut' | 'oak' | 'glass';
type WallpaperKind = 'dark' | 'warm' | 'light';

interface DemoBook {
  id: string;
  title: string;
  subtitle: string;
  author: string;
  pages: number;
  color: string;
  coverBg: string;
  coverAccent: string;
  status: BookStatus;
  lastRead: string;
  dust?: boolean;
  toc: Array<{ title: string; page: number; indent?: boolean }>;
}

const INITIAL_BOOKS: DemoBook[] = [
  {
    id: 'b1',
    title: '建筑模式语言',
    subtitle: '城镇 · 建筑 · 构造',
    author: 'C. Alexander',
    pages: 1170,
    color: '#c68a2c',
    coverBg: 'linear-gradient(155deg, #efe4cc 0%, #dcc59b 100%)',
    coverAccent: '#7a2b2b',
    status: 'reading',
    lastRead: '昨天读过',
    toc: [
      { title: '使用本书导言', page: 12 },
      { title: '第一部分：城镇与社区', page: 74 },
      { title: '第二部分：建筑群落', page: 290 },
      { title: '第三部分：细部构造', page: 690 }
    ]
  },
  {
    id: 'b2',
    title: '深入理解 AI Agent',
    subtitle: '设计原理与工程实践',
    author: '李博杰',
    pages: 307,
    color: '#2b4772',
    coverBg: 'linear-gradient(160deg, #f8fafc 0%, #e4ecf7 100%)',
    coverAccent: '#1f3b68',
    status: 'to_read',
    lastRead: '还没打开过',
    toc: [
      { title: '第一章 什么是 Agent', page: 1 },
      { title: '第二章 工具调用协议', page: 35 },
      { title: '2.1 函数调用与沙箱', page: 37, indent: true },
      { title: '第三章 记忆与长程规划', page: 80 }
    ]
  },
  {
    id: 'b3',
    title: '理解深度学习',
    subtitle: 'Understanding Deep Learning',
    author: 'Simon J.D. Prince',
    pages: 540,
    color: '#3c526e',
    coverBg: 'linear-gradient(160deg, #eef2f6 0%, #d7e0ea 100%)',
    coverAccent: '#26384f',
    status: 'to_read',
    lastRead: '60 天前放入 · 已落微尘',
    dust: true,
    toc: [
      { title: '1 引言与监督学习', page: 1 },
      { title: '2 浅层与深层神经网络', page: 25 },
      { title: '3 损失函数与梯度下降', page: 68 },
      { title: '4 Transformer 架构', page: 214 }
    ]
  },
  {
    id: 'b4',
    title: '算法图解',
    subtitle: '像小说一样有趣的算法入门',
    author: 'Aditya Bhargava',
    pages: 197,
    color: '#8f7d65',
    coverBg: 'linear-gradient(160deg, #f5f2eb 0%, #ded6c6 100%)',
    coverAccent: '#b8372e',
    status: 'done',
    lastRead: '20 天前读完',
    toc: [
      { title: '第 1 章 二分查找与大 O', page: 1 },
      { title: '第 2 章 选择排序与链表', page: 21 },
      { title: '第 3 章 递归与调用栈', page: 39 }
    ]
  },
  {
    id: 'b5',
    title: '被讨厌的勇气',
    subtitle: '阿德勒心理学哲学课',
    author: '岸见一郎 · 古贺史健',
    pages: 267,
    color: '#1f6aa5',
    coverBg: 'linear-gradient(160deg, #1d5d96 0%, #153e68 100%)',
    coverAccent: '#f8fafc',
    status: 'to_read',
    lastRead: '还没打开过',
    toc: [
      { title: '第一夜 我们的不幸是谁的错', page: 1 },
      { title: '第二夜 一切烦恼来自人际关系', page: 53 },
      { title: '第三夜 让干涉你生活的人见鬼去', page: 105 }
    ]
  },
  {
    id: 'b6',
    title: '百年孤独',
    subtitle: 'Cien años de soledad',
    author: '加西亚·马尔克斯',
    pages: 360,
    color: '#25527a',
    coverBg: 'linear-gradient(160deg, #1d3f5e 0%, #12283d 100%)',
    coverAccent: '#f2d085',
    status: 'reading',
    lastRead: '3 天前读过',
    toc: [
      { title: '马孔多的创世与冰块', page: 1 },
      { title: '奥雷里亚诺上校的战争', page: 98 },
      { title: '羊皮卷的最后一行预言', page: 312 }
    ]
  },
  {
    id: 'b7',
    title: '三体',
    subtitle: '地球往事三部曲 · 壹',
    author: '刘慈欣',
    pages: 302,
    color: '#5b3c6b',
    coverBg: 'linear-gradient(160deg, #3c264a 0%, #1f1329 100%)',
    coverAccent: '#e8b974',
    status: 'to_read',
    lastRead: '还没打开过',
    toc: [
      { title: '科学边界与射手农场主', page: 1 },
      { title: '红岸基地的落日回响', page: 76 },
      { title: '三体游戏：三日凌空', page: 158 }
    ]
  },
  {
    id: 'b8',
    title: 'SICP',
    subtitle: '计算机程序的构造和解释',
    author: 'Abelson & Sussman',
    pages: 650,
    color: '#9c4c33',
    coverBg: 'linear-gradient(160deg, #7d3622 0%, #522012 100%)',
    coverAccent: '#f5deb3',
    status: 'to_read',
    lastRead: '还没打开过',
    toc: [
      { title: '1 构造过程抽象', page: 1 },
      { title: '2 构造数据抽象', page: 79 },
      { title: '3 模块化、对象和状态', page: 217 },
      { title: '4 元语言抽象求值器', page: 359 }
    ]
  }
];

const EXTRA_POOL: Array<Omit<DemoBook, 'id'>> = [
  {
    title: '设计数据密集型应用',
    subtitle: 'DDIA · 分布式系统基石',
    author: 'Martin Kleppmann',
    pages: 616,
    color: '#7a2f34',
    coverBg: 'linear-gradient(160deg, #6e2329 0%, #451418 100%)',
    coverAccent: '#f7e4c1',
    status: 'to_read',
    lastRead: '刚刚放入书架',
    toc: [
      { title: '第一部分 数据系统基础', page: 3 },
      { title: '第二部分 分布式数据复制与分区', page: 151 },
      { title: '第三部分 批处理与流处理', page: 389 }
    ]
  },
  {
    title: '人类简史',
    subtitle: '从动物到上帝',
    author: '尤瓦尔·赫拉利',
    pages: 440,
    color: '#9c834f',
    coverBg: 'linear-gradient(160deg, #efe5ce 0%, #d6c39c 100%)',
    coverAccent: '#523c1e',
    status: 'to_read',
    lastRead: '刚刚放入书架',
    toc: [
      { title: '第一部分 认知革命', page: 3 },
      { title: '第二部分 农业革命', page: 79 },
      { title: '第三部分 人类的融合统一', page: 163 }
    ]
  },
  {
    title: '代码整洁之道',
    subtitle: 'Clean Code',
    author: 'Robert C. Martin',
    pages: 388,
    color: '#2e5d4d',
    coverBg: 'linear-gradient(160deg, #275244 0%, #17332a 100%)',
    coverAccent: '#dcf5ec',
    status: 'to_read',
    lastRead: '刚刚放入书架',
    toc: [
      { title: '第 1 章 整洁代码与有意义的命名', page: 1 },
      { title: '第 2 章 函数与注释边界', page: 31 },
      { title: '第 3 章 单元测试与并发重构', page: 121 }
    ]
  }
];

const STATUS_META: Record<BookStatus, { label: string; bg: string; text: string }> = {
  to_read: { label: '待读', bg: 'rgba(148, 163, 184, 0.22)', text: '#cbd5e1' },
  reading: { label: '在读', bg: 'rgba(220, 76, 68, 0.25)', text: '#fca5a5' },
  done: { label: '读完', bg: 'rgba(110, 178, 118, 0.24)', text: '#86efac' }
};

function spineWidth(pages: number): number {
  return Math.round(Math.min(54, Math.max(26, 17 + pages * 0.036)));
}

function spineHeight(pages: number, index: number): number {
  const wave = ((index * 17) % 5 - 2) * 4;
  return Math.round(Math.min(188, Math.max(152, 166 + (pages > 600 ? 14 : 0) + wave)));
}

export const LiveShelfDemo: React.FC = () => {
  const [books, setBooks] = useState<DemoBook[]>(INITIAL_BOOKS);
  const [hoveredId, setHoveredId] = useState<string>('b2');
  const [material, setMaterial] = useState<ShelfMaterial>('walnut');
  const [wallpaper, setWallpaper] = useState<WallpaperKind>('dark');
  const [ghostTitle, setGhostTitle] = useState<string | null>(null);
  const [poolIndex, setPoolIndex] = useState(0);
  const [dragOver, setDragOver] = useState(false);
  const [twoRows, setTwoRows] = useState(false);

  const activeBook = books.find((b) => b.id === hoveredId) ?? null;

  const cycleStatus = (id: string) => {
    const nextMap: Record<BookStatus, BookStatus> = {
      to_read: 'reading',
      reading: 'done',
      done: 'to_read'
    };
    setBooks((prev) =>
      prev.map((b) =>
        b.id === id
          ? {
              ...b,
              status: nextMap[b.status],
              dust: false,
              lastRead: nextMap[b.status] === 'reading' ? '刚刚打开（双击切换）' : b.lastRead
            }
          : b
      )
    );
  };

  const simulateImport = (customTitle?: string, customPages?: number) => {
    if (ghostTitle) return;
    const template = EXTRA_POOL[poolIndex % EXTRA_POOL.length];
    const title = customTitle || template.title;
    setGhostTitle(title);
    setPoolIndex((n) => n + 1);

    window.setTimeout(() => {
      const id = `new-${Date.now()}`;
      const newBook: DemoBook = {
        ...template,
        id,
        title,
        pages: customPages ?? template.pages
      };
      setBooks((prev) => [...prev.slice(-11), newBook]);
      setGhostTitle(null);
      setHoveredId(id);
    }, 680);
  };

  const maxPerRow = twoRows ? 5 : 8;
  const rows: DemoBook[][] = [];
  for (let i = 0; i < books.length; i += maxPerRow) {
    rows.push(books.slice(i, i + maxPerRow));
  }
  if (rows.length === 0) rows.push([]);

  const sortByStatus = () => {
    const rank: Record<BookStatus, number> = { reading: 0, to_read: 1, done: 2 };
    setBooks((prev) => [...prev].sort((a, b) => rank[a.status] - rank[b.status]));
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragOver(false);
    const files = Array.from(e.dataTransfer.files).filter((f) => f.name.toLowerCase().endsWith('.pdf'));
    if (files.length > 0) {
      const f = files[0];
      const stem = f.name.replace(/\.pdf$/i, '').slice(0, 18);
      const estPages = Math.max(80, Math.min(960, Math.round(f.size / 32000)));
      simulateImport(stem, estPages);
    } else {
      simulateImport();
    }
  };

  const wallpaperStyles: Record<WallpaperKind, string> = {
    dark: 'radial-gradient(ellipse 70% 60% at 20% 15%, rgba(79, 114, 184, 0.28), transparent 65%), linear-gradient(135deg, #162136 0%, #241c38 55%, #371e35 100%)',
    warm: 'radial-gradient(ellipse 75% 65% at 78% 18%, rgba(255, 224, 168, 0.45) 0%, transparent 62%), linear-gradient(148deg, #482b3f 0%, #8b4749 40%, #d37e58 76%, #f0be86 100%)',
    light: 'radial-gradient(ellipse 70% 60% at 80% 20%, rgba(255, 245, 232, 0.7), transparent 65%), linear-gradient(135deg, #d7e4f0 0%, #eae2dc 55%, #f3dfd0 100%)'
  };

  const boardStyles: Record<
    ShelfMaterial,
    { top: string; front: string; edge: string; brackets: boolean; reflect: boolean }
  > = {
    walnut: {
      top: 'linear-gradient(180deg, #5e3c24 0%, #845838 100%)',
      front: 'linear-gradient(180deg, #6b4328 0%, #3d2415 100%)',
      edge: 'rgba(255, 222, 184, 0.45)',
      brackets: true,
      reflect: false
    },
    oak: {
      top: 'linear-gradient(180deg, #c4a276 0%, #e2c69c 100%)',
      front: 'linear-gradient(180deg, #cea97d 0%, #9f7b53 100%)',
      edge: 'rgba(255, 248, 232, 0.72)',
      brackets: true,
      reflect: false
    },
    glass: {
      top: 'linear-gradient(180deg, rgba(210,228,236,0.22) 0%, rgba(238,247,252,0.45) 100%)',
      front: 'linear-gradient(180deg, rgba(224,240,248,0.38) 0%, rgba(150,182,198,0.18) 100%)',
      edge: 'rgba(255, 255, 255, 0.86)',
      brackets: false,
      reflect: true
    }
  };

  const currentBoard = boardStyles[material];

  return (
    <div className="mc-oak-panel mx-auto max-w-5xl p-3 sm:p-5">
      {/* Top Wooden Control Bar */}
      <div className="mc-spruce-panel mb-3 flex flex-wrap items-center justify-between gap-2.5 px-3.5 py-2.5 text-xs sm:text-[13px]">
        <div className="flex items-center gap-2">
          <span className="inline-block h-2.5 w-2.5 bg-[#6cc349] shadow-[0_0_0_2px_#1a1008]" />
          <span className="font-bold tracking-wide text-[#fbead0]">
            在线交互书架 · 移动鼠标抽书看封面 / 双击切换“在读”书签
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {/* Material selector */}
          {(['walnut', 'oak', 'glass'] as ShelfMaterial[]).map((key) => {
            const labels: Record<ShelfMaterial, string> = {
              walnut: '胡桃木',
              oak: '白橡木',
              glass: '玻璃倒影'
            };
            const active = material === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => setMaterial(key)}
                className={`px-2.5 py-1 text-xs font-bold transition ${
                  active
                    ? 'border-2 border-[#f7c95c] bg-[#855e33] text-[#fff8e7]'
                    : 'border-2 border-[#1d120a] bg-[#2c1d12] text-[#cbb698] hover:text-white'
                }`}
              >
                {labels[key]}
              </button>
            );
          })}

          <span className="mx-1 hidden text-[#6f5239] sm:inline">|</span>

          {/* Wallpaper selector */}
          {(['dark', 'warm', 'light'] as WallpaperKind[]).map((kind) => {
            const labels: Record<WallpaperKind, string> = {
              dark: '夜色壁纸',
              warm: '暖色桌面',
              light: '浅色壁纸'
            };
            return (
              <button
                key={kind}
                type="button"
                onClick={() => setWallpaper(kind)}
                className={`hidden px-2 py-1 text-xs font-semibold sm:inline-block ${
                  wallpaper === kind
                    ? 'border-2 border-[#d4ad73] bg-[#5a3e28] text-[#fff6e5]'
                    : 'border-2 border-[#1d120a] bg-[#271910] text-[#b9a386] hover:text-white'
                }`}
              >
                {labels[kind]}
              </button>
            );
          })}

          <button
            type="button"
            onClick={() => setTwoRows((v) => !v)}
            className={`px-2.5 py-1 text-xs font-bold transition ${
              twoRows
                ? 'border-2 border-[#f7c95c] bg-[#855e33] text-[#fff8e7]'
                : 'border-2 border-[#1d120a] bg-[#2c1d12] text-[#cbb698] hover:text-white'
            }`}
          >
            <span className="inline-flex items-center gap-1">
              <Layers className="h-3.5 w-3.5" />
              {twoRows ? '双层书架' : '单层书架'}
            </span>
          </button>

          <button
            type="button"
            onClick={() => simulateImport()}
            className="mc-btn mc-btn-emerald px-2.5 py-1 text-xs"
          >
            <Plus className="h-3.5 w-3.5" />
            模拟拖入 PDF
          </button>

          <button
            type="button"
            onClick={sortByStatus}
            className="mc-btn mc-btn-dark px-2.5 py-1 text-xs"
          >
            <Sparkles className="h-3.5 w-3.5 text-[#f7c95c]" />
            在读优先
          </button>
        </div>
      </div>

      {/* Simulated Windows Desktop Stage */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        style={{ background: wallpaperStyles[wallpaper] }}
        className="relative flex min-h-[430px] flex-col items-center justify-end overflow-hidden border-[3px] border-[#1b1109] px-4 pb-12 pt-10 shadow-inner transition-all duration-300 sm:min-h-[450px]"
      >
        {/* Drag-and-drop overlay */}
        {dragOver && (
          <div className="pointer-events-none absolute inset-4 z-30 flex items-center justify-center rounded-xl border-2 border-dashed border-[#ffe8b3] bg-[#1e1812]/70">
            <div className="rounded-full border border-white/20 bg-[#181614]/95 px-6 py-2.5 text-sm font-bold text-[#f9efe0]">
              松手，放上桌面书架
            </div>
          </div>
        )}

        {/* Floating Deslib InfoCard (matches deslib/ui/info_card.py) */}
        <div className="mb-5 min-h-[168px] w-full max-w-[290px]">
          {activeBook ? (
            <div className="rounded-[14px] border border-white/15 bg-[#1e1c1a]/95 p-4 text-left text-[#f8f3ea] shadow-[0_16px_34px_rgba(0,0,0,0.48)] transition-all duration-200">
              <div className="mb-1.5 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <span
                    className="inline-block h-4 w-1 rounded-full"
                    style={{ backgroundColor: activeBook.color }}
                  />
                  <button
                    type="button"
                    onClick={() => cycleStatus(activeBook.id)}
                    style={{
                      backgroundColor: STATUS_META[activeBook.status].bg,
                      color: STATUS_META[activeBook.status].text
                    }}
                    className="rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition hover:brightness-110"
                    title="点击切换阅读状态"
                  >
                    {STATUS_META[activeBook.status].label}
                  </button>
                </div>
                <span className="text-[11px] text-[#f8f3ea]/45">点击标签切换状态</span>
              </div>

              <div className="text-[15px] font-bold leading-snug text-[#faf5ec]">{activeBook.title}</div>
              <div className="mt-0.5 text-xs text-[#f8f3ea]/60">
                {activeBook.author} · {activeBook.pages} 页 · {activeBook.lastRead}
              </div>

              <div className="my-2.5 h-px bg-white/10" />
              <div className="space-y-1 text-xs">
                {activeBook.toc.slice(0, 3).map((row) => (
                  <div
                    key={row.title}
                    className={`flex items-center justify-between gap-2 ${
                      row.indent ? 'pl-3 text-[#f8f3ea]/60' : 'text-[#f8f3ea]/85'
                    }`}
                  >
                    <span className="truncate">{row.title}</span>
                    <span className="shrink-0 tabular-nums text-[#f8f3ea]/40">{row.page}</span>
                  </div>
                ))}
              </div>

              <div className="mt-2.5 border-t border-white/10 pt-1.5 text-[11px] text-[#f8f3ea]/45">
                双击书本切换状态 · 悬停自动抽出封面 · 支持拖入本地 PDF 试玩
              </div>
            </div>
          ) : (
            <div className="flex h-[168px] items-center justify-center">
              <span
                className={`rounded-full px-4 py-1.5 text-xs font-medium ${
                  wallpaper === 'light'
                    ? 'bg-black/10 text-slate-700'
                    : 'bg-black/30 text-[#f5ead6]/75'
                }`}
              >
                把鼠标移到下方任意书脊上，抽出封面查看目录
              </span>
            </div>
          )}
        </div>

        {/* 3D Bookshelf Rows (auto-wraps onto multiple boards) */}
        <div
          className="relative flex flex-col items-center gap-12"
          onMouseLeave={() => setHoveredId('')}
        >
          {rows.map((rowBooks, rowIdx) => {
            const isLastRow = rowIdx === rows.length - 1;
            return (
              <div key={`row-${rowIdx}`} className="relative flex flex-col items-center">
                <div className="flex items-end gap-[3px] px-7">
                  {rowBooks.map((book, idx) => {
                    const globalIdx = rowIdx * maxPerRow + idx;
                    const pulled = hoveredId === book.id;
                    const sw = spineWidth(book.pages);
                    const sh = spineHeight(book.pages, globalIdx);
                    const coverW = Math.round(sh * 0.72);
                    const slotW = pulled ? coverW + 14 : sw;
                    const isDarkCover =
                      book.id === 'b5' ||
                      book.id === 'b6' ||
                      book.id === 'b7' ||
                      book.id === 'b8' ||
                      book.id.startsWith('new');

                    return (
                      <div
                        key={book.id}
                        onMouseEnter={() => setHoveredId(book.id)}
                        onClick={() => setHoveredId(book.id)}
                        onDoubleClick={() => cycleStatus(book.id)}
                        style={{
                          width: `${slotW}px`,
                          height: `${sh}px`,
                          transition: 'width 260ms cubic-bezier(0.22, 1, 0.36, 1)'
                        }}
                        className="group relative shrink-0 cursor-pointer select-none"
                      >
                        {/* Red silk bookmark ribbon for 'reading' books */}
                        {book.status === 'reading' && (
                          <div
                            style={{
                              transform: pulled ? 'translateY(-12px)' : 'translateY(0)'
                            }}
                            className="pointer-events-none absolute -top-3.5 left-3 z-20 h-4 w-2 bg-gradient-to-r from-[#8f1f26] via-[#d93842] to-[#7a181e] transition-transform duration-300 [clip-path:polygon(0_0,50%_26%,100%_0,100%_100%,0_100%)]"
                          />
                        )}

                        {!pulled ? (
                          /* Resting Physical Cloth Spine */
                          <div
                            style={{
                              width: `${sw}px`,
                              height: `${sh}px`,
                              background: `linear-gradient(90deg, rgba(0,0,0,0.42) 0%, rgba(0,0,0,0.12) 10%, rgba(255,255,255,0.14) 30%, rgba(0,0,0,0) 56%, rgba(0,0,0,0.22) 88%, rgba(0,0,0,0.48) 100%), ${book.color}`,
                              opacity: book.status === 'done' ? 0.76 : 1
                            }}
                            className="relative flex flex-col items-center justify-between overflow-hidden rounded-[2.5px] border border-black/45 py-2.5 shadow-[0_3px_6px_rgba(0,0,0,0.35)] transition-transform duration-200"
                          >
                            {/* Top dust overlay for long-untouched books */}
                            {book.dust && (
                              <div className="pointer-events-none absolute inset-x-0 top-0 h-7 bg-gradient-to-b from-[#e8e1d3]/50 to-transparent" />
                            )}

                            {/* Foil top double bands */}
                            <div className="w-[76%] space-y-[2px]">
                              <div className="h-px bg-[#ebd09a]/75" />
                              <div className="h-px bg-[#ebd09a]/55" />
                            </div>

                            {/* Vertical Spine Title */}
                            <div
                              style={{ writingMode: 'vertical-rl' }}
                              className="my-1 max-h-[118px] overflow-hidden whitespace-nowrap text-ellipsis font-serif text-[11.5px] font-semibold tracking-[0.04em] text-[#f5e7c6] drop-shadow-[0_1px_1px_rgba(0,0,0,0.65)]"
                            >
                              {book.title}
                            </div>

                            {/* Bottom ornament or Done checkmark */}
                            <div className="flex w-full flex-col items-center gap-1.5">
                              {book.status === 'done' ? (
                                <span className="text-[10px] font-bold text-[#ebd09a]">✓</span>
                              ) : (
                                <span className="h-1.5 w-1.5 rotate-45 bg-[#e0bd79]/85" />
                              )}
                              <div className="w-[76%] space-y-[2px]">
                                <div className="h-px bg-[#ebd09a]/55" />
                                <div className="h-px bg-[#ebd09a]/75" />
                              </div>
                            </div>
                          </div>
                        ) : (
                          /* Pulled-Out 3D Turned Book (foreshortened spine + front cover facing user) */
                          <div
                            style={{ height: `${sh}px` }}
                            className="flex -translate-y-3 items-stretch drop-shadow-[0_14px_18px_rgba(0,0,0,0.48)] transition-all duration-300"
                          >
                            {/* Foreshortened angled spine */}
                            <div
                              style={{
                                width: '12px',
                                background: `linear-gradient(90deg, rgba(0,0,0,0.58), rgba(0,0,0,0.22)), ${book.color}`
                              }}
                              className="shrink-0 rounded-l-[2px] border-y border-l border-black/50 [transform:skewY(5deg)]"
                            />
                            {/* Front Cover */}
                            <div
                              style={{
                                width: `${coverW}px`,
                                background: book.coverBg
                              }}
                              className="relative flex flex-col justify-between overflow-hidden rounded-r-[3px] border border-black/35 p-3 text-left"
                            >
                              {/* Hinge crease & glossy sweep */}
                              <div className="pointer-events-none absolute inset-y-0 left-0 w-2.5 bg-gradient-to-r from-black/30 via-white/15 to-transparent" />
                              <div
                                style={{ backgroundColor: book.coverAccent }}
                                className="h-1 w-9 rounded-full opacity-80"
                              />
                              <div>
                                <div
                                  style={{ color: isDarkCover ? '#fff9ed' : '#1e2430' }}
                                  className="font-serif text-[13px] font-bold leading-snug"
                                >
                                  {book.title}
                                </div>
                                <div
                                  style={{
                                    color: isDarkCover ? 'rgba(255,248,235,0.72)' : 'rgba(30,36,48,0.65)'
                                  }}
                                  className="mt-1 text-[10px] leading-tight"
                                >
                                  {book.subtitle}
                                </div>
                              </div>
                              <div className="flex items-center justify-between">
                                <span
                                  style={{
                                    color: isDarkCover ? 'rgba(255,248,235,0.65)' : 'rgba(30,36,48,0.58)'
                                  }}
                                  className="truncate text-[9.5px]"
                                >
                                  {book.author}
                                </span>
                                <BookOpen
                                  className="h-3 w-3 shrink-0 opacity-60"
                                  style={{ color: book.coverAccent }}
                                />
                              </div>
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })}

                  {/* Ghost placeholder spine while importing */}
                  {isLastRow && ghostTitle && (
                    <div className="flex h-[168px] w-[34px] animate-pulse items-center justify-center rounded-[2.5px] border border-dashed border-white/75 bg-white/20 px-1">
                      <span
                        style={{ writingMode: 'vertical-rl' }}
                        className="max-h-[132px] overflow-hidden text-[11px] font-semibold text-white"
                      >
                        {ghostTitle}
                      </span>
                    </div>
                  )}

                  {/* Iron Bookend at end of each row */}
                  <div className="ml-1 flex items-end">
                    <div className="h-14 w-1.5 rounded-t-sm bg-gradient-to-r from-[#4b4743] via-[#868079] to-[#2a2725] shadow" />
                    <div className="-ml-0.5 h-[3px] w-3.5 rounded-r-sm bg-[#2d2a27]" />
                  </div>
                </div>

                {/* Shelf Board (top trapezoid + front wood grain + wall brackets) */}
                <div className="relative w-full min-w-[340px] sm:min-w-[500px]">
                  <div
                    style={{ background: currentBoard.top }}
                    className="mx-1 h-2 [clip-path:polygon(1%_0,99%_0,100%_100%,0_100%)]"
                  />
                  <div
                    style={{
                      background: currentBoard.front,
                      borderTop: `1px solid ${currentBoard.edge}`
                    }}
                    className="h-3.5 w-full rounded-[2px] border-b border-black/60 shadow-[0_8px_18px_rgba(0,0,0,0.42)]"
                  />

                  {currentBoard.brackets && (
                    <>
                      <div className="absolute left-[14%] top-full h-4 w-1.5 bg-gradient-to-r from-[#1d1b19] via-[#544e48] to-[#1a1816]" />
                      <div className="absolute right-[14%] top-full h-4 w-1.5 bg-gradient-to-r from-[#1d1b19] via-[#544e48] to-[#1a1816]" />
                    </>
                  )}

                  {/* Subtle glass reflection */}
                  {currentBoard.reflect && (
                    <div className="pointer-events-none mx-auto mt-0.5 flex justify-center gap-[3px] px-7 opacity-25 blur-[0.6px]">
                      {rowBooks.map((book) => (
                        <div
                          key={`ref-${book.id}`}
                          style={{
                            width: `${
                              hoveredId === book.id
                                ? Math.round(spineHeight(book.pages, 0) * 0.72) + 14
                                : spineWidth(book.pages)
                            }px`,
                            background: `linear-gradient(180deg, ${book.color}, transparent)`
                          }}
                          className="h-8 rounded-b-sm transition-all duration-300"
                        />
                      ))}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
