# 图像导航箭头编号识别测试工具

基于豆包视觉模型的桌面测试工具，用于验证模型能否根据图片中标注的箭头编号和用户自然语言需求，直接输出符合导航意图的箭头编号。

---

## 项目结构

```
Arrow-test/
├── main.py           # 程序入口
├── app.py            # Tkinter 界面
├── model_client.py   # 豆包视觉模型 API 调用
├── db.py             # SQLite 数据持久化
├── config.yaml.txt   # 模型配置（API Key、endpoint 等）
└── records.db        # 运行后自动生成，存储测试记录
```

---

## 环境要求

- Python 3.10+
- 依赖包（已通过 pip 安装）：

| 包名 | 版本 | 用途 |
|------|------|------|
| openai | 1.82.1 | 调用豆包 OpenAI 兼容接口 |
| Pillow | 11.2.1 | 图片预览 |
| pyyaml | 6.0.2 | 读取配置文件 |

---

## 快速开始

```bash
# 一键安装依赖（Windows 下可直接双击 install_deps.bat）
install_deps.bat

# 或手动安装
.venv\Scripts\activate
pip install -r requirements.txt

# 启动程序
python main.py
```

---

## 配置说明

配置文件为项目根目录下的 `config.yaml.txt`：

```yaml
model:
  provider: volcengine_ark
  base_url: https://ark.cn-beijing.volces.com/api/v3
  api_key: "your-api-key"        # 替换为实际 API Key
  endpoint: "ep-xxxxxxxx"        # 替换为实际推理接入点 ID
  request_timeout_s: 60
  max_retries: 2
  temperature: 0.3
  max_tokens: 2048
```

> ⚠️ **安全提示**：API Key 建议改用环境变量方式管理，避免明文提交到代码仓库。

---

## 使用流程

```
选择图片 → 输入语义 → 开始识别 → 查看结果 → 人工判定 → 保存记录
```

### 各步骤说明

1. **选择图片**：点击「选择图片」按钮，支持 jpg / jpeg / png 格式，选择后自动预览。图片中应提前标注好箭头及其编号。

2. **输入语义**：在输入框填写自然语言导航需求，例如：
   - `我要去左前方`
   - `往走廊正前方走`
   - `去右侧工位区`

3. **开始识别**：点击按钮后异步调用豆包视觉模型，界面不阻塞。结果区将展示：
   - **原始输出**：模型返回的完整文本
   - **解析编号**：从原始输出中提取的数字编号
   - **输出合法**：绿色「是」表示输出为纯数字，红色「否」表示包含额外内容

4. **人工判定**：
   - 选择「正确 / 错误 / 不确定」
   - 可填写人工认为正确的编号
   - 可填写备注（如「语义模糊」「方向理解错误」等）

5. **保存记录**：点击「保存记录」将本次测试写入 SQLite 数据库，历史表格同步刷新。

6. **导出 CSV**：点击「导出 CSV」将所有历史记录导出为 CSV 文件，便于后续统计分析。

---

## 数据库字段

| 字段 | 说明 |
|------|------|
| id | 自增主键 |
| timestamp | 测试时间 |
| image_path | 图片完整路径 |
| image_filename | 图片文件名 |
| user_query | 用户输入语义 |
| raw_output | 模型原始输出 |
| parsed_number | 解析后的箭头编号 |
| is_valid | 输出是否合法（1/0） |
| judgment | 人工判定结果 |
| correct_number | 人工填写的正确编号 |
| notes | 备注 |

---

## 模型输出规则

- **合法输出**：纯数字，如 `3`
- **非法输出**：包含额外文字或结构，如 `箭头编号是3`、`{"arrow_id": 3}`

非法输出同样会保存原始内容，用于分析模型格式遵守情况。

---

## 常见问题

**Q：程序启动后找不到 `records.db`？**  
A：首次运行时自动创建，无需手动建库。

**Q：调用模型超时怎么办？**  
A：调整 `config.yaml.txt` 中的 `request_timeout_s` 值，或检查网络连接。

**Q：历史记录在哪里？**  
A：保存在项目根目录的 `records.db` 文件中，重启程序后历史记录仍然存在。
