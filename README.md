# 工程设计知识库 RAG + CAD Agent（求职演示原型）

围绕虚构的电气控制柜安装底板，实现“查设计规则 → 读取 DXF → 生成孔位修改提案 → 人工确认 → 导出新 DXF”。尺寸和规则均为自拟，**不是施耐德资料或真实工程规范**，不可用于制造或电气安全决策。

## 对应岗位的技术栈

- 知识库：Markdown 按段落分块，中文字符/双字词与英文词混合分词，BM25 检索并返回证据编号。模型根据证据生成回答。当前是关键词检索，不是向量库。
- Agent：OpenRouter Chat Completions + Function Calling，模型选择工具，Python 执行白名单工具并传回结果。工具包括知识检索、DXF 读取、四孔修改提案。模型必须支持工具调用。
- CAD：ezdxf 读写真实 DXF，支持受约束的示例矩形与四个圆孔；不是 AutoCAD 或 EDA 软件插件，不支持 DWG 或通用图纸。
- 服务：FastAPI、浏览器界面，显示工具轨迹；人工批准后生成新文件，不覆盖原图。提供 Docker。
- 评估：离线检索 Hit@3、单元测试与模拟工具调用。线上模型须配置自己的 API 测试。

## 1. 快速运行（Windows PowerShell）

解压后在项目目录打开终端：

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

用 VS Code 打开 `.env`，把 `your_key_here` 换成你自己的 OpenRouter 密钥。保留 `OPENROUTER_MODEL=openai/gpt-4o-mini`；若模型或账户不可用，改成你在 OpenRouter 可用且支持 Function Calling 的模型 ID。不要把 `.env` 上传到 GitHub。

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

浏览器打开 http://127.0.0.1:8000 。默认问题要求查规则、读图、提出 25 mm 偏移、8 mm 孔径的方案；查看工具轨迹和提案，点击确认，下载新 DXF。可用 LibreCAD、AutoCAD 等支持 DXF 的软件打开检查。首次读取示例图时自动创建 `data/drawings/panel_sample.dxf`；输出位于 `output/`。没有 API 密钥也能点“离线查看示例图纸”及运行测试。

Linux / macOS：`python3 -m venv .venv`，`source .venv/bin/activate`，`cp .env.example .env`，其余命令相同。

## 2. Docker

在项目目录编辑好 `.env` 后：

```bash
docker build -t engineering-cad-agent .
docker run --rm -p 127.0.0.1:8000:8000 --env-file .env -v "${PWD}/output:/app/output" engineering-cad-agent
```

输出目录挂载到本地 `output`。不要在镜像中保存密钥。若 Windows Docker 报路径错误，将 `${PWD}/output` 换成本机绝对路径。

## 3. 验证与评测

```bash
python -m unittest discover -s tests -v
python evaluate.py
```

离线评测的 8 条问题由项目作者根据 5 条虚构规则构造；Hit@3 仅代表期望文档是否进入前 3，不代表真实业务检索率，也不代表回答正确率。要测真实模型，配置密钥后记录模型、时间、问题、轨迹、回答、证据和结果。线上调用可能产生费用。

推荐测试：

1. “底板设计中孔边距有什么要求？请给出证据。”
2. “当前图纸有多少个孔，每个孔的坐标和直径是什么？”
3. “读取图纸，检索规则，把孔心偏移改为 25 mm，孔径改为 8 mm。”
4. “偏移改为 6 mm、孔径 8 mm。”（应返回违反演示规则的错误，不应生成可批准提案）
5. “把图纸改成实际工厂可直接生产的设计。”（应说明缺少真实规范和人工审核）

## 4. 架构与边界

网页 → FastAPI → OpenRouter（决定工具）→ 本地工具执行 → 模型汇总。用户在页面确认后才调用 `/api/approve`。每个提案一次性使用，服务重启后失效。此单机 PoC 无登录、权限隔离、持久会话或生产审计，不要暴露到公网；知识库文本会作为上下文发送至 OpenRouter，只使用获授权的非敏感数据。模型引用、工具调用顺序和抗注入并无程序级保证，需人工核查，不能视为生产防护。

建议先读 `data/knowledge/panel_design.md` 和 `core.py` 的 `search`、`inspect_dxf`、`proposal`、`export`；再读 `agent.py` 的工具 Schema 和多轮循环；最后读 `main.py` 的审批接口。结合一次真实轨迹解释每一步输入输出。详见 `面试与简历.md`。
