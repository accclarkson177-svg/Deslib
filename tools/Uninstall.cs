// Native lightweight Windows uninstaller for Deslib (compiled with built-in csc.exe).
// Removes only Deslib's own files, registry auto-start entry, and empty install folder.

using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Deslib Uninstaller")]
[assembly: AssemblyDescription("桌面图书馆 (Deslib) 卸载程序")]
[assembly: AssemblyProduct("Deslib")]
[assembly: AssemblyVersion("0.2.0.0")]

namespace DeslibUninstall
{
    static class Program
    {
        [DllImport("user32.dll")]
        private static extern bool SetProcessDPIAware();

        private const string RunKeyPath = @"Software\Microsoft\Windows\CurrentVersion\Run";
        private const string RunValueName = "Deslib";

        [STAThread]
        static int Main(string[] args)
        {
            try { SetProcessDPIAware(); } catch { }
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            string appDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\', '/');
            string selfPath = Assembly.GetExecutingAssembly().Location;

            // Headless test mode: Uninstall.exe --headless-keep | --headless-all
            if (args.Length > 0 && (args[0] == "--headless-keep" || args[0] == "--headless-all"))
            {
                bool removeBooks = args[0] == "--headless-all";
                PerformUninstall(appDir, selfPath, removeBooks, scheduleSelfDelete: false);
                return 0;
            }

            using (var dialog = new UninstallDialog(appDir))
            {
                DialogResult result = dialog.ShowDialog();
                if (result != DialogResult.OK)
                {
                    return 0;
                }
                bool removeBooks = dialog.RemoveBooks;
                PerformUninstall(appDir, selfPath, removeBooks, scheduleSelfDelete: true);
                MessageBox.Show(
                    removeBooks
                        ? "桌面图书馆 (Deslib) 及本地书籍数据已卸载完成。"
                        : "桌面图书馆 (Deslib) 已卸载，您的 books 书籍文件夹与 library.json 已保留。",
                    "卸载完成 · Deslib",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Information
                );
                return 0;
            }
        }

        private static void PerformUninstall(string appDir, string selfPath, bool removeBooks, bool scheduleSelfDelete)
        {
            StopRunningDeslib(appDir);
            RemoveAutoStart();

            TryDeleteFile(Path.Combine(appDir, "Deslib.exe"));
            TryDeleteFile(Path.Combine(appDir, "library.tmp"));
            TryDeleteDirectory(Path.Combine(appDir, "_internal"));
            TryDeleteDirectory(Path.Combine(appDir, ".deslib"));

            if (removeBooks)
            {
                TryDeleteFile(Path.Combine(appDir, "library.json"));
                TryDeleteDirectory(Path.Combine(appDir, "books"));

                string fallback = Path.Combine(
                    Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                    "Deslib"
                );
                if (Directory.Exists(fallback))
                {
                    TryDeleteDirectory(fallback);
                }
            }

            if (scheduleSelfDelete && File.Exists(selfPath))
            {
                // Delete Uninstall.exe after exit; `rd` (without /s) removes appDir ONLY if empty.
                string cmd = string.Format(
                    "/c ping 127.0.0.1 -n 2 > nul & del /f /q \"{0}\" & rd \"{1}\" 2>nul",
                    selfPath,
                    appDir
                );
                var psi = new ProcessStartInfo("cmd.exe", cmd)
                {
                    CreateNoWindow = true,
                    UseShellExecute = false,
                    WindowStyle = ProcessWindowStyle.Hidden,
                    WorkingDirectory = Path.GetTempPath()
                };
                try { Process.Start(psi); } catch { }
            }
        }

        private static void StopRunningDeslib(string appDir)
        {
            string targetExe = Path.Combine(appDir, "Deslib.exe");
            foreach (Process proc in Process.GetProcessesByName("Deslib"))
            {
                try
                {
                    string procPath = proc.MainModule != null ? proc.MainModule.FileName : "";
                    if (string.IsNullOrEmpty(procPath) ||
                        string.Equals(Path.GetFullPath(procPath), Path.GetFullPath(targetExe), StringComparison.OrdinalIgnoreCase))
                    {
                        proc.CloseMainWindow();
                        if (!proc.WaitForExit(1500))
                        {
                            proc.Kill();
                            proc.WaitForExit(1500);
                        }
                    }
                }
                catch { }
                finally { proc.Dispose(); }
            }
            Thread.Sleep(200);
        }

        private static void RemoveAutoStart()
        {
            try
            {
                using (RegistryKey key = Registry.CurrentUser.OpenSubKey(RunKeyPath, writable: true))
                {
                    if (key != null && key.GetValue(RunValueName) != null)
                    {
                        key.DeleteValue(RunValueName, throwOnMissingValue: false);
                    }
                }
            }
            catch { }
        }

        private static void TryDeleteFile(string path)
        {
            try
            {
                if (File.Exists(path))
                {
                    File.SetAttributes(path, FileAttributes.Normal);
                    File.Delete(path);
                }
            }
            catch { }
        }

        private static void TryDeleteDirectory(string path)
        {
            try
            {
                if (!Directory.Exists(path)) return;
                foreach (string file in Directory.GetFiles(path, "*", SearchOption.AllDirectories))
                {
                    try { File.SetAttributes(file, FileAttributes.Normal); } catch { }
                }
                File.SetAttributes(path, FileAttributes.Normal);
                Directory.Delete(path, recursive: true);
            }
            catch { }
        }
    }

    sealed class UninstallDialog : Form
    {
        public bool RemoveBooks { get; private set; }
        private readonly CheckBox _removeBooksCheck;

        public UninstallDialog(string appDir)
        {
            Text = "卸载 桌面图书馆 · Deslib";
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            MinimizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(440, 215);
            BackColor = Color.FromArgb(34, 30, 27);
            ForeColor = Color.FromArgb(244, 237, 226);
            Font = new Font("Microsoft YaHei UI", 9.5f, FontStyle.Regular);

            try
            {
                Icon selfIcon = Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location);
                if (selfIcon != null) Icon = selfIcon;
            }
            catch { }

            var title = new Label
            {
                Text = "确定要卸载 桌面图书馆 (Deslib) 吗？",
                Font = new Font("Microsoft YaHei UI", 11.5f, FontStyle.Bold),
                ForeColor = Color.FromArgb(248, 240, 224),
                Location = new Point(24, 22),
                AutoSize = true
            };

            bool hasBooks = Directory.Exists(Path.Combine(appDir, "books")) &&
                            Directory.GetFiles(Path.Combine(appDir, "books"), "*.pdf").Length > 0;
            var desc = new Label
            {
                Text = "将移除 Deslib 主程序、封面缓存及开机自启项。\n不会影响当前目录之外的任何其他文件。",
                ForeColor = Color.FromArgb(196, 186, 172),
                Location = new Point(24, 56),
                Size = new Size(392, 44)
            };

            _removeBooksCheck = new CheckBox
            {
                Text = hasBooks
                    ? "同时删除已导入的 PDF 书籍 (books/) 与书架记录 (library.json)"
                    : "同时删除书架记录文件 (library.json)",
                ForeColor = Color.FromArgb(234, 198, 142),
                Location = new Point(26, 110),
                Size = new Size(392, 28),
                Checked = !hasBooks
            };

            var cancelBtn = new Button
            {
                Text = "取消",
                DialogResult = DialogResult.Cancel,
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(56, 50, 46),
                ForeColor = Color.FromArgb(240, 234, 224),
                Size = new Size(92, 34),
                Location = new Point(222, 160)
            };
            cancelBtn.FlatAppearance.BorderColor = Color.FromArgb(84, 76, 68);

            var okBtn = new Button
            {
                Text = "确认卸载",
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(166, 64, 56),
                ForeColor = Color.White,
                Size = new Size(100, 34),
                Location = new Point(322, 160)
            };
            okBtn.FlatAppearance.BorderColor = Color.FromArgb(204, 96, 86);
            okBtn.Click += (s, e) =>
            {
                RemoveBooks = _removeBooksCheck.Checked;
                DialogResult = DialogResult.OK;
                Close();
            };

            Controls.Add(title);
            Controls.Add(desc);
            Controls.Add(_removeBooksCheck);
            Controls.Add(cancelBtn);
            Controls.Add(okBtn);
            CancelButton = cancelBtn;
            AcceptButton = okBtn;
        }
    }
}
