# Paper Agent Windows 便携版

## 开始使用

1. 把整个文件夹解压到可写目录，例如 `D:\Apps\AgentWorkbench`。不要放在 Program Files 等只读位置。
2. 双击 `AgentWorkbench.exe`。不要只复制 EXE：`_internal`、`config`、`schemas`、`prompts`、`behaviors`、`templates`、`assets` 必须和它放在一起。
3. 首次启动会在 EXE 旁边创建 `data` 文件夹，以及空白的个人画像和知识框架。请先编辑：
   - `data\results\1profile\current.json`
   - `data\results\2knowledgeframework\knowledge.txt`
4. 导入 PDF，输入学习要求。首次发送时填写自己的 OpenAI API Key，它保存在 `config\.env.local`。

首次启动、首次解析 PDF（可能需要下载解析模型）和加载大型依赖时会比较慢。

## 费用与数据

- 模型调用发往 OpenAI 官方 API，按你的账号单独计费，需要联网。
- 你的数据只保存在本机：学习数据在 `data`，解析模型缓存在 `.cache`，临时文件在 `tmp`。程序不写入这个文件夹之外的固定路径。
- 本发布包不包含任何人的 API Key、画像、论文或聊天记录。

## 更新程序

更新前先备份 `data`、`config\.env.local` 和 `.cache`（可选，可避免重新下载模型）。解压新版本后，把它们放回原位置。不要用新包的空白数据覆盖自己的资料。

## 安全提示

本程序未进行代码签名，Windows 可能提示“未知发布者”。请只从项目的 GitHub Releases 页面下载：https://github.com/WeiyaoYang/paper-agent/releases

当前只提供 Windows x64 版本。

使用说明：https://github.com/WeiyaoYang/paper-agent/blob/main/docs/user-guide.md
许可证：MIT（见 LICENSE.txt）
