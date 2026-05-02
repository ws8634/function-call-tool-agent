# Function Call Tool Agent

这是一个用于 AI 模型工具调用演示的 Python 项目。

装依赖敲 pip install -r requirements.txt。跑全测敲 python -m unittest discover -v tests。跑演示敲 python main.py。

## 功能特性

- **工具模块**：包含三个预设工具
  - `calculate`：算术运算工具，带字符和长度限制
  - `read_file`：文件读取工具，限制在指定根目录
  - `search`：占位检索工具

- **模型模块**：两档模型
  - 离线桩模型：回答内容写死，无需网络
  - 真实模型：从环境变量读取密钥和地址

- **命令行**：
  - 无参数：运行桩演示
  - `--export-schema`：导出工具 schema
  - `-m "消息"`：自定义第一条用户消息
  - `--real`：使用真实模型 API

## 演示输出示例

```
[最终回复] 您好！我是一个演示用的 AI 助手。我可以帮您执行一些基本任务，比如计算数学表达式、读取文件内容或者进行简单的搜索。请告诉我您需要什么帮助？
```

触发工具调用时的输出：

```
[工具调用 ✓] calculate: 成功，结果=300
[最终回复] 我已经帮您处理了工具调用。工具 'calculate' 执行成功，结果: 300

这是一个离线桩模型的演示响应，实际使用时可以根据真实模型的输出进行定制。
```

## 环境变量

使用真实模型时需要设置：
- `OPENAI_API_KEY` 或 `MODEL_API_KEY`：API 密钥
- `OPENAI_BASE_URL` 或 `MODEL_BASE_URL`：API 基础地址
- `MODEL_NAME`：模型名称（可选，默认 gpt-3.5-turbo）
