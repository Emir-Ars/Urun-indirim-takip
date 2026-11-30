"""Aktif proje belgelerinin boyut, yerel bağlantı ve .ps1 BOM denetimi."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote

UTF8_BOM = b"\xef\xbb\xbf"
ROOT_DOCS = ("README.md", "proje_plani.md", "AGENTS.md")
SKIP_DOC_DIRS = ("arsiv", "arastirma")
POWERSHELL_DIRS = ("scripts", "tests/support")
BYTE_BUDGETS: dict[str, int] = {
    "README.md": 15_000,
    "docs/teknik.md": 200_000,
    "docs/ml_teknik.md": 120_000,
    "docs/docker_teknik.md": 60_000,
}

_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_INLINE_CODE_RE = re.compile(r"`[^`]*`")
_INLINE_LINK_LABEL_RE = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_EXTERNAL_PREFIXES = ("http://", "https://", "mailto:", "tel:")


@dataclass(frozen=True)
class Issue:
    kind: str
    path: str
    line: int | None
    message: str


@dataclass(frozen=True)
class Report:
    checked_docs: int
    checked_links: int
    checked_ps1: int
    sizes: dict[str, int]
    issues: tuple[Issue, ...]

    @property
    def ok(self) -> bool:
        return not self.issues


def github_slug(heading: str) -> str:
    """GitHub Flavored Markdown başlık çapası üretir (Türkçe İ uyumlu)."""
    cleaned = _INLINE_LINK_LABEL_RE.sub(r"\1", heading.strip())
    cleaned = re.sub(r"\s+#+\s*$", "", cleaned).lower()
    chars: list[str] = []
    for ch in cleaned:
        if ch in (" ", "-"):
            chars.append("-")
        elif ch.isalnum() or ch == "_" or unicodedata.category(ch).startswith("M"):
            chars.append(ch)
    return "".join(chars)


def _anchor_variants(anchor: str) -> set[str]:
    decoded = unquote(anchor)
    return {
        decoded,
        unicodedata.normalize("NFC", decoded),
        unicodedata.normalize("NFD", decoded),
    }


def collect_anchors(text: str) -> set[str]:
    """Bir Markdown metnindeki tüm geçerli başlık çapalarını döndürür."""
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    fence: str | None = None
    for line in text.splitlines():
        fence_match = _FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)[0]
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
            continue
        if fence is not None:
            continue
        heading_match = _HEADING_RE.match(line)
        if not heading_match:
            continue
        base = github_slug(heading_match.group(2))
        seen = counts.get(base, 0)
        counts[base] = seen + 1
        slug = base if seen == 0 else f"{base}-{seen}"
        anchors.update(_anchor_variants(slug))
    return anchors


def extract_local_links(text: str) -> list[tuple[int, str]]:
    """Kod blokları ve satır içi kod dışındaki yerel Markdown bağlantılarını çıkarır."""
    links: list[tuple[int, str]] = []
    fence: str | None = None
    for line_no, line in enumerate(text.splitlines(), 1):
        fence_match = _FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)[0]
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
            continue
        if fence is not None:
            continue
        stripped = _INLINE_CODE_RE.sub("", line)
        for match in _LINK_RE.finditer(stripped):
            target = match.group(1).strip("<>")
            if not target or target.startswith(_EXTERNAL_PREFIXES):
                continue
            links.append((line_no, target))
    return links


def active_markdown_files(root: Path) -> list[Path]:
    """Dondurulmuş arşiv ve araştırma klasörleri dışındaki aktif belgeleri listeler."""
    files: list[Path] = []
    for name in ROOT_DOCS:
        candidate = root / name
        if candidate.is_file():
            files.append(candidate)
    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for path in sorted(docs_dir.rglob("*.md")):
            rel_parts = path.relative_to(docs_dir).parts
            if rel_parts and rel_parts[0] in SKIP_DOC_DIRS:
                continue
            files.append(path)
    return files


def powershell_files(root: Path) -> list[Path]:
    """İzlenen klasörlerdeki tüm .ps1 betiklerini listeler."""
    files: list[Path] = []
    for rel_dir in POWERSHELL_DIRS:
        base = root / rel_dir
        if base.is_dir():
            files.extend(sorted(base.rglob("*.ps1")))
    return files


def check_repository(root: Path, budgets: dict[str, int] | None = None) -> Report:
    """Belge boyutlarını, aktif yerel bağlantıları ve .ps1 BOM durumunu denetler."""
    resolved_root = root.resolve()
    active_budgets = BYTE_BUDGETS if budgets is None else budgets
    issues: list[Issue] = []
    sizes: dict[str, int] = {}

    for rel_path, limit in active_budgets.items():
        target = resolved_root / rel_path
        if not target.is_file():
            continue
        size = target.stat().st_size
        sizes[rel_path] = size
        if size > limit:
            issues.append(
                Issue(
                    kind="size_budget",
                    path=rel_path,
                    line=None,
                    message=(f"Belge boyutu sınırı aşıldı: {size:,} B > {limit:,} B"),
                )
            )

    docs = active_markdown_files(resolved_root)
    anchor_cache: dict[Path, set[str]] = {}

    def anchors_for(path: Path) -> set[str]:
        if path not in anchor_cache:
            anchor_cache[path] = collect_anchors(path.read_text(encoding="utf-8"))
        return anchor_cache[path]

    checked_links = 0
    for doc in docs:
        rel_doc = doc.relative_to(resolved_root).as_posix()
        text = doc.read_text(encoding="utf-8")
        for line_no, raw_target in extract_local_links(text):
            checked_links += 1
            path_part, _, anchor_part = raw_target.partition("#")
            if path_part:
                target_path = (doc.parent / unquote(path_part)).resolve()
                try:
                    target_path.relative_to(resolved_root)
                except ValueError:
                    issues.append(
                        Issue(
                            kind="broken_link",
                            path=rel_doc,
                            line=line_no,
                            message=f"Bağlantı proje kökü dışına çıkıyor: {raw_target}",
                        )
                    )
                    continue
                if not target_path.exists():
                    issues.append(
                        Issue(
                            kind="broken_link",
                            path=rel_doc,
                            line=line_no,
                            message=f"Hedef yol bulunamadı: {raw_target}",
                        )
                    )
                    continue
            else:
                target_path = doc.resolve()

            if anchor_part:
                if target_path.is_dir():
                    issues.append(
                        Issue(
                            kind="broken_anchor",
                            path=rel_doc,
                            line=line_no,
                            message=(
                                "Klasör bağlantısında başlık çapası kullanılamaz: "
                                f"{raw_target}"
                            ),
                        )
                    )
                    continue
                if target_path.suffix.lower() == ".md":
                    available = anchors_for(target_path)
                    if not (_anchor_variants(anchor_part) & available):
                        issues.append(
                            Issue(
                                kind="broken_anchor",
                                path=rel_doc,
                                line=line_no,
                                message=f"Hedef başlık bulunamadı: {raw_target}",
                            )
                        )

    ps1_list = powershell_files(resolved_root)
    for ps1 in ps1_list:
        rel_ps1 = ps1.relative_to(resolved_root).as_posix()
        if not ps1.read_bytes().startswith(UTF8_BOM):
            issues.append(
                Issue(
                    kind="missing_bom",
                    path=rel_ps1,
                    line=None,
                    message=("PowerShell 5.1 Türkçe uyumu için UTF-8 BOM eksik"),
                )
            )

    return Report(
        checked_docs=len(docs),
        checked_links=checked_links,
        checked_ps1=len(ps1_list),
        sizes=sizes,
        issues=tuple(issues),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Belge bütçesi, aktif yerel Markdown bağlantıları ve .ps1 BOM denetimi."
        )
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Denetlenecek proje kök dizini",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Sonucu JSON biçiminde yazdır",
    )
    args = parser.parse_args(argv)
    report = check_repository(args.root)

    if args.json:
        payload = {
            "ok": report.ok,
            "checked_docs": report.checked_docs,
            "checked_links": report.checked_links,
            "checked_ps1": report.checked_ps1,
            "sizes": report.sizes,
            "issues": [asdict(issue) for issue in report.issues],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0 if report.ok else 1

    print(
        f"Belge denetimi: {report.checked_docs} belge, "
        f"{report.checked_links} yerel bağlantı, {report.checked_ps1} .ps1 dosyası."
    )
    for rel_path, size in sorted(report.sizes.items()):
        limit = BYTE_BUDGETS.get(rel_path)
        limit_text = f" / {limit:,} B" if limit is not None else ""
        print(f"  - {rel_path}: {size:,} B{limit_text}")
    if report.ok:
        print("Sonuç: TEMİZ (0 sorun).")
        return 0
    print(f"Sonuç: {len(report.issues)} SORUN BULUNDU:")
    for issue in report.issues:
        loc = f":{issue.line}" if issue.line is not None else ""
        print(f"  [{issue.kind}] {issue.path}{loc} — {issue.message}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
