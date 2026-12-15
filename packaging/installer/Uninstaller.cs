using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

namespace GMTGraphics.Installer
{
    internal static class Program
    {
        internal const string AppId = "{FDA7D7E6-B19B-4F26-8776-59FCE278975A}";
        internal const string AppName = "GMT 绘图工具";
        private const string ConfigKey = @"Software\shuyiheng8-husky\GMT Graphics";
        private const string UninstallKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\" + AppId + "_is1";
        private const string UninstallArgs = "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS";
        private static string _forcedInstallDir = "";

        [DllImport("user32.dll")]
        private static extern bool SetProcessDPIAware();

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        private static extern bool MoveFileEx(string existingFileName, string newFileName, uint flags);

        [STAThread]
        private static int Main(string[] args)
        {
            _forcedInstallDir = GetOption(args, "--target");
            bool silent = HasArg(args, "/s") || HasArg(args, "/silent") ||
                          HasArg(args, "/verysilent") || HasArg(args, "--silent");
            bool cleanupSelf = HasArg(args, "--cleanup-self");
            try
            {
                try
                {
                    SetProcessDPIAware();
                }
                catch
                {
                }

                if (!HasArg(args, "--relocated") && ShouldRelocate())
                {
                    return Relocate(args);
                }

                if (silent)
                {
                    string silentError;
                    return UninstallCore(out silentError);
                }

                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.SetUnhandledExceptionMode(UnhandledExceptionMode.CatchException);
                using (MainForm form = new MainForm())
                {
                    Application.Run(form);
                    return form.ExitCode;
                }
            }
            catch (Exception ex)
            {
                if (silent)
                {
                    return 1;
                }

                MessageBox.Show(
                    "卸载程序遇到问题：\r\n\r\n" + ex.Message,
                    AppName + " 卸载",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error);
                return 1;
            }
            finally
            {
                if (cleanupSelf)
                {
                    ScheduleSelfDelete();
                }
            }
        }

        private static bool HasArg(string[] args, string expected)
        {
            foreach (string arg in args)
            {
                if (string.Equals(arg.Trim(), expected, StringComparison.OrdinalIgnoreCase))
                {
                    return true;
                }
            }

            return false;
        }

        private static string GetOption(string[] args, string name)
        {
            string prefix = name + "=";
            for (int i = 0; i < args.Length; i++)
            {
                string arg = args[i].Trim();
                if (arg.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
                {
                    return arg.Substring(prefix.Length).Trim('"');
                }

                if (string.Equals(arg, name, StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    return args[i + 1].Trim('"');
                }
            }

            return "";
        }

        private static bool ShouldRelocate()
        {
            InstallInfo info = FindInstallation();
            if (info == null || string.IsNullOrEmpty(info.InstallDir))
            {
                return false;
            }

            try
            {
                string exePath = Path.GetFullPath(Application.ExecutablePath);
                string installDir = Path.GetFullPath(info.InstallDir).TrimEnd('\\') + "\\";
                return exePath.StartsWith(installDir, StringComparison.OrdinalIgnoreCase);
            }
            catch
            {
                return false;
            }
        }

        private static int Relocate(string[] args)
        {
            string source = Application.ExecutablePath;
            string temp = Path.Combine(
                Path.GetTempPath(),
                "GMTGraphics-Uninstall-" + Guid.NewGuid().ToString("N") + ".exe");
            File.Copy(source, temp, true);

            StringBuilder arguments = new StringBuilder("--relocated --cleanup-self");
            foreach (string arg in args)
            {
                arguments.Append(' ');
                arguments.Append(QuoteArgument(arg));
            }

            ProcessStartInfo start = new ProcessStartInfo(temp, arguments.ToString());
            start.UseShellExecute = false;
            start.WorkingDirectory = Path.GetTempPath();
            Process.Start(start);
            return 0;
        }

        private static string QuoteArgument(string arg)
        {
            if (arg.Length > 0 && arg.IndexOfAny(new[] { ' ', '\t', '"' }) < 0)
            {
                return arg;
            }

            StringBuilder quoted = new StringBuilder("\"");
            int backslashes = 0;
            foreach (char c in arg)
            {
                if (c == '\\')
                {
                    backslashes++;
                }
                else if (c == '"')
                {
                    quoted.Append('\\', backslashes * 2 + 1);
                    quoted.Append('"');
                    backslashes = 0;
                }
                else
                {
                    quoted.Append('\\', backslashes);
                    quoted.Append(c);
                    backslashes = 0;
                }
            }

            quoted.Append('\\', backslashes * 2);
            quoted.Append('"');
            return quoted.ToString();
        }

        private static void ScheduleSelfDelete()
        {
            try
            {
                string self = Application.ExecutablePath;
                ProcessStartInfo start = new ProcessStartInfo(
                    Path.Combine(Environment.SystemDirectory, "cmd.exe"),
                    "/d /c ping 127.0.0.1 -n 3 >nul & del /f /q " + QuoteArgument(self));
                start.UseShellExecute = false;
                start.CreateNoWindow = true;
                start.WindowStyle = ProcessWindowStyle.Hidden;
                Process.Start(start);
            }
            catch
            {
                try
                {
                    MoveFileEx(Application.ExecutablePath, null, 0x4);
                }
                catch
                {
                }
            }
        }

        internal static InstallInfo FindInstallation()
        {
            if (!string.IsNullOrEmpty(_forcedInstallDir))
            {
                if (!IsSafeInstallDirectory(_forcedInstallDir))
                {
                    return null;
                }

                string forced = Path.GetFullPath(_forcedInstallDir).TrimEnd('\\');
                return BuildInfo(forced, Path.Combine(forced, "unins000.exe"), AppName, "");
            }

            string configPath = ReadValue(Registry.CurrentUser, ConfigKey, "InstallPath");
            string configUninstaller = ReadValue(Registry.CurrentUser, ConfigKey, "Uninstaller");

            InstallInfo fromConfig = BuildInfo(configPath, configUninstaller, null, null);
            if (fromConfig != null)
            {
                return fromConfig;
            }

            RegistryKey[] roots = new[] { Registry.CurrentUser, Registry.LocalMachine };
            foreach (RegistryKey root in roots)
            {
                using (RegistryKey key = root.OpenSubKey(UninstallKey))
                {
                    if (key == null)
                    {
                        continue;
                    }

                    string location = (key.GetValue("InstallLocation") as string) ?? "";
                    string uninstallString = (key.GetValue("UninstallString") as string) ?? "";
                    string displayName = (key.GetValue("DisplayName") as string) ?? AppName;
                    string displayVersion = (key.GetValue("DisplayVersion") as string) ?? "";
                    string uninstaller = ExtractExecutable(uninstallString);
                    InstallInfo fromRegistry = BuildInfo(location, uninstaller, displayName, displayVersion);
                    if (fromRegistry != null)
                    {
                        return fromRegistry;
                    }
                }
            }

            return null;
        }

        private static InstallInfo BuildInfo(
            string installDir,
            string uninstaller,
            string displayName,
            string displayVersion)
        {
            if (string.IsNullOrEmpty(installDir))
            {
                if (!string.IsNullOrEmpty(uninstaller) && File.Exists(uninstaller))
                {
                    installDir = Path.GetDirectoryName(uninstaller);
                }
            }

            if (string.IsNullOrEmpty(installDir))
            {
                return null;
            }

            try
            {
                installDir = Path.GetFullPath(installDir).TrimEnd('\\');
            }
            catch
            {
                return null;
            }

            bool hasApp = File.Exists(Path.Combine(installDir, "GMT绘图工具.exe"));
            bool hasDirectory = Directory.Exists(installDir);
            if (!hasApp && !hasDirectory)
            {
                return null;
            }

            if (string.IsNullOrEmpty(uninstaller) || !File.Exists(uninstaller))
            {
                string candidate = Path.Combine(installDir, "unins000.exe");
                uninstaller = File.Exists(candidate) ? candidate : "";
            }

            InstallInfo info = new InstallInfo();
            info.InstallDir = installDir;
            info.Uninstaller = uninstaller ?? "";
            info.DisplayName = string.IsNullOrEmpty(displayName) ? AppName : displayName;
            info.DisplayVersion = displayVersion ?? "";
            return info;
        }

        private static string ExtractExecutable(string command)
        {
            if (string.IsNullOrEmpty(command))
            {
                return "";
            }

            string text = command.Trim();
            if (text.StartsWith("\""))
            {
                int end = text.IndexOf('"', 1);
                if (end > 1)
                {
                    return text.Substring(1, end - 1);
                }
            }

            int exe = text.IndexOf(".exe", StringComparison.OrdinalIgnoreCase);
            if (exe >= 0)
            {
                return text.Substring(0, exe + 4).Trim();
            }

            return text;
        }

        private static string ReadValue(RegistryKey root, string path, string name)
        {
            try
            {
                using (RegistryKey key = root.OpenSubKey(path))
                {
                    if (key == null)
                    {
                        return "";
                    }

                    return (key.GetValue(name) as string) ?? "";
                }
            }
            catch
            {
                return "";
            }
        }

        internal static int UninstallCore(out string error)
        {
            error = "";
            InstallInfo info = FindInstallation();
            if (info == null)
            {
                error = "未找到 GMT 绘图工具的安装记录。";
                return 2;
            }

            if (!string.IsNullOrEmpty(info.Uninstaller) && File.Exists(info.Uninstaller))
            {
                try
                {
                    ProcessStartInfo start = new ProcessStartInfo(info.Uninstaller, UninstallArgs);
                    start.UseShellExecute = false;
                    start.WorkingDirectory = Path.GetDirectoryName(info.Uninstaller);
                    using (Process process = Process.Start(start))
                    {
                        if (process == null)
                        {
                            error = "无法启动卸载程序。";
                            return 1;
                        }

                        if (!process.WaitForExit(600000))
                        {
                            error = "卸载程序运行超时。请重新启动电脑后重试。";
                            return 1;
                        }

                        if (process.ExitCode != 0)
                        {
                            error = "卸载程序返回错误，错误码 " + process.ExitCode + "。";
                            return 1;
                        }
                    }

                    DateTime deadline = DateTime.UtcNow.AddSeconds(30);
                    while (IsStillInstalled(info) && DateTime.UtcNow < deadline)
                    {
                        Thread.Sleep(250);
                    }

                    if (IsStillInstalled(info))
                    {
                        error = "卸载程序已经结束，但安装目录或系统登记仍然存在。请关闭正在运行的 GMT 绘图工具后重试。";
                        return 1;
                    }

                    return 0;
                }
                catch (Exception ex)
                {
                    error = "调用卸载程序失败：" + ex.Message;
                    return 1;
                }
            }

            return DirectCleanup(info, out error);
        }

        private static bool IsStillInstalled(InstallInfo info)
        {
            try
            {
                if (!string.IsNullOrEmpty(info.InstallDir) && Directory.Exists(info.InstallDir))
                {
                    return true;
                }

                using (RegistryKey key = Registry.CurrentUser.OpenSubKey(ConfigKey))
                {
                    if (key != null)
                    {
                        return true;
                    }
                }

                using (RegistryKey key = Registry.CurrentUser.OpenSubKey(UninstallKey))
                {
                    if (key != null)
                    {
                        return true;
                    }
                }
            }
            catch
            {
                return true;
            }

            return false;
        }

        private static int DirectCleanup(InstallInfo info, out string error)
        {
            error = "";
            string installDir = info.InstallDir;
            if (!IsSafeInstallDirectory(installDir))
            {
                error = "安装目录无效，已停止自动删除以保护其他文件。";
                return 1;
            }

            try
            {
                StopProcessesInDirectory(installDir);
                Exception last = null;
                for (int attempt = 0; attempt < 30; attempt++)
                {
                    try
                    {
                        if (!Directory.Exists(installDir))
                        {
                            last = null;
                            break;
                        }

                        ClearReadOnlyAttributes(installDir);
                        Directory.Delete(installDir, true);
                        last = null;
                        break;
                    }
                    catch (Exception ex)
                    {
                        last = ex;
                        Thread.Sleep(250);
                    }
                }

                if (last != null)
                {
                    error = "无法删除安装目录：" + last.Message;
                    return 1;
                }

                DeleteShortcutFiles();
                DeleteRegistryKey(ConfigKey);
                DeleteRegistryKey(UninstallKey);
                try
                {
                    using (RegistryKey parent = Registry.CurrentUser.OpenSubKey(@"Software\shuyiheng8-husky", true))
                    {
                        if (parent != null && parent.SubKeyCount == 0 && parent.ValueCount == 0)
                        {
                            parent.Dispose();
                            Registry.CurrentUser.DeleteSubKeyTree(@"Software\shuyiheng8-husky", false);
                        }
                    }
                }
                catch
                {
                }

                return 0;
            }
            catch (Exception ex)
            {
                error = "清理安装内容失败：" + ex.Message;
                return 1;
            }
        }

        private static bool IsSafeInstallDirectory(string dir)
        {
            if (string.IsNullOrEmpty(dir))
            {
                return false;
            }

            try
            {
                string full = Path.GetFullPath(dir).TrimEnd('\\');
                string root = Path.GetPathRoot(full);
                if (string.IsNullOrEmpty(root))
                {
                    return false;
                }

                if (string.Equals(full, root.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
                {
                    return false;
                }

                if (string.Equals(full, Environment.GetFolderPath(Environment.SpecialFolder.UserProfile).TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
                {
                    return false;
                }

                bool hasApp = File.Exists(Path.Combine(full, "GMT绘图工具.exe"));
                bool hasGmt = Directory.Exists(Path.Combine(full, "gmt"));
                return hasApp && hasGmt;
            }
            catch
            {
                return false;
            }
        }

        private static void StopProcessesInDirectory(string installDir)
        {
            string prefix = installDir.TrimEnd('\\') + "\\";
            foreach (Process process in Process.GetProcesses())
            {
                try
                {
                    if (process.Id == Process.GetCurrentProcess().Id)
                    {
                        continue;
                    }

                    string path = process.MainModule.FileName;
                    if (!string.IsNullOrEmpty(path) &&
                        Path.GetFullPath(path).StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
                    {
                        process.Kill();
                        process.WaitForExit(3000);
                    }
                }
                catch
                {
                }
                finally
                {
                    process.Dispose();
                }
            }
        }

        private static void ClearReadOnlyAttributes(string dir)
        {
            foreach (string file in Directory.GetFiles(dir, "*", SearchOption.AllDirectories))
            {
                try
                {
                    File.SetAttributes(file, FileAttributes.Normal);
                }
                catch
                {
                }
            }
        }

        private static void DeleteShortcutFiles()
        {
            try
            {
                string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
                string shortcut = Path.Combine(desktop, AppName + ".lnk");
                if (File.Exists(shortcut))
                {
                    File.Delete(shortcut);
                }
            }
            catch
            {
            }

            try
            {
                string programs = Environment.GetFolderPath(Environment.SpecialFolder.Programs);
                string group = Path.Combine(programs, AppName);
                if (Directory.Exists(group))
                {
                    Directory.Delete(group, true);
                }
            }
            catch
            {
            }
        }

        private static void DeleteRegistryKey(string path)
        {
            try
            {
                Registry.CurrentUser.DeleteSubKeyTree(path, false);
            }
            catch
            {
            }
        }
    }

    internal sealed class InstallInfo
    {
        public string InstallDir;
        public string Uninstaller;
        public string DisplayName;
        public string DisplayVersion;
    }

    internal sealed class MainForm : Form
    {
        private readonly Label heading;
        private readonly Label intro;
        private readonly Label status;
        private readonly ProgressBar progress;
        private readonly Button primary;
        private readonly Button cancel;
        private InstallInfo info;
        private bool uninstalling;
        private bool completed;
        private string lastError;
        public int ExitCode;

        public MainForm()
        {
            Text = "卸载 " + Program.AppName;
            ClientSize = new Size(580, 354);
            StartPosition = FormStartPosition.CenterScreen;
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            MinimizeBox = true;
            ShowIcon = true;
            AutoScaleMode = AutoScaleMode.Dpi;
            BackColor = Color.White;
            Font = new Font("Microsoft YaHei UI", 9.5F, FontStyle.Regular, GraphicsUnit.Point);
            try
            {
                Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            }
            catch
            {
            }

            Panel header = new Panel();
            header.Dock = DockStyle.Top;
            header.Height = 94;
            header.BackColor = Color.FromArgb(30, 35, 42);
            Controls.Add(header);

            PictureBox logo = new PictureBox();
            logo.Location = new Point(27, 17);
            logo.Size = new Size(60, 60);
            logo.SizeMode = PictureBoxSizeMode.Zoom;
            logo.BackColor = Color.Transparent;
            try
            {
                using (Icon sourceIcon = Icon.ExtractAssociatedIcon(Application.ExecutablePath))
                {
                    using (Icon largeIcon = new Icon(sourceIcon, 64, 64))
                    {
                        logo.Image = largeIcon.ToBitmap();
                    }
                }
            }
            catch
            {
            }
            header.Controls.Add(logo);

            heading = new Label();
            heading.Text = "卸载 GMT 绘图工具";
            heading.ForeColor = Color.White;
            heading.BackColor = Color.Transparent;
            heading.Font = new Font("Microsoft YaHei UI", 17F, FontStyle.Bold, GraphicsUnit.Point);
            heading.AutoSize = true;
            heading.Location = new Point(103, 17);
            header.Controls.Add(heading);

            Label subtitle = new Label();
            subtitle.Text = "GMT Graphics for Windows  ·  卸载向导";
            subtitle.ForeColor = Color.FromArgb(188, 197, 208);
            subtitle.BackColor = Color.Transparent;
            subtitle.Font = new Font("Microsoft YaHei UI", 9F, FontStyle.Regular, GraphicsUnit.Point);
            subtitle.AutoSize = true;
            subtitle.Location = new Point(105, 53);
            header.Controls.Add(subtitle);

            intro = new Label();
            intro.Text = "正在查找这台电脑上的 GMT 绘图工具安装……";
            intro.ForeColor = Color.FromArgb(30, 35, 42);
            intro.Location = new Point(32, 118);
            intro.Size = new Size(516, 54);
            intro.Font = new Font("Microsoft YaHei UI", 10.5F, FontStyle.Regular, GraphicsUnit.Point);
            Controls.Add(intro);

            status = new Label();
            status.Text = "";
            status.ForeColor = Color.FromArgb(71, 85, 105);
            status.Location = new Point(32, 185);
            status.Size = new Size(516, 50);
            status.Font = new Font("Microsoft YaHei UI", 9F, FontStyle.Regular, GraphicsUnit.Point);
            status.UseMnemonic = false;
            Controls.Add(status);

            progress = new ProgressBar();
            progress.Location = new Point(32, 242);
            progress.Size = new Size(516, 7);
            progress.Style = ProgressBarStyle.Continuous;
            progress.Visible = false;
            Controls.Add(progress);

            Panel footer = new Panel();
            footer.Dock = DockStyle.Bottom;
            footer.Height = 62;
            footer.BackColor = Color.FromArgb(245, 247, 250);
            Controls.Add(footer);

            primary = new Button();
            primary.Text = "卸载";
            primary.Size = new Size(110, 34);
            primary.Location = new Point(348, 14);
            primary.BackColor = Color.FromArgb(30, 35, 42);
            primary.ForeColor = Color.White;
            primary.FlatStyle = FlatStyle.Flat;
            primary.FlatAppearance.BorderSize = 0;
            primary.Cursor = Cursors.Hand;
            primary.UseVisualStyleBackColor = false;
            primary.Anchor = AnchorStyles.Top | AnchorStyles.Right;
            primary.Click += OnPrimaryClick;
            footer.Controls.Add(primary);

            cancel = new Button();
            cancel.Text = "取消";
            cancel.Size = new Size(94, 34);
            cancel.Location = new Point(466, 14);
            cancel.BackColor = Color.White;
            cancel.ForeColor = Color.FromArgb(30, 35, 42);
            cancel.FlatStyle = FlatStyle.Flat;
            cancel.FlatAppearance.BorderColor = Color.FromArgb(203, 213, 225);
            cancel.FlatAppearance.BorderSize = 1;
            cancel.Cursor = Cursors.Hand;
            cancel.UseVisualStyleBackColor = false;
            cancel.Anchor = AnchorStyles.Top | AnchorStyles.Right;
            cancel.Click += delegate
            {
                if (!uninstalling)
                {
                    Close();
                }
            };
            footer.Controls.Add(cancel);

            AcceptButton = primary;
            CancelButton = cancel;
            Shown += OnShown;
            FormClosing += OnFormClosing;
        }

        private void OnShown(object sender, EventArgs e)
        {
            info = Program.FindInstallation();
            if (info == null)
            {
                heading.Text = "未找到安装";
                intro.Text = "这台电脑上没有找到 GMT 绘图工具的安装记录。\r\n它可能已经被卸载，或安装在本机的其他 Windows 用户账户下。";
                status.ForeColor = Color.FromArgb(71, 85, 105);
                status.Text = "当前 Windows 用户无需卸载任何内容。";
                primary.Text = "关闭";
                cancel.Visible = false;
                return;
            }

            string version = string.IsNullOrEmpty(info.DisplayVersion) ? "" : "  版本 " + info.DisplayVersion;
            heading.Text = "卸载 " + info.DisplayName;
            intro.Text = "此向导将从这台电脑移除 " + info.DisplayName + "。\r\n程序文件、安装时创建的快捷方式及系统登记信息会被一并删除。";
            status.ForeColor = Color.FromArgb(71, 85, 105);
            status.Text = "已找到安装：" + info.InstallDir + version;
        }

        private void OnPrimaryClick(object sender, EventArgs e)
        {
            if (uninstalling)
            {
                return;
            }

            if (info == null || completed)
            {
                Close();
                return;
            }

            StartUninstall();
        }

        private void StartUninstall()
        {
            uninstalling = true;
            progress.Visible = true;
            progress.Style = ProgressBarStyle.Marquee;
            progress.MarqueeAnimationSpeed = 30;
            primary.Enabled = false;
            cancel.Enabled = false;
            heading.Text = "正在卸载 " + (info == null ? Program.AppName : info.DisplayName);
            intro.Text = "正在移除 GMT 绘图工具，请不要关闭此窗口。\r\n卸载通常只需几秒钟，完成后这里会显示结果。";
            status.ForeColor = Color.FromArgb(71, 85, 105);
            status.Text = "正在运行卸载程序，请稍候……";

            Thread worker = new Thread(delegate()
            {
                string error;
                int result = Program.UninstallCore(out error);
                try
                {
                    BeginInvoke((Action)delegate
                    {
                        FinishUninstall(result, error);
                    });
                }
                catch
                {
                }
            });
            worker.IsBackground = true;
            worker.Start();
        }

        private void FinishUninstall(int result, string error)
        {
            uninstalling = false;
            progress.Visible = false;
            primary.Enabled = true;
            cancel.Enabled = true;
            lastError = error ?? "";
            info = Program.FindInstallation();

            if (result == 0)
            {
                completed = true;
                ExitCode = 0;
                heading.Text = "卸载完成";
                intro.Text = "GMT 绘图工具 已从这台电脑成功移除。\r\n程序文件、安装快捷方式和 Windows 登记信息均已清理。";
                status.ForeColor = Color.FromArgb(21, 128, 61);
                status.Text = "卸载已完成，可以关闭此窗口。";
                primary.Text = "关闭";
                cancel.Visible = false;
                AcceptButton = primary;
                primary.Focus();
                return;
            }

            ExitCode = result == 0 ? 0 : 1;
            heading.Text = result == 2 ? "未找到安装" : "卸载未完成";
            if (result == 2)
            {
                intro.Text = "这台电脑上没有找到可卸载的 GMT 绘图工具安装。\r\n它可能已经被移除，无需再次卸载。";
                status.ForeColor = Color.FromArgb(71, 85, 105);
                status.Text = "当前 Windows 用户无需卸载任何内容。";
                primary.Text = "关闭";
                cancel.Visible = false;
                completed = true;
                ExitCode = 0;
                return;
            }

            intro.Text = "未能完整移除 GMT 绘图工具。\r\n请查看下方原因后重试，或使用 Windows 的“已安装的应用”进行卸载。";
            status.ForeColor = Color.FromArgb(185, 28, 28);
            status.Text = lastError;
            primary.Text = "重试";
            cancel.Visible = true;
            cancel.Text = "关闭";
            if (info == null)
            {
                primary.Text = "关闭";
                completed = true;
                ExitCode = 0;
            }
            primary.Focus();
        }

        private void OnFormClosing(object sender, FormClosingEventArgs e)
        {
            if (uninstalling)
            {
                e.Cancel = true;
            }
        }
    }
}
