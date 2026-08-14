# Zora Code 发布指南

> 目标：别人拿到一个链接，在终端输入 `zora` 就能运行。

## 1. 产物与命名

| 项 | 值 |
|----|----|
| 包名（PyPI） | `zora-code`（PyPI 上 `zora` 已被占用，故用 zora-code） |
| 命令名 | `zora`（`pyproject.toml` 的 `[project.scripts]` 定义） |
| 产物 | `dist/zora_code-0.1.0-py3-none-any.whl` + `tar.gz` |
| Python 要求 | `>=3.12` |

## 2. 打包（每次发版）

```bash
# 1. 改版本号：pyproject.toml 的 version，以及 src/coding_agent/__init__.py 的 __version__、cli/__init__.py 的 VERSION
# 2. 打包
python -m pip install build
python -m build
# 产物在 dist/
```

## 3. 发布渠道（三选一）

### 方案 A：PyPI 公开（标准做法，链接即安装）

```bash
python -m pip install twine
python -m twine upload dist/*
```

发布前改 `pyproject.toml` 里 `authors` / `[project.urls] Homepage` 为真实信息。

用户侧：

```bash
pip install zora-code     # 链接：https://pypi.org/project/zora-code/
zora
```

### 方案 B：GitHub Releases（免注册 PyPI，最快）

1. 把项目推到 GitHub 仓库
2. 打 tag 并创建 Release，上传 `dist/*.whl`
3. 用户一行安装（链接即 wheel 地址）：

```bash
pip install https://github.com/<用户名>/zora-code/releases/download/v0.1.0/zora_code-0.1.0-py3-none-any.whl
zora
```

### 方案 C：企业内网私有源

自建 pypiserver/devpi/Artifactory，上传 wheel 后：

```bash
pip install zora-code -i http://内网地址/simple
zora
```

## 4. 用户侧完整体验（已验证）

```bash
# 1. 安装（需 Python 3.12+，推荐 pipx 隔离环境）
pip install zora-code
# 或：pipx install zora-code

# 2. 首次运行：自动生成 ~/.zora/config.toml，提示配置 API
zora
# ⚠ 未配置 API 密钥，无法启动。请任选其一：...

# 3. 配置（二选一）
#    A. 编辑 ~/.zora/config.toml 的 [model]（base_url/api_key/model）
#    B. 环境变量 ZORA_BASE_URL / ZORA_API_KEY / ZORA_MODEL

# 4. 再次运行
zora
```

## 5. 注意事项

- 依赖（langchain/langgraph 等）由 pip 自动安装，用户无需手动处理。
- 用户必须有自己的第三方 OpenAI 兼容 API 的密钥（Zora 只是客户端）。
- 版本发布纪律：改 `version` → `python -m build` → 上传 → git tag。
- 隐私：`api_key` 存在用户自己的 `~/.zora/config.toml`（或环境变量），不会随包分发。
