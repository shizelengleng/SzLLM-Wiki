# Windows 桌面构建

在 windows 目录构建。桌面组件改编自 [LearnHarness](https://github.com/amosblomqvist/learnharness/tree/622523f4218b497073d8c6b2aa4e64eb75b3e7b7)，保留 desktop/LICENSE。改动包括本地课程桥接、阅读与答疑面板、桌面主题及打包入口。独立 Skill 位于上一级，另见根目录 LICENSE。运行时与依赖保留各自许可。

1. 使用 Windows x64、Node 24、Python 3.14 和 NSIS 3。将 Electron 44.9.3 Windows x64 发行内容解压到 runtime/bin，使该目录直接包含 electron.exe。使用干净环境，安装 pymupdf、pillow、python-pptx、python-docx、typing_extensions、xlsxwriter、lxml。
2. 在 PowerShell 运行以下命令。每次使用空目录。后续升级如需清除废弃文件，把上一版可信的 uninstall.nsh 放在 dist 下。

    $out = Join-Path $PWD 'dist-release'
    py -3.14 -X utf8 package-desktop.py --output $out
    makensis /V2 "/DBUILD=$out" Desktop.nsi
    Get-FileHash "$out\SzLLM-Wiki-Desktop-x64.exe" -Algorithm SHA256

3. 隔离安装测试要另用输出目录构建，编译时增加 /DISOLATED，禁止发布隔离包。核对 files.sha256。面板回归时设置 TEST_BUILD 指向 win64 或隔离安装根，TEST_COURSE 指向一份测试工作区副本，用该包 runtime/bin/electron.exe 运行 verify-pins.cjs，检查 pins-test.log 最后一行为 ["PASS"]。截图与日志含课程内容，不要提交。

发布前请查阅[桌面维护与版本保留规则](../docs/desktop-maintenance.md)。
