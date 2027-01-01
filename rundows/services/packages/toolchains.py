"""General developer, SDK, runtime, and packaging toolchain catalog.

Covers Windows build, packaging, test, and runtime prerequisites across major
technology families and sub-technologies. No package is installed here; this
module only supplies validated Winget IDs, bounded sub-technology install
commands, and read-only PATH presence checks.
"""
from __future__ import annotations

import os
import re
import shutil
import sys
from pathlib import Path
from typing import Callable

from rundows.core.constants import PKG

ALLOWED_MANAGERS = frozenset({'python', 'npm', 'npm.cmd', 'cargo', 'go', 'dotnet'})
_BATCH_UNSAFE_RE = re.compile(r'[&|<>^%!"\r\n]')
_ANSI_RE = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')

# Known winget exit codes indicating the package is already installed / no upgrade applicable.
WINGET_ALREADY_INSTALLED_CODES = frozenset({
    -1978335189,  # 0x8A15002B APPINSTALLER_CLI_ERROR_UPDATE_NOT_APPLICABLE
    -1978335135,  # 0x8A150061 APPINSTALLER_CLI_ERROR_PACKAGE_ALREADY_INSTALLED
    2316632107,   # unsigned 0x8A15002B
    2316632161,   # unsigned 0x8A150061
})

VS_CPP_WORKLOAD_OVERRIDE = (
    '--quiet --wait --norestart '
    '--add Microsoft.VisualStudio.Workload.VCTools --includeRecommended'
)

# Each family contains sub-technologies/tools.
# - id: unique item key
# - name: display title
# - subtech: sub-technology scope label
# - winget_id: exact Winget package ID (None if installed via parent SDK manager)
# - winget_override: optional winget --override string (e.g. VS Build Tools workload)
# - install_spec: optional dict {manager, label, requires_cmd, argv} for non-Winget tools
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
                'name': 'Visual Studio Build Tools 2022 (C++ iş yükü)',
                'subtech': 'MSVC · Windows SDK · C/C++ · Rust · Flutter',
                'winget_id': 'Microsoft.VisualStudio.2022.BuildTools',
                'winget_override': VS_CPP_WORKLOAD_OVERRIDE,
                'check_cmd': ('cl', 'msbuild'),
                'required': True,
                'note': 'Desktop development with C++ (VCTools) iş yüküyle birlikte kurulur.',
            },
        ],
    },
    {
        'id': 'python',
        'name': 'Python Ekosistemi',
        'description': 'Python 3.12/3.13, uv, pipx, Miniforge, PyInstaller, Nuitka, cx_Freeze, Briefcase, PySide6, PyQt6, CustomTkinter, Kivy, Flet, wxPython.',
        'items': [
            {
                'id': 'py-312',
                'name': 'Python 3.12',
                'subtech': 'Ana Python çalışma zamanı',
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
                'note': 'CLI araçlarını izole kurmak için.',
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
                'id': 'py-pyinstaller',
                'name': 'PyInstaller',
                'subtech': 'Python OneFile / OneDir EXE paketleyici',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: pyinstaller',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'pyinstaller'],
                },
                'check_cmd': ('pyinstaller',),
                'required': False,
                'note': 'Python kurulu olduktan sonra pip ile kurulur.',
            },
            {
                'id': 'py-nuitka',
                'name': 'Nuitka',
                'subtech': 'Python derleyici / portable EXE',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: nuitka',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'nuitka'],
                },
                'check_cmd': ('nuitka',),
                'required': False,
                'note': 'Python kurulu olduktan sonra pip ile kurulur.',
            },
            {
                'id': 'py-cxfreeze',
                'name': 'cx_Freeze',
                'subtech': 'Python masaüstü paketleyici',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: cx_Freeze',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'cx_Freeze'],
                },
                'check_cmd': ('cxfreeze',),
                'required': False,
                'note': 'Python kurulu olduktan sonra pip ile kurulur.',
            },
            {
                'id': 'py-briefcase',
                'name': 'Briefcase',
                'subtech': 'BeeWare Python paketleyici',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: briefcase',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'briefcase'],
                },
                'check_cmd': ('briefcase',),
                'required': False,
                'note': 'Python kurulu olduktan sonra pip ile kurulur.',
            },
            {
                'id': 'py-pyside6',
                'name': 'PySide6',
                'subtech': 'Qt 6 masaüstü GUI çatısı',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: PySide6',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'PySide6'],
                },
                'check_cmd': (),
                'required': False,
                'note': 'Python kurulu olduktan sonra pip ile kurulur.',
            },
            {
                'id': 'py-pyqt6',
                'name': 'PyQt6',
                'subtech': 'Qt 6 masaüstü GUI çatısı',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: PyQt6',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'PyQt6'],
                },
                'check_cmd': (),
                'required': False,
                'note': 'Python kurulu olduktan sonra pip ile kurulur.',
            },
            {
                'id': 'py-customtkinter',
                'name': 'CustomTkinter',
                'subtech': 'Modern Tkinter GUI çatısı',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: customtkinter',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'customtkinter'],
                },
                'check_cmd': (),
                'required': False,
                'note': 'Python kurulu olduktan sonra pip ile kurulur.',
            },
            {
                'id': 'py-flet',
                'name': 'Flet',
                'subtech': 'Python + Flutter tabanlı GUI',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: flet',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'flet'],
                },
                'check_cmd': ('flet',),
                'required': False,
                'note': 'Python kurulu olduktan sonra pip ile kurulur.',
            },
            {
                'id': 'py-kivy',
                'name': 'Kivy',
                'subtech': 'Çok platformlu Python GUI',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: kivy',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'kivy'],
                },
                'check_cmd': (),
                'required': False,
                'note': 'Python kurulu olduktan sonra pip ile kurulur.',
            },
            {
                'id': 'py-wxpython',
                'name': 'wxPython',
                'subtech': 'Yerel görünümlü Python GUI',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: wxPython',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'wxPython'],
                },
                'check_cmd': (),
                'required': False,
                'note': 'Python kurulu olduktan sonra pip ile kurulur.',
            },
        ],
    },
    {
        'id': 'javascript',
        'name': 'JavaScript / TypeScript / Electron',
        'description': 'Node.js, pnpm, Yarn, Bun, TypeScript, Vite, Electron, Electron Builder/Forge.',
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
                'id': 'js-typescript',
                'name': 'TypeScript (global CLI)',
                'subtech': 'tsc · tip denetimi',
                'winget_id': None,
                'install_spec': {
                    'manager': 'npm.cmd',
                    'label': 'npm -g: typescript',
                    'requires_cmd': 'npm',
                    'argv': ['npm.cmd', 'install', '-g', 'typescript'],
                },
                'check_cmd': ('tsc',),
                'required': False,
                'note': 'Node.js sonrası global tsc aracı olarak kurulur.',
            },
            {
                'id': 'js-electron-builder',
                'name': 'Electron Builder (global CLI)',
                'subtech': 'Electron Windows paketleme',
                'winget_id': None,
                'install_spec': {
                    'manager': 'npm.cmd',
                    'label': 'npm -g: electron-builder',
                    'requires_cmd': 'npm',
                    'argv': ['npm.cmd', 'install', '-g', 'electron-builder'],
                },
                'check_cmd': ('electron-builder',),
                'required': False,
                'note': 'Node.js sonrası global CLI olarak kurulur.',
            },
            {
                'id': 'js-electron-forge',
                'name': 'Electron Forge CLI (global)',
                'subtech': 'Electron Forge paketleme',
                'winget_id': None,
                'install_spec': {
                    'manager': 'npm.cmd',
                    'label': 'npm -g: @electron-forge/cli',
                    'requires_cmd': 'npm',
                    'argv': ['npm.cmd', 'install', '-g', '@electron-forge/cli'],
                },
                'check_cmd': ('electron-forge',),
                'required': False,
                'note': 'Node.js sonrası global CLI olarak kurulur.',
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
                'id': 'dotnet-maui',
                'name': '.NET MAUI İş Yükü',
                'subtech': 'MAUI çapraz platform masaüstü/mobil',
                'winget_id': None,
                'install_spec': {
                    'manager': 'dotnet',
                    'label': 'dotnet workload: maui',
                    'requires_cmd': 'dotnet',
                    'argv': ['dotnet', 'workload', 'install', 'maui'],
                },
                'check_cmd': (),
                'required': False,
                'note': '.NET SDK kurulduktan sonra iş yükü olarak eklenir.',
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
                'id': 'rust-tauri-cli',
                'name': 'Tauri CLI',
                'subtech': 'Tauri 2 masaüstü paketleme',
                'winget_id': None,
                'install_spec': {
                    'manager': 'cargo',
                    'label': 'cargo: tauri-cli',
                    'requires_cmd': 'cargo',
                    'argv': ['cargo', 'install', 'tauri-cli', '--locked'],
                },
                'check_cmd': ('cargo-tauri',),
                'required': False,
                'note': 'Rustup kurulu olduktan sonra cargo ile derlenerek kurulur.',
            },
            {
                'id': 'rust-trunk',
                'name': 'Trunk (WASM)',
                'subtech': 'Yew / Dioxus / WASM web derleme',
                'winget_id': None,
                'install_spec': {
                    'manager': 'cargo',
                    'label': 'cargo: trunk',
                    'requires_cmd': 'cargo',
                    'argv': ['cargo', 'install', 'trunk', '--locked'],
                },
                'check_cmd': ('trunk',),
                'required': False,
                'note': 'Rust WASM web projeleri için cargo ile kurulur.',
            },
            {
                'id': 'rust-maturin',
                'name': 'Maturin (PyO3)',
                'subtech': 'Rust → Python wheel derleyici',
                'winget_id': None,
                'install_spec': {
                    'manager': 'python',
                    'label': 'pip: maturin',
                    'requires_cmd': 'python',
                    'argv': ['python', '-m', 'pip', 'install', '--upgrade', 'maturin'],
                },
                'check_cmd': ('maturin',),
                'required': False,
                'note': 'PyO3 / Python eklenti projeleri için pip ile kurulur.',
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
                'name': 'Visual Studio Build Tools 2022 (C++ iş yükü)',
                'subtech': 'MSVC · MSBuild · Win32 · Windows SDK',
                'winget_id': 'Microsoft.VisualStudio.2022.BuildTools',
                'winget_override': VS_CPP_WORKLOAD_OVERRIDE,
                'check_cmd': ('cl', 'msbuild'),
                'required': True,
                'note': 'MSVC/MSBuild derlemeleri için C++ iş yüküyle kurulur.',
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
                'id': 'go-wails-cli',
                'name': 'Wails CLI',
                'subtech': 'Wails masaüstü proje derleme aracı',
                'winget_id': None,
                'install_spec': {
                    'manager': 'go',
                    'label': 'go install: wails',
                    'requires_cmd': 'go',
                    'argv': ['go', 'install', 'github.com/wailsapp/wails/v2/cmd/wails@latest'],
                },
                'check_cmd': ('wails',),
                'required': False,
                'note': 'Go kurulduktan sonra go install ile kurulur.',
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
                'name': 'Visual Studio Build Tools 2022 (C++ iş yükü)',
                'subtech': 'Flutter Windows C++ masaüstü derlemesi',
                'winget_id': 'Microsoft.VisualStudio.2022.BuildTools',
                'winget_override': VS_CPP_WORKLOAD_OVERRIDE,
                'check_cmd': ('cl',),
                'required': True,
                'note': 'Flutter Windows Release çıktısı için C++ iş yükü zorunludur.',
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


def is_installable(item: dict) -> bool:
    """Return True if the item can be installed via Winget or an allowlisted SDK manager."""
    if item.get('winget_id'):
        return True
    spec = item.get('install_spec')
    return isinstance(spec, dict) and spec.get('manager') in ALLOWED_MANAGERS and bool(spec.get('argv'))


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
                str(x or '') for x in (
                    item.get('name'),
                    item.get('subtech'),
                    item.get('winget_id'),
                    (item.get('install_spec') or {}).get('label'),
                    item.get('note'),
                )
            ).casefold()
        ]
        if items:
            filtered.append({**family, 'items': items})
    return filtered


def is_windows_store_stub(path: str | None) -> bool:
    """Detect Microsoft Store app-execution alias stubs that do not run real Python."""
    if not path:
        return False
    norm = path.replace('/', '\\').casefold()
    return '\\microsoft\\windowsapps\\' in norm


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences and stray carriage returns from tool output."""
    cleaned = _ANSI_RE.sub('', str(text or ''))
    if '\r' in cleaned:
        parts = [p for p in cleaned.split('\r') if p.strip()]
        cleaned = parts[-1] if parts else ''
    return cleaned.rstrip()


def is_already_installed_winget(returncode: int | None, output_text: str = '') -> bool:
    """Return True when winget reports a package is already installed/up to date."""
    if returncode in WINGET_ALREADY_INSTALLED_CODES:
        return True
    lower = str(output_text or '').casefold()
    return any(
        phrase in lower
        for phrase in (
            'already installed',
            'no available upgrade found',
            'no newer package versions are available',
            'zaten yüklü',
            'daha yeni paket sürümü yok',
        )
    )


def _read_registry_path_entries() -> list[str]:
    """Read Machine and User PATH values from Windows registry without mutating env."""
    if sys.platform != 'win32':
        return []
    entries: list[str] = []
    try:
        import winreg
        locations = (
            (winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'),
            (winreg.HKEY_CURRENT_USER, r'Environment'),
        )
        for root, subkey in locations:
            try:
                with winreg.OpenKey(root, subkey) as key:
                    raw, _ = winreg.QueryValueEx(key, 'Path')
                    if isinstance(raw, str) and raw.strip():
                        for part in raw.split(os.pathsep):
                            expanded = os.path.expandvars(part.strip().strip('"'))
                            if expanded:
                                entries.append(expanded)
            except OSError:
                continue
    except ImportError:
        return []
    return entries


def _known_sdk_bin_dirs() -> list[str]:
    """Common per-user SDK binary folders that may exist before PATH refresh."""
    home = Path.home()
    candidates = [
        home / '.cargo' / 'bin',
        home / 'go' / 'bin',
    ]
    local_app = os.environ.get('LOCALAPPDATA')
    if local_app:
        py_root = Path(local_app) / 'Programs' / 'Python'
        if py_root.is_dir():
            for child in sorted(py_root.glob('Python3*'), reverse=True):
                candidates.append(child)
                candidates.append(child / 'Scripts')
    return [str(p) for p in candidates if p.is_dir()]


def get_fresh_windows_env(base_env: dict[str, str] | None = None) -> dict[str, str]:
    """Return a copy of env with refreshed Machine+User PATH and known SDK dirs."""
    env = dict(os.environ if base_env is None else base_env)
    merged: list[str] = []
    seen: set[str] = set()
    sources = [
        *env.get('PATH', '').split(os.pathsep),
        *_read_registry_path_entries(),
        *_known_sdk_bin_dirs(),
    ]
    for entry in sources:
        item = entry.strip()
        if not item:
            continue
        key = os.path.normcase(item)
        if key not in seen:
            seen.add(key)
            merged.append(item)
    env['PATH'] = os.pathsep.join(merged)
    return env


def resolve_executable(name: str, *, env_path: str | None = None) -> str | None:
    """Resolve an executable, skipping Microsoft Store Python alias stubs."""
    search_path = env_path if env_path is not None else get_fresh_windows_env().get('PATH', '')
    if name.casefold() in ('python', 'python3', 'python.exe'):
        for directory in search_path.split(os.pathsep):
            if not directory:
                continue
            hit = shutil.which(name, path=directory)
            if hit and not is_windows_store_stub(hit):
                return hit
        # Also check Windows standard python installs directly.
        for directory in _known_sdk_bin_dirs():
            candidate = Path(directory) / 'python.exe'
            if candidate.is_file() and not is_windows_store_stub(str(candidate)):
                return str(candidate)
        return None
    return shutil.which(name, path=search_path)


def build_step_command(argv: list[str], *, env_path: str | None = None) -> list[str]:
    """Resolve argv[0] and safely wrap Windows .cmd/.bat shims via cmd.exe."""
    if not argv:
        raise ValueError('Komut listesi boş.')
    exe = resolve_executable(argv[0], env_path=env_path)
    if not exe:
        raise FileNotFoundError(argv[0])
    args = [str(a) for a in argv[1:]]
    if any(any(ord(ch) < 32 for ch in item) for item in (exe, *args)):
        raise ValueError('Komutta geçersiz kontrol karakteri var.')
    if sys.platform == 'win32' and Path(exe).suffix.casefold() in {'.cmd', '.bat'}:
        if _BATCH_UNSAFE_RE.search(exe) or any(_BATCH_UNSAFE_RE.search(a) for a in args):
            raise ValueError('Batch komutunda güvenli olmayan karakter var.')
        system_root = os.environ.get('SystemRoot', r'C:\Windows')
        cmd_exe = Path(system_root) / 'System32' / 'cmd.exe'
        if not cmd_exe.is_file():
            cmd_exe = Path(shutil.which('cmd.exe') or 'cmd.exe')
        import subprocess as _sp
        tail = _sp.list2cmdline(args)
        return [str(cmd_exe), '/d', '/s', '/c', f'""{exe}"{(" " + tail) if tail else ""}"']
    return [exe, *args]


def detect_item_status(item: dict, which: Callable[[str], str | None] | None = None) -> str:
    """Read-only PATH presence check for a prerequisite item.

    Returns one of: 'installed', 'missing', 'unknown', 'manual'.
    """
    commands = item.get('check_cmd') or ()
    if not commands:
        return 'unknown' if is_installable(item) else 'manual'
    if which is None:
        env_path = get_fresh_windows_env().get('PATH', '')
        found = any(resolve_executable(cmd, env_path=env_path) for cmd in commands)
    else:
        found = any(
            (hit := which(cmd)) and not is_windows_store_stub(hit)
            for cmd in commands
        )
    if found:
        return 'installed'
    return 'missing' if is_installable(item) else 'manual'


def detect_all_statuses(which: Callable[[str], str | None] | None = None) -> dict[str, str]:
    """Map every toolchain item ID to its detected status."""
    if which is None:
        env_path = get_fresh_windows_env().get('PATH', '')
        probe = lambda cmd: resolve_executable(cmd, env_path=env_path)
    else:
        probe = which
    return {item['id']: detect_item_status(item, which=probe) for item in iter_items()}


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


def build_toolchain_install_plan(item_ids: set[str] | list[str]) -> dict:
    """Build an ordered, validated install plan: Winget SDKs first, sub-tech CLIs second."""
    wanted = set(item_ids)
    winget_ids: list[str] = []
    seen_winget: set[str] = set()
    winget_overrides: dict[str, str] = {}
    commands: list[dict] = []
    seen_cmds: set[tuple[str, ...]] = set()

    for item in iter_items():
        if item['id'] not in wanted:
            continue
        wid = item.get('winget_id')
        if isinstance(wid, str) and PKG.fullmatch(wid):
            if wid not in seen_winget:
                seen_winget.add(wid)
                winget_ids.append(wid)
            override = item.get('winget_override')
            if isinstance(override, str) and override.strip():
                winget_overrides[wid] = override.strip()
            continue
        spec = item.get('install_spec')
        if isinstance(spec, dict) and spec.get('manager') in ALLOWED_MANAGERS:
            argv = tuple(str(arg) for arg in spec.get('argv', ()))
            if not argv or argv[0] != spec['manager'] or argv in seen_cmds:
                continue
            if any(any(ch in arg for ch in '\r\n\x00') for arg in argv):
                continue
            seen_cmds.add(argv)
            commands.append({
                'id': item['id'],
                'name': item['name'],
                'manager': spec['manager'],
                'label': spec.get('label', ' '.join(argv)),
                'requires_cmd': spec.get('requires_cmd', spec['manager']),
                'argv': list(argv),
            })

    return {
        'winget_ids': sorted(winget_ids),
        'winget_overrides': winget_overrides,
        'commands': commands,
    }


def subtech_coverage_summary() -> dict[str, int]:
    """Return counts of families, total items, Winget packages, and SDK-manager items."""
    items = iter_items()
    unique_winget = {item['winget_id'] for item in items if item.get('winget_id')}
    sdk_managed = sum(1 for item in items if not item.get('winget_id') and is_installable(item))
    return {
        'families': len(TECHNOLOGY_FAMILIES),
        'items': len(items),
        'winget_packages': len(unique_winget),
        'sdk_managed': sdk_managed,
    }
