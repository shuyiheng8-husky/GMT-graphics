// Windows x64 launcher for the unpacked distribution. Keep the child exit status.
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>
int WINAPI wWinMain(HINSTANCE instance, HINSTANCE prev, LPWSTR args, int show) {
    wchar_t dir[32768], exe[32768], cmd[32768];
    DWORD n = GetModuleFileNameW(NULL, dir, 32768);
    if (!n || n >= 32600 || !wcsrchr(dir, L'\\')) return 1;
    *wcsrchr(dir, L'\\') = 0;
    swprintf(exe, 32768, L"%ls\\runtime\\pythonw.exe", dir);
    if (swprintf(cmd, 32768, L"\"%ls\" -B \"%ls\\desktop_app.py\" %ls", exe, dir, args) < 0) return 2;
    STARTUPINFOW si = {0};
    PROCESS_INFORMATION pi = {0};
    si.cb = sizeof(si);
    if (!CreateProcessW(exe, cmd, NULL, NULL, FALSE, 0, NULL, dir, &si, &pi)) {
        MessageBoxW(NULL, L"无法启动内置 Python。请完整解压程序包后重试。", L"GMT Graphics", MB_ICONERROR);
        return 3;
    }
    CloseHandle(pi.hThread);
    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD code = 1;
    GetExitCodeProcess(pi.hProcess, &code);
    CloseHandle(pi.hProcess);
    if (code && !*args) MessageBoxW(NULL, L"程序异常退出。请在程序目录运行 start_gui.bat 查看错误信息。", L"GMT Graphics", MB_ICONERROR);
    return code;
}
