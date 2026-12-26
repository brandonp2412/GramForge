"""Find Instagram code by structure instead of by its obfuscated names.

Instagram renames its classes, methods, fields and resource IDs in every
release. What stays put is resource names, log and preference strings, a few
unobfuscated classes, and the shape of the code. The GramForge patches describe
their targets in those terms, so a new Instagram release needs no port unless
the feature itself was rewritten. Anything ambiguous raises PatchMismatch: a
patch is applied to exactly the intended code or the build stops.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path


class PatchMismatch(Exception):
    pass


METHOD_RE = re.compile(r"(?ms)^\.method [^\n]+\n.*?^\.end method")
CLASS_RE = re.compile(r"(?m)^\.class ([^\n]*?)(L[^;\s]+;)$")
REG = r"[vp]\d+"
OBJ = r"L[^;\s]+;"
GAP = r"\s+(?:\.line \d+\s+)*"
MOVES = rf"(?:move-object(?:/from16|/16)? {REG}, {REG}{GAP})*"


def one(items, what: str):
    items = list(items)
    if len(items) != 1:
        raise PatchMismatch(f"expected exactly one {what}, found {len(items)}")
    return items[0]


def search(root: Path, *patterns: str, fixed: bool = True, multiline: bool = False) -> list[Path]:
    """Smali files containing any of the patterns."""
    if not root.is_dir():
        raise PatchMismatch(f"decoded APK directory not found: {root}")
    command = ["rg", "-l", "--no-config", "--no-ignore", "--hidden", "--glob", "*.smali"]
    command += ["-F"] if fixed else []
    command += ["-U"] if multiline else []
    for pattern in patterns:
        command += ["-e", pattern]
    try:
        result = subprocess.run([*command, str(root)], capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise PatchMismatch("ripgrep is required to search the decoded APK") from exc
    if result.returncode not in (0, 1):
        raise PatchMismatch(f"smali search failed: {result.stderr.strip()}")
    return sorted(Path(line) for line in result.stdout.splitlines())


def methods(source: str) -> list[str]:
    return [match.group() for match in METHOD_RE.finditer(source)]


def header(method: str) -> str:
    return method.split("\n", 1)[0]


def signature(method: str) -> tuple[str, str, str]:
    """(name, parameter descriptors, return descriptor)."""
    match = re.search(r"(\S+)\(([^)]*)\)(\S+)$", header(method))
    if match is None:
        raise PatchMismatch(f"unreadable method header: {header(method)}")
    return match.group(1), match.group(2), match.group(3)


def class_name(source: str) -> str:
    match = CLASS_RE.search(source)
    if match is None:
        raise PatchMismatch("smali file has no class descriptor")
    return match.group(2)


def class_file(root: Path, descriptor: str) -> Path:
    relative = descriptor[1:-1] + ".smali"
    return one((p for d in sorted(root.glob("smali*")) if (p := d / relative).is_file()),
               f"definition of {descriptor}")


def require_public(root: Path, *descriptors: str) -> None:
    """The com.gramforge helpers live in another package, so targets must be public."""
    for descriptor in dict.fromkeys(descriptors):
        if descriptor.startswith(("Ljava/", "Landroid/")):
            continue
        match = CLASS_RE.search(class_file(root, descriptor).read_text())
        if match is None or "public" not in match.group(1).split():
            raise PatchMismatch(f"{descriptor} is not public")


def require_public_field(root: Path, owner: str, name: str, kind: str) -> None:
    source = class_file(root, owner).read_text()
    if not re.search(rf"(?m)^\.field public [^\n]*?\b{re.escape(name)}:{re.escape(kind)}", source):
        raise PatchMismatch(f"{owner}->{name}:{kind} is not a public field")


def resource_id(root: Path, kind: str, name: str) -> str:
    """Resolve a resource name, which survives obfuscation, to this build's ID."""
    table = root / "res/values/public.xml"
    if not table.is_file():
        raise PatchMismatch("decoded resource table is missing")
    return one(
        re.findall(rf'<public type="{kind}" name="{re.escape(name)}" id="(0x[0-9a-f]+)"', table.read_text()),
        f"{kind}/{name} resource",
    )


def loads_constant(source: str, value: str) -> bool:
    # Apktool annotates constants that also read as floats: `0x7f0b3610    # 1.85E38f`.
    return re.search(rf"(?m)^\s*const(?:/\w+)? {REG}, {value}(?:\s+#.*)?$", source) is not None


def _pool_index(method: str, literal: str) -> str | None:
    """Index of a string inside one of Instagram's `static String get(int)` pools."""
    label = re.search(
        rf"(?m)^\s*:(pswitch_\w+)\s+const-string(?:/jumbo)? {REG}, {re.escape(chr(34) + literal + chr(34))}$",
        method)
    table = re.search(r"(?ms)^\s*\.packed-switch (-?0x[0-9a-f]+)\n(.*?)^\s*\.end packed-switch", method)
    if label is None or table is None:
        return None
    labels = re.findall(r":(pswitch_\w+)", table.group(2))
    index = int(table.group(1), 16) + labels.index(label.group(1))
    return f"-0x{-index:x}" if index < 0 else f"0x{index:x}"


def methods_using_string(root: Path, literal: str) -> dict[tuple[Path, str], str]:
    """Methods loading a string directly or through a string pool.

    Instagram moves strings between the two from build to build. Keys are
    (file, method header) and values are the method text.
    """
    quoted = f'"{literal}"'
    found, pools = {}, []
    for path in search(root, quoted):
        source = path.read_text()
        for method in methods(source):
            if quoted not in method:
                continue
            name, params, returns = signature(method)
            if params == "I" and returns == "Ljava/lang/String;":
                index = _pool_index(method, literal)
                if index is not None:
                    pools.append((class_name(source), name, index))
            else:
                found[path, header(method)] = method
    for owner, name, index in pools:
        call = (rf"const(?:/\w+)? ({REG}), {index}(?:[ \t]+#[^\n]*)?\n\s*(?:\.line \d+\s+)*"
                rf"invoke-static(?:/range)? \{{[^}}\n]*\}}, {re.escape(owner)}->{re.escape(name)}\(I\)Ljava/lang/String;")
        for path in search(root, call, fixed=False, multiline=True):
            for method in methods(path.read_text()):
                if re.search(call, method):
                    found[path, header(method)] = method
    return found


def replace_once(source: str, old: str, new: str, what: str) -> str:
    if source.count(old) != 1:
        raise PatchMismatch(f"ambiguous edit of {what}")
    return source.replace(old, new, 1)


def stub(method: str, body: str, note: str) -> str:
    return f"{header(method)}\n    .locals 1\n\n    # {note}\n{body}\n.end method"


def helper_path(root: Path, near: Path, name: str) -> Path:
    """Where a com.gramforge class goes: the same dex as the code calling it."""
    if any((d / "com/gramforge" / name).exists() for d in root.glob("smali*")):
        raise PatchMismatch(f"already applied: com/gramforge/{name} is present")
    return root / near.relative_to(root).parts[0] / "com/gramforge" / name


class Edits:
    """Collect every change first, so a mismatch leaves the tree untouched."""

    def __init__(self) -> None:
        self._files: dict[Path, str] = {}

    def read(self, path: Path) -> str:
        return self._files[path] if path in self._files else path.read_text()

    def write(self, path: Path, text: str) -> None:
        self._files[path] = text

    def replace(self, path: Path, old: str, new: str, what: str) -> None:
        self.write(path, replace_once(self.read(path), old, new, what))

    def commit(self) -> None:
        for path, text in self._files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
