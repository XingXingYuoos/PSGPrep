<p align="center">
  <img src="assets/psgprep-social-preview.svg" width="100%" alt="PSGPrep——面向可复现睡眠分期研究的可审计 PSG 预处理工具">
</p>

<h1 align="center">PSGPrep</h1>

<p align="center"><strong>用一条可审计流水线，统一准备睡眠分期 PSG 数据。</strong></p>

<p align="center">
  <a href="https://github.com/lijinyang439-arch/PSGPrep/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/lijinyang439-arch/PSGPrep/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&amp;logoColor=white">
  <img alt="22 个数据集 profile" src="https://img.shields.io/badge/dataset_profiles-22-16A085">
  <a href="LICENSE"><img alt="Apache-2.0 许可" src="https://img.shields.io/badge/license-Apache--2.0-blue.svg"></a>
</p>

<p align="center">
  <a href="#推荐使用流程">快速开始</a> ·
  <a href="docs/dataset_profiles.md">数据集 Profile</a> ·
  <a href="docs/output_format.md">输出契约</a> ·
  <a href="VALIDATION_REPORT.md">验证证据</a> ·
  <a href="README.md">English</a>
</p>

PSGPrep 将异构多导睡眠图（PSG）与睡眠分期标注转成结构一致、过程可追踪的数组。数据集假设写进版本化 YAML profile；文件配对、通道映射、信号对齐、质量控制和 provenance 由同一个 CLI 与 Python API 执行。

它是原项目 [PSG_data_prepare](https://github.com/XingXingYuoos/PSG_data_prepare) 的工程化重写。如果 PSGPrep 帮你少维护了一套数据集专用脚本，欢迎点一个 ⭐，也让更多睡眠研究者能找到它。

## 为什么选择 PSGPrep？

| 常见风险 | PSGPrep 的处理契约 |
|---|---|
| 路径、通道和标签规则藏在一次性脚本中 | **22 个版本化 YAML profile**，数据集假设可检查 |
| 按文件列表顺序配对 PSG 与标注 | **确定性 ID 与正则配对**，所有未配对文件都会报告 |
| 数组保存后无法还原预处理选择 | **manifest、QC、provenance 与 contract hash** 随运行保留 |
| 异常被跳过，结果看起来比真实情况更干净 | **逐记录错误与严格验证**，失败不再隐身 |
| 私有源路径泄漏到共享产物 | **相对路径与可选 HMAC ID**，降低披露风险 |

流水线覆盖滤波、重采样、30 秒切窗、标签统一、对齐、标准化、序列生成、原子写入和断点续跑。当前 18 个 profile 有边界明确的真实记录 smoke-test 证据；验证范围与限制均记录在 [VALIDATION_REPORT.md](VALIDATION_REPORT.md)。

> [!IMPORTANT]
> 本仓库只包含软件与数据集 profile，不包含 PSG、标注、临床表、凭据或参与者数据。数据访问协议和引用责任仍由使用者承担。

## 安装

需要 Python 3.10 或更高版本。

```bash
git clone https://github.com/lijinyang439-arch/PSGPrep.git
cd PSGPrep
python -m pip install -e .
```

DOD 或 PhysioNet 2018 需要 HDF5 支持：

```bash
python -m pip install -e '.[hdf5]'
```

## 推荐使用流程

先查看 profile 和验证状态：

```bash
psgprep profiles
psgprep show-profile shhs1
```

只检查文件发现和配对，不读取 PSG 信号：

```bash
psgprep scan \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --details
```

如果实验要求一个文件也不能缺配对，可增加 `--require-complete-pairing`；部分公开数据快照本身存在仅 PSG 或仅标注文件，因此默认行为是明确报告、继续处理已配对记录，而不是静默删除。

确认配对结果后再预处理：

```bash
psgprep preprocess \
  --profile shhs1 \
  --input-root /path/to/shhs1/edfs \
  --annotation-root /path/to/shhs1/annotations \
  --output-root outputs/shhs1 \
  --workers 4
```

最后验证产物：

```bash
psgprep validate --output-root outputs/shhs1
```

也可以作为 Python API 复用：

```python
from psgprep import RunOptions, load_profile, run_pipeline

summary = run_pipeline(
    load_profile("shhs1"),
    signal_root="/path/to/shhs1/edfs",
    annotation_root="/path/to/shhs1/annotations",
    output_root="outputs/shhs1",
    options=RunOptions(workers=4),
)
```

若下游代码依赖旧项目的“每 20 个 epoch 一个 NPY”和整夜 `StandardScaler` 行为，可显式使用：

```bash
psgprep preprocess ... \
  --output-format both \
  --normalization recording_zscore
```

## 默认科学约定

- `epoch_seconds = 30`
- `target_sfreq = 100 Hz`
- 标签：`W=0, N1=1, N2=2, N3/N4=3, REM=4, UNKNOWN=5`
- EEG/EOG 默认带通：`0.3–35 Hz`
- 默认不标准化：`normalization = none`
- 裁掉首尾 UNKNOWN，但 record NPZ 中保留内部 UNKNOWN
- Sleep-EDF profile 额外只保留首次入睡前和末次睡眠后的各 30 分钟 Wake
- 默认每 20 个 epoch 组成一个序列，并排除含 UNKNOWN 的序列
- 默认只允许 profile 声明范围内的信号/标签长度差异

不默认标准化是有意设计：标准化属于模型和实验协议，不应在共享数据工具里静默固化。所有实际参数都会写入 `provenance.json`。

每个输出目录都绑定一个 processing-contract hash。若 profile、标准化、通道选择、序列布局、软件版本或 ID key 不同，工具会拒绝在同一目录混写；请改用新的输出目录。

## 输出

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

核心数组约定：

- record `x`: `float32 [epoch, channel, sample]`
- record `y`: `int8 [epoch]`
- sequence `x`: `float32 [sequence, epoch, channel, sample]`
- sequence `y`: `int8 [sequence, epoch]`

详细字段见 [docs/output_format.md](docs/output_format.md)。

## profile 的验证状态

- `core-tested`：profile 及对应通用逻辑已通过仓库内合成端到端测试；
- `bounded-smoke-tested`：本地快照完成全量文件配对扫描，并有一个确定性真实记录通过端到端处理与产物验证，但并非全记录审计；
- `locally-verified`：还在明确的本地数据 release 上检查过配对、EDF header、标注、对齐与输出；
- `migrated-unverified`：从旧代码迁移而来，但不能据此声称所有真实记录均已验证。

当前内置 profile 首先忠实迁移旧代码知识，并使用诚实的验证状态。正式生产前必须核对你实际下载的 release、通道语义、采样率、标注格式和异常记录。完整清单见 [docs/dataset_profiles.md](docs/dataset_profiles.md)。

## 隐私与受试者级划分

manifest 默认只记录相对路径，不记录绝对路径。私有数据建议使用：

```bash
psgprep preprocess ... \
  --hash-ids \
  --id-salt-file /secure/location/id_salt.txt
```

salt 不会复制到输出中；工具只保存 SHA-256 fingerprint，用于阻止误用另一个 salt 续跑。salt 应使用高熵随机值（例如 32 个随机字节）。假名化不等于匿名化，公开前仍需人工审计。

训练/验证/测试必须按 `subject_id` 划分，而不是按 epoch 或 sequence 划分；同一参与者的不同 visit 也应保持在同一个 split。工具记录 subject grouping，但不会替研究者决定实验划分。

## 新增数据集

复制 [examples/custom_dataset.yaml](examples/custom_dataset.yaml)，显式填写：

- PSG 与 annotation glob；
- 两端 `record_id` 正则；
- `subject_id` 正则；
- raw label 到 canonical label 的映射；
- canonical channel、候选 raw channel、参考电极和是否已完成参考；
- 滤波、对齐、UNKNOWN 与序列策略。

然后先执行 `scan`，再用少量记录验证，最后才扩大处理范围。

## 发布检查

```bash
python scripts/release_check.py
python -m build
```

发布审计会运行测试、验证全部 YAML、检查 Python 语法，并拦截常见的绝对本地路径、缓存和原始数据文件。

## 引用与许可

软件引用信息见 [CITATION.cff](CITATION.cff)。使用时还必须单独引用每个原始数据集，并在论文或补充材料中报告 `provenance.json` 中的 profile 名称、版本和 SHA-256 digest。

代码采用 Apache-2.0；该许可不覆盖任何输入或输出数据。
