# 🛠️ Dev Tools & Extensions — EoS Developer Integrations

[![VSCode](https://img.shields.io/badge/VS_Code-Extension-blue?logo=visualstudiocode)]()
[![JetBrains](https://img.shields.io/badge/JetBrains-Plugin-purple?logo=jetbrains)]()
[![Vim](https://img.shields.io/badge/Vim-Plugin-green?logo=vim)]()

**IDE extensions, editor plugins, and developer tool integrations for the EoS ecosystem.**

Bring EoS tools directly into your development workflow across VS Code, JetBrains, Vim/Neovim, and more.

---

## 📦 Dev Tools (14 Developer Extensions)

| Tool | Description | VS Code | JetBrains | Vim/Neovim | Status |
|------|-------------|---------|-----------|------------|--------|
| **ebot** | AI coding assistant | ✅ Sidebar + inline | ✅ Tool window | ✅ Plugin | 🔲 Planned |
| **enote** | Code notes & snippets | ✅ Panel | ✅ Tool window | ✅ Buffer | 🔲 Planned |
| **epdf** | PDF/doc viewer in IDE | ✅ Custom editor | ✅ Tab | — | 🔲 Planned |
| **efiles** | Advanced file explorer | ✅ Tree view | ✅ Tool window | ✅ NERDTree-like | 🔲 Planned |
| **eviewer** | Binary/hex viewer | ✅ Custom editor | ✅ Tab | ✅ xxd integration | 🔲 Planned |
| **eserial** | Serial port monitor | ✅ Terminal panel | ✅ Tool window | — | 🔲 Planned |
| **etools** | Dev utility toolkit | ✅ Command palette | ✅ Actions | ✅ Commands | 🔲 Planned |
| **essh** | SSH manager in IDE | ✅ Remote SSH ext | ✅ Remote dev | — | 🔲 Planned |
| **eftp** | FTP/SFTP file transfer | ✅ Explorer panel | ✅ Tool window | — | 🔲 Planned |
| **erunner** | Task/script runner | ✅ Task provider | ✅ Run configs | ✅ :make | 🔲 Planned |
| **eslice** | Image slicer for assets | ✅ Custom editor | ✅ Tool window | — | 🔲 Planned |
| **ezip** | Archive browser in IDE | ✅ Custom editor | ✅ Tab | — | 🔲 Planned |
| **econverter** | Data format converter | ✅ Command palette | ✅ Actions | ✅ Commands | 🔲 Planned |
| **etimer** | Pomodoro/focus timer | ✅ Status bar | ✅ Widget | ✅ Status line | 🔲 Planned |

---

## 🏗️ Architecture

```
dev-tools/
├── README.md
└── [tool]/
    ├── vscode/                    # VS Code extension
    │   ├── package.json
    │   └── src/extension.ts
    └── jetbrains/                 # JetBrains plugin (descriptor only)
        └── plugin.xml
```

## 🚀 Quick Start

```bash
# VS Code extension development
cd dev-tools/ebot/vscode
npm install && npm run compile
# Press F5 in VS Code to launch Extension Development Host
```

The JetBrains plugins cannot be built yet: only `plugin.xml` is in the repository,
without a Gradle build or sources. The Vim/Neovim plugins are planned and have no
files yet.

## 📤 Distribution

| IDE | Format | Store |
|-----|--------|-------|
| VS Code | `.vsix` | VS Code Marketplace / Open VSX |
| JetBrains | `.jar` / `.zip` | JetBrains Marketplace |
| Vim/Neovim | Git repo | vim-plug / lazy.nvim / packer |
| Sublime Text | `.sublime-package` | Package Control |

## 📄 License

[Apache License 2.0](../LICENSE)
