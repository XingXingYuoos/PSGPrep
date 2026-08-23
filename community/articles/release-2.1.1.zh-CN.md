# 发布文章草稿：SleepKit PSG 2.1.1

状态：未发布。Release、CI 和 PyPI 均成功后才能补链接。

2.1.1 先处理一个容易在 Windows 暴露的问题：CLI 写日志时创建的文件 handler 会在 `main()` 返回前关闭，调用前的包日志状态也会恢复。测试会在预处理结束后立刻删除日志文件和目录，同时确认宿主程序的 root logger 没有被重配。

安装检查不再依赖源码仓库：

```bash
python -m pip install sleep-kit-psg
sleepkit-psg demo --output sleepkit-demo
```

demo 在本机生成确定性的 EEG/EOG 信号，产出 20 个 epoch 和 1 个序列，再独立检查 NPZ。预处理或验证任一失败，命令都不会返回成功。整个过程不访问网络。

文档也改成从可运行任务出发。README 只负责让新用户安装和完成第一条处理，API、CLI、profile、输出、验证和迁移分别放到查阅页。新增的 Sleep-EDF 教程实际下载并处理了公开的 `SC4001`：1 条成功配对，841 个 epoch，42 个序列，产物验证通过。这个结果只覆盖该记录。当前仍是 18 个 profile 有历史单记录 smoke test，4 个只有迁移规则，没有真实记录验证。

候选发布流程使用 PyPI Trusted Publishing。版本标签触发 Ubuntu/Windows Python 矩阵；wheel 和 sdist 只构建一次，同一份文件用于 GitHub Release 与 PyPI。维护者仍需先配置 GitHub 的 `pypi` environment 和 PyPI Trusted Publisher，否则工作流不能发布。

Release 链接：发布后填写

PyPI 链接：发布后填写

剩余边界：从最终验证报告复制，不能提前填写
