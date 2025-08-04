# 使用Gemini模型的设置指南

## 前提条件

1. 您需要有一个有效的Google AI Studio API密钥（Gemini API Key）
2. 如果您还没有，请访问 [Google AI Studio](https://aistudio.google.com/) 创建一个账户并获取API密钥

## 设置步骤

### 1. 设置环境变量

在运行程序之前，您需要设置GEMINI_API_KEY环境变量。有两种方法：

#### 方法一：临时设置环境变量（仅当前终端会话有效）

```bash
export GEMINI_API_KEY="your_gemini_api_key_here"
```

#### 方法二：在.env文件中设置（推荐）

编辑项目根目录下的.env文件，确保其中包含以下行：

```
GEMINI_API_KEY=your_gemini_api_key_here
```

将`your_gemini_api_key_here`替换为您的实际API密钥。

### 2. 运行程序

现在您可以使用以下命令运行程序：

```bash
# 使用run.sh脚本
./run.sh

# 或者使用Python直接运行
python launch_ninja.py
```

两种方法都会使用gemini-2.0-flash模型，因为我们已经在配置文件中设置了默认模型。

## 故障排除

如果遇到以下错误：

```
openai.AuthenticationError: Error code: 401 - {'error': {'message': 'Incorrect API key provided...
```

请检查：

1. 您是否正确设置了GEMINI_API_KEY环境变量
2. API密钥是否有效
3. 您的网络连接是否正常

## 注意事项

- Gemini API可能有使用限制和费率限制，请查阅Google的文档了解详情
- 确保您的.env文件不会被提交到版本控制系统中（它已经在.gitignore中被排除）