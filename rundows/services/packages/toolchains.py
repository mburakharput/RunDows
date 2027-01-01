"""General developer, SDK, runtime, and packaging toolchain catalog.

Covers Windows build, packaging, test, and runtime prerequisites across major
technology families and sub-technologies. No package is installed here; this
module only supplies validated Winget IDs and read-only PATH presence checks.
"""
from __future__ import annotations

import shutil
from typing import Callable

from rundows.core.constants import PKG

# Each family contains sub-technologies/tools.
# - id: unique item key
# - name: display title
# - subtech: sub-technology scope label
# - winget_id: exact Winget package ID (None if installed via parent SDK/manual)
# - check_cmd: CLI executable name(s) used for read-only PATH presence check
# - required: True for core family prerequisite, False for optional sub-tech
# - note: brief Turkish guidance shown in the dialog
TECHNOLOGY_FAMILIES: list[dict] = [
    {
        'id': 'common',
        'name': 'Ortak Paketleme & Yayın Araçları',
        'description': 'Inno Setup, NSIS, WiX, Git/GitHub CLI ve ortak Windows derleme/çalışma zamanı araçları.',
        'items': [
            {
                'id': 'common-git',
                'name': 'Git',
                'subtech': 'Kaynak kontrolü · Flutter · genel',
                'winget_id': 'Git.Git',
                'check_cmd': ('git',),
                'required': True,
                'note': 'Yazılım projeleri ve Flutter SDK için temel sürüm kontrol aracı.',
            },
            {
                'id': 'common-gh',
                'name': 'GitHub CLI',
                'subtech': 'GitHub eşitleme · PR · sürümler',
                'winget_id': 'GitHub.cli',
                'check_cmd': ('gh',),
                'required': False,
                'note': 'GitHub Actions, PR ve sürüm işlemleri için isteğe bağlı.',
            },
            {
                'id': 'common-inno',
                'name': 'Inno Setup 6',
                'subtech': 'Ortak Setup EXE üretimi',
                'winget_id': 'JRSoftware.InnoSetup',
                'check_cmd': ('iscc',),
                'required': True,
                'note': 'Windows Setup EXE kurulum paketleri üretmek için ana araç (ISCC).',
            },
            {
                'id': 'common-nsis',
                'name': 'NSIS',
                'subtech': 'Tauri / özel NSIS kurulum paketleri',
                'winget_id': 'NSIS.NSIS',
                'check_cmd': ('makensis',),
                'required': False,
                'note': 'NSIS kurulum paketi üreten projeler için isteğe bağlı.',
            },
            {
                'id': 'common-wix',
                'name': 'WiX Toolset',
                'subtech': 'MSI paketleme',
                'winget_id': 'WiXToolset.WiXCLI',
                'check_cmd': ('wix', 'candle'),
                'required': False,
                'note': 'MSI paketi üreten projeler için isteğe bağlı.',
            },
            {
                'id': 'common-webview2',
                'name': 'Microsoft Edge WebView2 Runtime',
                'subtech': 'Tauri · Wails · hibrit masaüstü',
                'winget_id': 'Microsoft.EdgeWebView2Runtime',
                'check_cmd': (),
                'required': False,
                'note': 'Tauri ve Wails masaüstü uygulamalarının çalışma zamanı bağımlılığı.',
            },
            {
                'id': 'common-vsbuildtools',
                'name': 'Visual Studio Build Tools 2022',
                'subtech': 'MSVC · Windows SDK · C/C++ · Rust · Flutter',
                'winget_id': 'Microsoft.VisualStudio.2022.BuildTools',
                'check_cmd': ('cl', 'msbuild'),
                'required': True,
                'note': 'Kurulum sonrası "Desktop development with C++" iş yükünü seçmek gerekir.',
            },
        ],
    },
    {
        'id': 'python',
        'name': 'Python Ekosistemi',
        'description': 'PyInstaller, Nuitka, PySide6/PyQt, Tkinter, Kivy, Flet, wxPython, FastAPI, Django, Flask, Streamlit.',
        'items': [
            {
                'id': 'py-312',
                'name': 'Python 3.12',
                'subtech': 'PyInstaller · Nuitka · PySide6 · pytest',
                'winget_id': 'Python.Python.3.12',
                'check_cmd': ('python',),
                'required': True,
                'note': 'Çoğu Windows Python projesi için önerilen kararlı sürüm.',
            },
            {
                'id': 'py-313',
                'name': 'Python 3.13',
                'subtech': 'Alternatif Python sürümü',
                'winget_id': 'Python.Python.3.13',
                'check_cmd': ('python3.13',),
                'required': False,
                'note': 'Python 3.13 hedefleyen projeler için isteğe bağlı.',
            },
            {
                'id': 'py-uv',
                'name': 'uv',
                'subtech': 'Modern Python paket / ortam yöneticisi',
                'winget_id': 'astral-sh.uv',
                'check_cmd': ('uv',),
                'required': False,
                'note': 'uv / pyproject.toml projeleri için hızlı paket yöneticisi.',
            },
            {
                'id': 'py-pipx',
                'name': 'pipx',
                'subtech': 'Poetry / PDM / Hatch / CLI kurulumları',
                'winget_id': 'pypa.pipx',
                'check_cmd': ('pipx',),
                'required': False,
                'note': 'Poetry, PDM, Hatch veya Briefcase gibi araçları izole kurmak için.',
            },
            {
                'id': 'py-miniforge',
                'name': 'Miniforge (Conda)',
                'subtech': 'Conda / Pixi ortamları',
                'winget_id': 'CondaForge.Miniforge3',
                'check_cmd': ('conda',),
                'required': False,
                'note': 'Conda tabanlı bilimsel Python projeleri için isteğe bağlı.',
            },
            {
                'id': 'py-subtech-packagers',
                'name': 'PyInstaller / Nuitka / cx_Freeze / Briefcase',
                'subtech': 'Python paketleyiciler (pip)',
                'winget_id': None,
                'check_cmd': ('pyinstaller', 'nuitka'),
                'required': False,
                'note': 'Python sonrası proje sanal ortamına pip ile kurulur.',
            },
            {
                'id': 'py-subtech-gui',
                'name': 'PySide6 / PyQt6 / CustomTkinter / Kivy / Flet / wxPython',
                'subtech': 'Python masaüstü GUI çatıları (pip)',
                'winget_id': None,
                'check_cmd': (),
                'required': False,
                'note': 'Proje requirements.txt dosyasından venv içine kurulur.',
            },
        ],
    },
    {
        'id': 'javascript',
        'name': 'JavaScript / TypeScript / Electron',
        'description': 'Electron, Electron Builder/Forge, Next.js, React, Vue, Angular, Svelte, Vite, Webpack, tarayıcı eklentileri.',
        'items': [
            {
                'id': 'js-node',
                'name': 'Node.js LTS',
                'subtech': 'Node.js · npm · Electron · TypeScript',
                'winget_id': 'OpenJS.NodeJS.LTS',
                'check_cmd': ('node', 'npm'),
                'required': True,
                'note': 'JS/TS, Electron ve ön yüz derlemeleri için temel çalışma zamanı.',
            },
            {
                'id': 'js-pnpm',
                'name': 'pnpm',
                'subtech': 'pnpm kilit dosyaları · monorepo',
                'winget_id': 'pnpm.pnpm',
                'check_cmd': ('pnpm',),
                'required': False,
                'note': 'pnpm-lock.yaml kullanan projeler için isteğe bağlı.',
            },
            {
                'id': 'js-yarn',
                'name': 'Yarn',
                'subtech': 'Yarn kilit dosyaları',
                'winget_id': 'Yarn.Yarn',
                'check_cmd': ('yarn',),
                'required': False,
                'note': 'yarn.lock kullanan projeler için isteğe bağlı.',
            },
            {
                'id': 'js-bun',
                'name': 'Bun',
                'subtech': 'Bun çalışma zamanı / paket yöneticisi',
                'winget_id': 'Oven-sh.Bun',
                'check_cmd': ('bun',),
                'required': False,
                'note': 'bun.lock kullanan projeler için isteğe bağlı.',
            },
            {
                'id': 'js-subtech-electron',
                'name': 'Electron / Builder / Forge / React / Vue / Angular / Svelte / Next.js',
                'subtech': 'JS/TS alt çatıları (npm/pnpm)',
                'winget_id': None,
                'check_cmd': (),
                'required': False,
                'note': 'Proje package.json üzerinden npm/pnpm/yarn/bun ile kurulur.',
            },
        ],
    },
    {
        'id': 'dotnet',
        'name': '.NET / C# Ekosistemi',
        'description': 'WinForms, WPF, Console, Avalonia UI, .NET MAUI, Native AOT, F#, VB.NET, ASP.NET Core, Blazor.',
        'items': [
            {
                'id': 'dotnet-8',
                'name': '.NET SDK 8 (LTS)',
                'subtech': 'C# · WinForms · WPF · Avalonia · F# · VB.NET',
                'winget_id': 'Microsoft.DotNet.SDK.8',
                'check_cmd': ('dotnet',),
                'required': True,
                'note': 'Uzun süreli destekli (LTS) ana .NET SDK.',
            },
            {
                'id': 'dotnet-9',
                'name': '.NET SDK 9',
                'subtech': 'Güncel .NET hedefleri · Native AOT',
                'winget_id': 'Microsoft.DotNet.SDK.9',
                'check_cmd': (),
                'required': False,
                'note': 'net9.0 hedefleyen projeler için isteğe bağlı.',
            },
            {
                'id': 'dotnet-subtech-workloads',
                'name': 'MAUI / WinUI / Windows App SDK / Blazor',
                'subtech': '.NET iş yükleri ve şablonlar',
                'winget_id': None,
                'check_cmd': (),
                'required': False,
                'note': 'İhtiyaç halinde `dotnet workload install` ile eklenir.',
            },
        ],
    },
    {
        'id': 'rust',
        'name': 'Rust / Cargo / Tauri',
        'description': 'Cargo, Tauri 1/2, Slint, egui, Iced, Dioxus, GTK4, Bevy, Tokio, WASM/Trunk, PyO3/Maturin, NAPI-RS.',
        'items': [
            {
                'id': 'rust-rustup',
                'name': 'Rustup (Cargo + rustc)',
                'subtech': 'Cargo · Workspace · Tauri · Slint · egui · Iced · WASM',
                'winget_id': 'Rustlang.Rustup',
                'check_cmd': ('rustup', 'cargo', 'rustc'),
                'required': True,
                'note': 'MSVC hedefleri için Visual Studio Build Tools C++ ile birlikte kullanılır.',
            },
            {
                'id': 'rust-webview2',
                'name': 'Microsoft Edge WebView2 Runtime',
                'subtech': 'Tauri 1 / Tauri 2 masaüstü',
                'winget_id': 'Microsoft.EdgeWebView2Runtime',
                'check_cmd': (),
                'required': False,
                'note': 'Tauri uygulamalarının Windows çalışma zamanı gereksinimi.',
            },
            {
                'id': 'rust-subtech-crates',
                'name': 'Tauri CLI / Trunk / Maturin / NAPI-RS',
                'subtech': 'Rust özel hedefleri (cargo / pip / npm)',
                'winget_id': None,
                'check_cmd': ('trunk', 'maturin'),
                'required': False,
                'note': 'Rustup sonrası cargo/pip/npm ile proje ihtiyacına göre kurulur.',
            },
        ],
    },
    {
        'id': 'cpp',
        'name': 'C / C++ Ekosistemi',
        'description': 'CMake, Meson, MSBuild / MSVC, Win32, Qt C++/QML, wxWidgets, Ninja, vcpkg, Conan.',
        'items': [
            {
                'id': 'cpp-cmake',
                'name': 'CMake',
                'subtech': 'CMake · Qt C++ · wxWidgets · Flutter Windows',
                'winget_id': 'Kitware.CMake',
                'check_cmd': ('cmake',),
                'required': True,
                'note': 'C/C++ ve Flutter Windows projeleri için derleme üreteci.',
            },
            {
                'id': 'cpp-ninja',
                'name': 'Ninja',
                'subtech': 'Hızlı alt derleyici (CMake / Meson)',
                'winget_id': 'Ninja-build.Ninja',
                'check_cmd': ('ninja',),
                'required': False,
                'note': 'CMake ve Meson ile birlikte yüksek hızlı derleme sağlar.',
            },
            {
                'id': 'cpp-meson',
                'name': 'Meson',
                'subtech': 'Meson derleme sistemi',
                'winget_id': 'mesonbuild.meson',
                'check_cmd': ('meson',),
                'required': False,
                'note': 'meson.build projeleri için isteğe bağlı.',
            },
            {
                'id': 'cpp-llvm',
                'name': 'LLVM / Clang',
                'subtech': 'Alternatif C/C++ derleyici araç zinciri',
                'winget_id': 'LLVM.LLVM',
                'check_cmd': ('clang',),
                'required': False,
                'note': 'Clang tabanlı C/C++ veya FFI projeleri için isteğe bağlı.',
            },
            {
                'id': 'cpp-vsbuildtools',
                'name': 'Visual Studio Build Tools 2022',
                'subtech': 'MSVC · MSBuild · Win32 · Windows SDK',
                'winget_id': 'Microsoft.VisualStudio.2022.BuildTools',
                'check_cmd': ('cl', 'msbuild'),
                'required': True,
                'note': 'MSVC/MSBuild derlemeleri için C++ iş yükü gerekir.',
            },
        ],
    },
    {
        'id': 'java',
        'name': 'Java / JVM Ekosistemi',
        'description': 'JDK, Maven, Gradle, jpackage, jlink, JAR/WAR, JavaFX, Swing, Kotlin, Spring Boot.',
        'items': [
            {
                'id': 'java-jdk21',
                'name': 'Eclipse Temurin JDK 21 (LTS)',
                'subtech': 'Java · javac · jpackage · jlink · JavaFX · Swing',
                'winget_id': 'EclipseAdoptium.Temurin.21.JDK',
                'check_cmd': ('java', 'javac'),
                'required': True,
                'note': 'Önerilen LTS Java geliştirme kiti (jpackage içerir).',
            },
            {
                'id': 'java-jdk17',
                'name': 'Eclipse Temurin JDK 17 (LTS)',
                'subtech': 'Eski JVM / Gradle / Android hedefleri',
                'winget_id': 'EclipseAdoptium.Temurin.17.JDK',
                'check_cmd': (),
                'required': False,
                'note': 'Java 17 uyumluluğu gerektiren projeler için isteğe bağlı.',
            },
            {
                'id': 'java-maven',
                'name': 'Apache Maven',
                'subtech': 'pom.xml · JAR / WAR derleme',
                'winget_id': 'Apache.Maven',
                'check_cmd': ('mvn',),
                'required': False,
                'note': 'Maven wrapper (mvnw) olmayan projeler için isteğe bağlı.',
            },
            {
                'id': 'java-gradle',
                'name': 'Gradle',
                'subtech': 'build.gradle · Kotlin · Compose Multiplatform',
                'winget_id': 'Gradle.Gradle',
                'check_cmd': ('gradle',),
                'required': False,
                'note': 'Gradle wrapper (gradlew) olmayan projeler için isteğe bağlı.',
            },
        ],
    },
    {
        'id': 'go',
        'name': 'Go Ekosistemi',
        'description': 'Standart Go, Go Modules, Wails, Fyne, CGO.',
        'items': [
            {
                'id': 'go-sdk',
                'name': 'Go',
                'subtech': 'go build · Go Modules · Wails · Fyne',
                'winget_id': 'GoLang.Go',
                'check_cmd': ('go',),
                'required': True,
                'note': 'Go masaüstü ve CLI projeleri için temel SDK.',
            },
            {
                'id': 'go-mingw',
                'name': 'MSYS2 / MinGW-w64 (CGO)',
                'subtech': 'CGO · Fyne',
                'winget_id': 'MSYS2.MSYS2',
                'check_cmd': ('gcc',),
                'required': False,
                'note': 'CGO veya Fyne kullanan projelerde C derleyicisi olarak gerekir.',
            },
            {
                'id': 'go-webview2',
                'name': 'Microsoft Edge WebView2 Runtime',
                'subtech': 'Wails masaüstü',
                'winget_id': 'Microsoft.EdgeWebView2Runtime',
                'check_cmd': (),
                'required': False,
                'note': 'Wails uygulamalarının Windows çalışma zamanı bağımlılığı.',
            },
            {
                'id': 'go-subtech-wails',
                'name': 'Wails CLI',
                'subtech': 'Wails proje derleme aracı (go install)',
                'winget_id': None,
                'check_cmd': ('wails',),
                'required': False,
                'note': 'Go kurulduktan sonra `go install github.com/wailsapp/wails/v2/cmd/wails@latest`.',
            },
        ],
    },
    {
        'id': 'flutter',
        'name': 'Flutter / Dart Ekosistemi',
        'description': 'Flutter Windows Desktop, Dart, yerel eklentiler ve kaynak paketleme.',
        'items': [
            {
                'id': 'flutter-sdk',
                'name': 'Flutter SDK',
                'subtech': 'Flutter Windows Desktop · Dart',
                'winget_id': 'Google.Flutter',
                'check_cmd': ('flutter', 'dart'),
                'required': True,
                'note': 'Windows masaüstü derlemesi için Git, CMake ve VS Build Tools C++ ile kullanılır.',
            },
            {
                'id': 'flutter-vsbuildtools',
                'name': 'Visual Studio Build Tools 2022',
                'subtech': 'Flutter Windows C++ masaüstü derlemesi',
                'winget_id': 'Microsoft.VisualStudio.2022.BuildTools',
                'check_cmd': ('cl',),
                'required': True,
                'note': 'Flutter Windows Release çıktısı için zorunludur.',
            },
            {
                'id': 'flutter-cmake',
                'name': 'CMake',
                'subtech': 'Flutter Windows eklenti derlemesi',
                'winget_id': 'Kitware.CMake',
                'check_cmd': ('cmake',),
                'required': True,
                'note': 'Flutter Windows eklentileri için gereklidir.',
            },
        ],
    },
    {
        'id': 'extras',
        'name': 'Oyun Motorları & Ek Diller',
        'description': 'Godot, Unity, Zig, PHP, Ruby, Elixir, Nim, Lua, Lazarus/FPC.',
        'items': [
            {
                'id': 'extra-godot',
                'name': 'Godot Engine',
                'subtech': 'Oyun geliştirme · CLI export',
                'winget_id': 'GodotEngine.GodotEngine',
                'check_cmd': ('godot',),
                'required': False,
                'note': 'Godot 4 oyun projeleri ve komut satırı dışa aktarma için.',
            },
            {
                'id': 'extra-unity',
                'name': 'Unity Hub',
                'subtech': 'Oyun · Unity projeleri',
                'winget_id': 'Unity.UnityHub',
                'check_cmd': (),
                'required': False,
                'note': 'Unity projeleri için editör yöneticisi.',
            },
            {
                'id': 'extra-zig',
                'name': 'Zig',
                'subtech': 'Sistem dili · Zig derleme',
                'winget_id': 'zig.zig',
                'check_cmd': ('zig',),
                'required': False,
                'note': 'Zig projeleri ve çapraz derleme için.',
            },
            {
                'id': 'extra-php',
                'name': 'PHP 8.3',
                'subtech': 'Web / betik · PHP / Composer',
                'winget_id': 'PHP.PHP.8.3',
                'check_cmd': ('php',),
                'required': False,
                'note': 'PHP projeleri ve yerel geliştirme için.',
            },
            {
                'id': 'extra-ruby',
                'name': 'RubyInstaller 3.3',
                'subtech': 'Betik / web · Ruby',
                'winget_id': 'RubyInstallerTeam.Ruby.3.3',
                'check_cmd': ('ruby',),
                'required': False,
                'note': 'Ruby projeleri için Windows çalışma zamanı.',
            },
            {
                'id': 'extra-elixir',
                'name': 'Elixir',
                'subtech': 'Eşzamanlılık · Elixir / Mix',
                'winget_id': 'ElixirLang.Elixir',
                'check_cmd': ('elixir', 'mix'),
                'required': False,
                'note': 'Elixir / Mix projeleri için (Erlang/OTP ile birlikte).',
            },
            {
                'id': 'extra-nim',
                'name': 'Nim',
                'subtech': 'Sistem dili · Nimble',
                'winget_id': 'NimLang.Nim',
                'check_cmd': ('nim', 'nimble'),
                'required': False,
                'note': 'Nim projeleri için (`--cc:vcc` ile MSVC kullanabilir).',
            },
            {
                'id': 'extra-lua',
                'name': 'Lua',
                'subtech': 'Betik · Lua',
                'winget_id': 'DEVCOM.Lua',
                'check_cmd': ('lua',),
                'required': False,
                'note': 'Lua betik ve gömülü oyun geliştirme projeleri için.',
            },
            {
                'id': 'extra-lazarus',
                'name': 'Lazarus (Free Pascal)',
                'subtech': 'Masaüstü · Delphi / Lazarus / FPC',
                'winget_id': 'Lazarus.Lazarus',
                'check_cmd': ('lazbuild', 'fpc'),
                'required': False,
                'note': 'Lazarus / Free Pascal projeleri için.',
            },
        ],
    },
]


def iter_items(family_id: str | None = None) -> list[dict]:
    """Return a flat list of toolchain prerequisite items (optionally for one family)."""
    result: list[dict] = []
    for family in TECHNOLOGY_FAMILIES:
        if family_id and family['id'] != family_id:
            continue
        for item in family['items']:
            entry = dict(item)
            entry['family_id'] = family['id']
            entry['family_name'] = family['name']
            result.append(entry)
    return result


def filter_families(query: str = '', family_id: str = 'all') -> list[dict]:
    """Filter technology families and sub-technology items by query and family ID."""
    term = str(query or '').strip().casefold()
    filtered: list[dict] = []
    for family in TECHNOLOGY_FAMILIES:
        if family_id and family_id != 'all' and family['id'] != family_id:
            continue
        if not term:
            filtered.append({**family, 'items': [dict(item) for item in family['items']]})
            continue
        family_match = term in family['name'].casefold() or term in family['description'].casefold()
        items = [
            dict(item) for item in family['items']
            if family_match or term in ' '.join(
                str(item.get(key) or '') for key in ('name', 'subtech', 'winget_id', 'note')
            ).casefold()
        ]
        if items:
            filtered.append({**family, 'items': items})
    return filtered


def detect_item_status(item: dict, which: Callable[[str], str | None] = shutil.which) -> str:
    """Read-only PATH presence check for a prerequisite item.

    Returns one of: 'installed', 'missing', 'unknown', 'manual'.
    """
    commands = item.get('check_cmd') or ()
    winget_id = item.get('winget_id')
    if not commands:
        return 'manual' if not winget_id else 'unknown'
    if any(which(cmd) for cmd in commands):
        return 'installed'
    return 'missing' if winget_id else 'manual'


def detect_all_statuses(which: Callable[[str], str | None] = shutil.which) -> dict[str, str]:
    """Map every toolchain item ID to its detected status."""
    return {item['id']: detect_item_status(item, which=which) for item in iter_items()}


def selected_winget_ids(item_ids: set[str] | list[str]) -> list[str]:
    """Resolve selected toolchain item IDs to deduplicated, validated Winget IDs."""
    wanted = set(item_ids)
    ids: set[str] = set()
    for item in iter_items():
        if item['id'] not in wanted:
            continue
        wid = item.get('winget_id')
        if isinstance(wid, str) and PKG.fullmatch(wid):
            ids.add(wid)
    return sorted(ids)


def subtech_coverage_summary() -> dict[str, int]:
    """Return counts of families, total items, installable Winget items, and manual notes."""
    items = iter_items()
    unique_winget = {item['winget_id'] for item in items if item.get('winget_id')}
    return {
        'families': len(TECHNOLOGY_FAMILIES),
        'items': len(items),
        'winget_packages': len(unique_winget),
        'manual_notes': sum(1 for item in items if not item.get('winget_id')),
    }
