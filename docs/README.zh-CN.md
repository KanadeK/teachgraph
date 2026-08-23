# TeachGraph

[English README](../README.md)

TeachGraph 是一个离线命令行编译器：把结构化桌游规则编译成教学脚本、首轮演练、
玩家速查表和机器可读清单。它不回答规则问题，也不模拟游戏；它解决的是“怎样按正确
顺序把游戏教会”的结构问题。

## 能发现什么

- 规则依赖循环；
- 未声明或无人引入的术语；
- 同一术语被多个规则重复引入；
- 核心规则反向依赖可选/高级规则；
- 首轮演练引用未知或非核心规则；
- 玩家速查缺少提醒项。

规则既可以显式声明 `requires`，也会因为 `uses` 某个术语而自动依赖该术语的
`introduces` 规则。编译顺序因此不只是手工排序。

## 安装

从 [GitHub Release](https://github.com/KanadeK/teachgraph/releases) 下载 wheel：

```console
uv tool install ./teachgraph-0.1.0-py3-none-any.whl
teachgraph --version
```

## 快速验收

```console
teachgraph check examples/lantern-ferry.json
teachgraph build examples/lantern-ferry.json --out build/lantern --profile first-game
```

成功构建会生成且只生成：

- `teacher-guide.md`
- `player-aid.md`
- `guide.html`
- `manifest.json`

三个故意损坏的示例可验证真实失败路径：

```console
teachgraph check examples/invalid-cycle.json
teachgraph check examples/invalid-unknown-term.json
teachgraph check examples/invalid-tier-dependency.json
```

它们应分别报告 `E_DEPENDENCY_CYCLE`、`E_UNKNOWN_TERM`、
`E_TIER_DEPENDENCY`，并返回退出码 `1`。

完整输入契约见 [`docs/spec.md`](spec.md)，错误修复流程见
[`docs/failure-recovery.md`](failure-recovery.md)。

## 本地发布门禁

```powershell
$env:UV_CACHE_DIR = "$PWD\.uv-cache"
uv sync --locked
uv audit --locked
uv run python scripts/check.py
```

门禁包括 Ruff、严格 mypy、至少 90% 分支覆盖率、三种配置、确定性产物、源码包和
wheel 构建，以及在全新虚拟环境中安装 wheel 后的 CLI 验收。

许可证：[MIT](../LICENSE)。
