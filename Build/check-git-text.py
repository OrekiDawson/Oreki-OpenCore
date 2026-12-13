"""Check tracked text without modifying the worktree or normalizing binaries."""
import pathlib
import subprocess

root = pathlib.Path(__file__).resolve().parent.parent
paths = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"]).split(b"\0")
text_extensions = {".md", ".py", ".ps1", ".sh", ".dsl", ".cfg", ".json", ".yml", ".yaml", ".toml", ".txt"}
raw_paths = {"Build/AMD-Vanilla-upstream.plist", "Pinned/UTBWin/UTBMap.kext/Contents/Info.plist"}
for path in filter(None, paths):
    relative = path.decode("utf-8")
    data = (root / relative).read_bytes()
    is_xml_plist = relative.endswith(".plist") and data.lstrip().startswith(b"<?xml")
    if relative in raw_paths or not (pathlib.PurePosixPath(relative).suffix in text_extensions or is_xml_plist or relative in {".gitattributes", ".gitignore"}):
        continue
    if data.startswith(b"\xef\xbb\xbf") or b"\r" in data:
        raise SystemExit(f"Text is not UTF-8/LF: {relative}")
    data.decode("utf-8")
print("Tracked project text is UTF-8/LF; pinned upstream data is checked separately.")
