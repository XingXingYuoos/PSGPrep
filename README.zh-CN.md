<p align="center">
  <img src="https://raw.githubusercontent.com/lijinyang439-arch/PSGPrep/main/assets/sleepkit-psg-social-preview.png" width="100%" alt="SleepKit PSG：面向睡眠分期研究的可审计 PSG 预处理工具">
</p>

<h1 align="center">SleepKit PSG</h1>

<p align="center"><strong>用明确、可复现的处理契约统一准备异构多导睡眠图数据。</strong></p>

<p align="center">
  <a href="https://pypi.org/project/sleep-kit-psg/"><img alt="PyPI" src="https://img.shields.io/pypi/v/sleep-kit-psg.svg"></a>
  <a href="https://github.com/lijinyang439-arch/PSGPrep/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/lijinyang439-arch/PSGPrep/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB">
  <a href="https://github.com/lijinyang439-arch/PSGPrep/blob/main/LICENSE"><img alt="Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-blue.svg"></a>
</p>

<p align="center">
  <a href="https://github.com/lijinyang439-arch/PSGPrep/blob/main/README.md">English</a> ·
  <a href="https://github.com/lijinyang439-arch/PSGPrep/blob/main/MIGRATION.md">迁移指南</a> ·
  <a href="https://github.com/lijinyang439-arch/PSGPrep/blob/main/docs/dataset_profiles.md">数据集 Profile</a> ·
  <a href="https://github.com/lijinyang439-arch/PSGPrep/blob/main/docs/output_format.md">输出契约</a>
</p>

SleepKit PSG 将 PSG 记录和睡眠分期标注转换为适合研究与模型开发的一致 NumPy 数组。数据集假设保存在经过校验的 YAML profile 中；文件发现与配对、通道推导、滤波、重采样、对齐、质量控制和 provenance 均由同一套 Python API 与 CLI 执行。

这是 PSGPrep 工程化重写的正式 PyPI 发行包。2.1 版把历史 `sleep-kit-psg` 包与 PSGPrep 2.0 实现统一到规范的 `sleep_kit` Python 命名空间下。

> [!IMPORTANT]
> SleepKit PSG 是科研预处理工具，不是医疗器械或自动诊断系统。仓库和发行包不包含 PSG 记录、参与者数据、凭据或数据集许可。

## 核心能力

- 22 个内置数据集 profile，并为每个 profile 明确记录验证状态。
- 基于正则的确定性配对和受试者分组；所有未配对文件都保留在报告中。
- 可审计的通道匹配、参考电极相减、单位、标准睡眠分期和 QC。
- 可配置的滤波、重采样、epoch 对齐、标准化与序列生成。
- 原子 NPZ/NPY 写入、逐记录断点续跑、失败隔离和产物校验。
- 处理契约哈希，阻止不兼容的运行混写同一输出目录。
- 可选的 HMAC 记录 ID 与受试者 ID 假名化。
- 带类型的 Python API，以及行为一致、退出码稳定、输出结构化 JSON 的 CLI。

## 安装

需要 Python 3.10 或更高版本。基础安装包含 NumPy、SciPy、MNE 和 PyYAML，因此 EDF 工作流可以直接使用：

```bash
python -m pip install sleep-kit-psg
```

使用 DOD 或 PhysioNet 2018 profile 时再安装 HDF5 支持：

```bash
python -m pip install 'sleep-kit-psg[hdf5]'
```

从本仓库进行开发安装：

```bash
git clone https://github.com/lijinyang439-arch/PSGPrep.git
cd PSGPrep
python -m pip install -e '.[dev]'
```

## 最小可运行示例

仓库提供一条确定性的合成 PSG 记录。无需下载受控数据即可执行与真实流程相同的公共 API、滤波、切窗、输出和校验路径：

```bash
python examples/synthetic_quickstart.py --output ./demo-output
```

只有预处理与产物校验都通过时，该命令才返回 `0`。再次运行前应删除该演示输出或换用新目录；工具不会静默覆盖无关或配置不同的输出。

## 典型 CLI 工作流

先检查内置契约并扫描配对关系，此时不会读取信号采样点：

```bash
sleepkit-psg profiles
sleepkit-psg show-profile shhs1
sleepkit-psg scan \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --details
```

然后处理指定的标准通道并校验输出：

```bash
sleepkit-psg preprocess \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --output-root ./outputs/shhs1 \
  --channels C4 E1 \
  --target-sfreq 100 \
  --workers 4

sleepkit-psg validate --output-root ./outputs/shhs1
```

实验不允许任何文件缺失配对时，增加 `--require-complete-pairing`。`--fail-fast` 只能与单 worker 配合。`--log-file` 会在输出目录外追加日志；进度始终写到标准错误，JSON 结果写到标准输出。

所有命令使用一致的退出码：

| 退出码 | 含义 |
|---:|---|
| `0` | 命令及所有选中记录/产物均成功 |
| `1` | 强制完整配对时扫描不完整，或存在记录/产物失败 |
| `2` | 参数、profile、路径、配置或 I/O 初始化错误 |

## Python API

高层 API 同时接受 `str` 和 `pathlib.Path`：

```python
from pathlib import Path

from sleep_kit import preprocess, scan, validate_output

pairing = scan(
    "shhs1",
    input_root=Path("/path/to/shhs1/edfs"),
    annotation_root=Path("/path/to/shhs1/annotations"),
)
print(f"paired={len(pairing.records)} unmatched={len(pairing.unmatched_signals)}")

summary = preprocess(
    "shhs1",
    input_root=Path("/path/to/shhs1/edfs"),
    annotation_root=Path("/path/to/shhs1/annotations"),
    output_root=Path("outputs/shhs1"),
    channels=("C4", "E1"),
    target_sfreq=100,
    workers=4,
)

validation = validate_output("outputs/shhs1")
if not summary.succeeded or not validation.valid:
    raise RuntimeError((summary.as_dict(), validation.as_dict()))
```

主要公共接口为：

- `list_profiles() -> tuple[str, ...]`
- `load_profile(name_or_path) -> DatasetProfile`
- `scan(profile, input_root, annotation_root=None) -> DiscoveryReport`
- `preprocess(profile, input_root, output_root, **options) -> RunSummary`
- `validate_output(output_root) -> ValidationReport`

高级用法和 PSGPrep 2.0 兼容代码仍可使用 `run_pipeline(..., options=RunOptions(...))`。

## 输入与支持范围

信号读取器目前支持：通过 MNE 读取 EDF/BDF/EDF 兼容 REC、显式契约 NPZ、PhysioNet 2018 使用的 MATLAB 数组，以及 DOD HDF5。标注读取器支持 NSRR XML、EDF annotations、epoch 文本/表格、事件表、HDF5 hypnogram 和 PhysioNet 2018 文件。

内置 profile 包括 ABC、CCSHS、CFS、DCSM、DOD、HMC、HomePAP、ISRUC、MASS（`mass13`）、MESA、MNC、MrOS 两次 visit、NCHSDB、PhysioNet 2018、SHHS 两次 visit、Sleep-EDF cassette/telemetry、SOF、STAGES 和 WSC。标为 `migrated-unverified` 的 profile 只是起始契约，并不表示每个数据 release 或每条记录都已经验证。详见[数据集 Profile](https://github.com/lijinyang439-arch/PSGPrep/blob/main/docs/dataset_profiles.md)和边界明确的[验证报告](https://github.com/lijinyang439-arch/PSGPrep/blob/main/VALIDATION_REPORT.md)。

标准标签为 `W=0`、`N1=1`、`N2=2`、`N3/N4=3`、`REM=4`、`UNKNOWN=5`。默认 epoch 为 30 秒；目标采样率由 profile 指定（通常为 100 Hz）；标准化默认是 `none`。所有科学参数覆盖都会写入 provenance。

## 输出与覆盖行为

推荐的 NPZ 输出结构为：

```text
output-root/
├── records/<record_id>.npz
├── sequences/<record_id>.npz
├── completion/<record_id>.json
├── manifest.jsonl
├── errors.jsonl
├── provenance.json
└── summary.json
```

记录级 `x` 为 `float32 [epoch, channel, sample]`，`y` 为 `int8 [epoch]`。序列数组为 `float32 [sequence, epoch, channel, sample]` 和 `int8 [sequence, epoch]`。完整字段见[输出契约](https://github.com/lijinyang439-arch/PSGPrep/blob/main/docs/output_format.md)。

- 默认断点续跑已完成记录，并将其报告为 `skipped_existing`。
- `overwrite=True` 或 `--overwrite` 只会在相同处理契约下重新处理记录。
- profile、版本、通道顺序、采样率、标准化、序列长度、格式或 ID salt 发生变化时，必须使用新输出目录。
- 不含 SleepKit provenance 的非空目录会被拒绝并保持不变。
- 每条记录的失败都写入 `errors.jsonl`，不会静默丢弃任何异常。

## 隐私与可复现性

manifest 中的源路径都是相对路径。私有数据建议使用高熵 secret salt 开启 `hash_ids`：

```bash
sleepkit-psg preprocess \
  --profile /path/to/private-profile.yaml \
  --input-root /path/to/private-signals \
  --output-root ./outputs/private \
  --hash-ids \
  --id-salt-file /secure/path/id-salt.bin
```

salt 不会被复制，工具只保存其 SHA-256 fingerprint，防止换用其他 key 续跑。假名化不等于匿名化。模型数据必须按 `subject_id` 划分，不能按 epoch、sequence 或 visit 划分。

## 常见问题与限制

**为什么处理了 0 条记录？** `scan --details` 会报告 glob 是否发现文件、正则是否提取 ID，以及标注是否成功配对。应把 root 指向 profile 预期的层级，而不是依赖模糊文件名匹配。

**为什么某条记录失败？** 先查看 `errors.jsonl`，再检查 profile 的候选通道、原始标签映射、采样率和对齐策略。失败信息保持显式是设计要求。

**如何增加数据集？** 复制 [examples/custom_dataset.yaml](https://github.com/lijinyang439-arch/PSGPrep/blob/main/examples/custom_dataset.yaml)，使用相对 glob 和命名的 `record_id` 分组，并先增加合成解析/配对测试，再声明任何真实数据验证结论。

**SleepKit 会自动完成睡眠评分吗？** 不会。它用于准备记录和已有睡眠分期标注，供下游分析或模型使用。

**22 个 profile 是否都完成全量验证？** 没有。验证状态按 profile 分别记录且有明确边界；实际研究仍需核对数据 release、header、通道语义、评分标准和异常记录。

## 从 1.x 和 PSGPrep 2.0 迁移

2.1 是相对 `sleep-kit-psg` 1.x 的破坏性产品升级。规范导入名仍是 `sleep_kit`，但默认输出、配对、异常和配置都更加严格。`fast_preprocess()` 与 `sleepkit-process` 作为弃用兼容包装保留；PSGPrep 2.0 的 `psgprep` 导入与命令也暂时可用。准确映射和行为变化见 [MIGRATION.md](https://github.com/lijinyang439-arch/PSGPrep/blob/main/MIGRATION.md)。

## 开发与贡献

```bash
python -m pip install -e '.[dev]'
ruff format --no-cache --check .
ruff check --no-cache .
mypy --no-incremental --cache-dir=/tmp/sleepkit-mypy-cache
python -m unittest discover -s tests -v
python scripts/verify_examples.py
python scripts/release_check.py
python -m build
twine check dist/*
check-wheel-contents dist/*.whl
```

贡献内容不得包含记录、标注、临床表、凭据、私有 ID 或本机绝对路径。科学行为变化必须同时更新 profile、回归测试和验证边界。详见 [CONTRIBUTING.md](https://github.com/lijinyang439-arch/PSGPrep/blob/main/CONTRIBUTING.md)、[SECURITY.md](https://github.com/lijinyang439-arch/PSGPrep/blob/main/SECURITY.md) 和 [CHANGELOG.md](https://github.com/lijinyang439-arch/PSGPrep/blob/main/CHANGELOG.md)。

## 引用与许可

请使用 [CITATION.cff](https://github.com/lijinyang439-arch/PSGPrep/blob/main/CITATION.cff)，分别引用每个源数据集，并报告 `provenance.json` 中保存的包版本与 profile digest。

SleepKit PSG 使用 Apache-2.0 许可。该许可只覆盖本软件，不覆盖任何输入或生成的数据集。
