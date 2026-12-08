![SleepKit PSG — 可审计的多导睡眠图预处理流水线](assets/hero-banner.svg)

[![CI](https://img.shields.io/github/actions/workflow/status/XingXingYuoos/PSGPrep/ci.yml?style=flat&label=CI&labelColor=1D1D1F&color=0071E3)](https://github.com/XingXingYuoos/PSGPrep/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/badge/PyPI-sleep--kit--psg-0071E3?style=flat&labelColor=1D1D1F)](https://pypi.org/project/sleep-kit-psg/)
[![Python](https://img.shields.io/badge/Python-3.10%20--%203.14-3A3A3C?style=flat&labelColor=1D1D1F)](pyproject.toml)
[![Profiles](https://img.shields.io/badge/Profiles-22%20Cohorts-3A3A3C?style=flat&labelColor=1D1D1F)](docs/dataset_profiles.md)
[![License](https://img.shields.io/badge/License-Apache--2.0-3A3A3C?style=flat&labelColor=1D1D1F)](LICENSE)

[English](README.md) / **简体中文**

SleepKit PSG 把 PSG 记录和人工睡眠分期标注整理为经过检查的 NumPy 数组，供可复现睡眠分期研究使用。

```bash
python -m pip install sleep-kit-psg
sleepkit-psg demo --output sleepkit-demo
```

这条 demo 不下载数据，运行成功时输出：

```json
{
  "output": "sleepkit-demo",
  "processed_records": 1,
  "total_epochs": 20,
  "total_sequences": 1,
  "valid": true
}
```

> **证据边界说明**：demo 只能证明安装、预处理链路和产物结构正常，不能证明临床正确性。现有真实数据证据是 18 个 profile 各一条记录的有限 smoke test；`dcsm`、`dod`、`mass13`、`wsc` 尚为 `migrated-unverified`。本工具不是医疗器械。

---

## 用自己的数据开始

先看文件是否按预期配对。`scan` 不读取信号采样点：

```bash
sleepkit-psg scan \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --details
```

确认未配对文件和受试者 ID 后，再运行预处理：

```bash
sleepkit-psg preprocess \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --output-root outputs/shhs1 \
  --channels C4 E1 \
  --target-sfreq 100 \
  --workers 4

sleepkit-psg validate --output-root outputs/shhs1
```

进度和错误写到标准错误，结果 JSON 写到标准输出。退出码 `0` 表示成功，`1` 表示任务完成但存在记录或产物失败，`2` 表示参数、路径或配置不能启动任务。

## 它解决哪些问题

- 文件配对规则写在 YAML profile 中，不依赖模糊文件名猜测。
- 按用户给出的顺序选择 EEG、EOG、EMG 和参考通道，并记录实际来源与相减操作。
- 统一执行滤波、重采样、epoch 对齐、标签映射、标准化和序列切分。
- 以原子方式写入 NPZ/NPY，并保留 QC、provenance、完成标记和逐记录错误。
- 不允许输入输出目录重叠，不接管来源不明的非空目录，也不把不同处理契约混在一起。

EDF/BDF/REC 由 MNE 读取。DOD、PhysioNet 2018 等 HDF5 流程需要额外安装：

```bash
python -m pip install 'sleep-kit-psg[hdf5]'
```

## 按任务查文档

| 你要做的事 | 文档 |
|---|---|
| 安装并完成第一条处理 | [入门流程](docs/getting_started.md) |
| 查 CLI 参数、日志和退出码 | [CLI 参考](docs/cli.md) |
| 在 Python 中批量调用 | [Python API](docs/python_api.md) |
| 选择或编写 profile | [数据集 profile](docs/dataset_profiles.md) |
| 跑一条公开 Sleep-EDF 记录 | [公开数据教程](docs/tutorial_sleep_edf.md) |
| 把序列送入下游模型 | [下游加载](docs/downstream_loading.md) |
| 核对数组字段和目录结构 | [输出格式](docs/output_format.md) |
| 理解测试覆盖和科学边界 | [验证说明](docs/validation.md) |
| 迁移旧调用 | [迁移指南](MIGRATION.md) |
| 排查常见问题 | [FAQ](docs/faq.md) |

新代码只使用三个固定名称：PyPI 发行名 `sleep-kit-psg`、Python 包 `sleep_kit`、命令 `sleepkit-psg`。

## 参与开发

```bash
git clone https://github.com/XingXingYuoos/PSGPrep.git sleepkit-psg
cd sleepkit-psg
python -m pip install -e '.[dev]'
python scripts/release_check.py
```

修改通道、标签、对齐或过滤规则时，必须补合成回归测试，并说明真实数据验证到了哪一步。仓库不得包含 PSG、标注、临床表、参与者 ID、凭据、salt 或私有路径。完整要求见 [CONTRIBUTING.md](CONTRIBUTING.md)。

引用软件时使用 [CITATION.cff](CITATION.cff)，同时单独引用原始数据集。代码采用 [Apache-2.0](LICENSE) 许可，数据集授权不在此许可范围内。
