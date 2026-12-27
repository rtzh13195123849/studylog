# StudyLog · 课程学习清单

一个零第三方依赖的 Python 命令行小工具，用来记录课程任务、截止日期和完成情况。项目适合作为软件工程专业导论“作业2”的原创开源练习：代码量小、功能完整，包含测试、文档和开源许可证。

## 功能

- 添加学习任务，可选填写截止日期（`YYYY-MM-DD`）
- 查看全部任务或只查看未完成任务
- 将任务标记为已完成、重新标记为未完成
- 删除指定任务
- 查看任务总数、已完成数和完成率
- 数据保存在本地 JSON 文件，不依赖数据库和网络

## 环境要求

- Python 3.10 或更高版本
- 不需要安装任何第三方库

## 快速开始

在项目根目录打开终端：

```powershell
# 添加任务
python study_log.py add "复习离散数学第一章" --due 2026-12-30
python study_log.py add "完成程序设计的第一次上机作业"

# 查看全部任务
python study_log.py list

# 只查看未完成任务
python study_log.py list --pending

# 将编号为 1 的任务标记为完成
python study_log.py done 1

# 把已完成任务重新打开
python study_log.py reopen 1

# 查看统计
python study_log.py stats

# 删除编号为 2 的任务
python study_log.py remove 2
```

首次运行后会在项目根目录生成 `tasks.json` 保存数据。该文件属于个人数据，已写入 `.gitignore`，不会被提交到仓库。

## 运行测试

```powershell
python -m unittest discover -s tests -v
```

测试使用临时数据文件，不会修改你的 `tasks.json`。

## 项目结构

```text
StudyLog/
├─ study_log.py          # 主程序与命令行入口
├─ tests/
│  └─ test_study_log.py  # 单元测试
├─ README.md             # 项目说明
├─ LICENSE               # MIT 开源许可证
└─ .gitignore            # 忽略缓存和个人数据
```

## 设计说明

- 使用标准库 `argparse` 实现子命令，便于扩展新功能。
- 数据层与命令行层分离，核心函数可以直接被测试。
- 保存时先写入临时文件，再替换正式文件，降低异常中断造成数据损坏的风险。
- 对无效编号、重复日期格式错误等情况给出友好提示。

## 可以继续改进的方向

1. 用 `--tag` 给任务添加课程分类，并按课程筛选。
2. 支持按截止日期排序、输出逾期提醒。
3. 增加 `export` 命令，将学习记录导出为 Markdown 日报。
4. 为本项目补充更多边界测试，并尝试把改进提交到自己的分支。

## 许可证

本项目采用 [MIT License](LICENSE)，欢迎学习和修改。
