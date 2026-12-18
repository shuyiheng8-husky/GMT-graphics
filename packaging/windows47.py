"""Windows x64 候选包构建和解压自测。所有构建均在独立目录进行。"""
from pathlib import Path
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = "GMT绘图工具.exe"
SOURCES = ["desktop_checks.py", "compat67.py", "chron67.py", "validation.md", "desktop_app.py", "gmt_modules_ext.py", "gmt_semantics.py", "help_updates.py", "param_guide.py",
           "gmt_icons.py", "server.py", "cpt_colors.py", "module_catalog.json", "gmt_help_zh.json",
           "gmt", "static", "cpt_user", "sample", "tests", "examples", "packaging",
           "README.md", "start_gui.bat"]


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest(folder):
    return {p.relative_to(folder).as_posix():digest(p) for p in sorted(folder.rglob("*"))
            if p.is_file() and p != folder / "SHA256.json"}


def launch(folder, option, seconds):
    proc = subprocess.run([str(folder / PROGRAM), "--selftest", option], cwd=folder, timeout=seconds)
    return proc.returncode


def main():
    if os.name != "nt" or sys.maxsize < 2**32:
        raise SystemExit("需要 Windows x64 和 64 位 Python 3.11+")
    out = ROOT / "Build47"
    out.mkdir(exist_ok=True)
    dest = out / "GMT-4.7-candidate.zip"
    if dest.exists():
        raise FileExistsError("输出已存在，请先保留原包，换用干净的构建目录")
    with tempfile.TemporaryDirectory(prefix="gmt47-") as temp:
        stage = Path(temp) / "app"
        stage.mkdir()
        for name in SOURCES:
            src = ROOT / name
            if src.is_dir():
                shutil.copytree(src, stage / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            else:
                shutil.copy2(src, stage / name)
        subprocess.run([sys.executable, "-m", "PyInstaller", "--clean", "-y", "--distpath", str(stage),
                        "--workpath", str(Path(temp) / "build"), str(stage / "packaging" / "GMT绘图工具.spec")],
                       cwd=stage, check=True)
        binary = stage / PROGRAM
        if digest(binary) in {"c9d6089089c1fcd4eb7e18e24fd7cf995875ec8660047348420b8c6a5421d3f6",
                             "95929b50ecc72014dfe808e5899ecdca265a4c36ba116d4cdaff3898f9f1fb01"}:
            raise RuntimeError("检测到旧版 EXE")
        version = subprocess.check_output([str(stage / "gmt/bin/gmt.exe"), "--version"], text=True).strip()
        if version != "6.7.0":
            raise RuntimeError(version)
        hashes = manifest(stage)
        (stage / "SHA256.json").write_text(json.dumps(hashes, ensure_ascii=False, indent=1), encoding="utf8")
        with zipfile.ZipFile(dest,"x",zipfile.ZIP_DEFLATED,compresslevel=5) as archive:
            for p in stage.rglob("*"):
                if p.is_file():
                    archive.write(p,p.relative_to(stage))
        verify = Path(temp) / "unpacked"
        with zipfile.ZipFile(dest) as archive:
            archive.extractall(verify)
        if manifest(verify) != hashes:
            raise RuntimeError("解压后文件与构建目录不符")
        record = dict(windows=platform.platform(), gmt=version, exe=hashes[PROGRAM],
                      archive=digest(dest), commit=os.getenv("GITHUB_SHA"), results={})
        report = out / "windows.json"
        for option, expected, seconds in [("--param-check",0,90),("--run",0,180),("--missing-grid",2,120),("--audit",0,420),("--census",0,4500)]:
            try:
                code = launch(verify, option, seconds)
            except subprocess.TimeoutExpired:
                code = "timeout"
            record["results"][option] = {"actual":code,"expected":expected}
            print(option, code, "expected", expected,flush=True)
            report.write_text(json.dumps(record,indent=2))
            if digest(verify / PROGRAM) != record["exe"]:
                raise RuntimeError("测试期间 EXE 哈希变化")
        for source in ("output","work/census316","work/parameter-check"):
            if (verify/source).is_dir():
                shutil.copytree(verify/source, out/Path(source).name)
        result = verify / "work/census316/census316.json"
        if result.exists():
            rows = json.loads(result.read_text(encoding="utf8"))["results"]
            if len(rows) != 316 or len({(x["module"],x["kind"]) for x in rows}) != 316:
                raise RuntimeError("用例数量或唯一性不符")
        if not result.exists() or any(r["actual"] != r["expected"] for r in record["results"].values()):
            raise SystemExit("未通过 EXE 回归，候选包不可作为正式发布版")


if __name__ == "__main__":
    main()
