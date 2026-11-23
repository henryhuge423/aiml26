# 视盘局部质量与 JustRAIGS 征象分析实施计划

> 执行者按下列任务逐项实现、验证并保存结果。可在当前会话使用 Superpowers 的 executing-plans 工作流。

**目标**　检验视盘局部图像质量能否帮助发现青光眼转诊漏判，并分析哪些已标注征象与漏判或局部失焦敏感性有关。全程使用已有参考标签和自动测量。

**实现**　先冻结自动视盘定位和配对区域，再做真实照片关联、同图局部失焦和固定名额排序。JustRAIGS 提供征象分层，视盘区域提供位置与质量测量。两条数据链可以独立运行，通过同一张照片的唯一 ID 合并。

**环境**　项目现有 Python、PyTorch、OpenCV、Pillow、pandas、NumPy、SciPy、scikit-learn 和 pytest。定位器通过独立适配层调用。

**11 月 22 日执行结论**　[完整中英文实验结果](../../progress/2026-11-22/disc-experiment-results.zh.md)已交付；[首轮训练快照](../../progress/2026-11-22/disc-experiment-startup.zh.md)保留。五阶段全部执行并形成结论：官方 Test 336 张经过关联审计，229 张用于几何验收，覆盖合格 169/229，中心误差 P90 为 0.828，几何未通过。全部 1,540 张区域测量冻结；729 张完成 17,496 次失焦变体推理；26 对真实照片及完整 773 张、78 名额排序已分析。JustRAIGS 通过已有同图证据匹配 8 张，另 2 张重复隔离；主要征象无明确缺如组，按规则关闭为描述性结果。预测视盘排序平均少捕获 1 张历史漏判，区间 −3 至 +1.67，三种子 −1、−5、+3。定位、收益与机制门槛未通过，本轮不进入独立疾病测试或裁剪／分辨率重训。25 项测试通过，全部区间和分母复核；[流水线完成状态](../../../runs/disc_quality_20261122/completion/pipeline_status.json)没有等待任务。训练仍为已审计 Chákṣu 项目 train 517 张、20 轮、340 次更新，固定 epoch20.pt；该数据源调整记录于冻结协议。

**研究依据**　[11 月 21 日研究报告](../../progress/2026-11-21/research-synthesis.zh.md) · [现有实验协议](../../progress/2026-11-21/experiment-protocol.json) · [项目数据划分](../../../data/prepared/expanded_20261113/README.md)

## 为什么做这三个对照

上次开发集对照固定疾病模型和 78 张筛查名额。仅用疾病分数平均捕获 25.7 张漏判，加综合质量分 q 捕获 25.3 张，加三项全图指标捕获 23.7 张。全图指标作为本轮对照。现有结果仍允许一种解释：局部视盘细节影响模型，但全图统计稀释了这个信号。

| 实验 | 直接回答的问题 | 能支持的结论 |
|---|---|---|
| 真实照片配对 | 全图 q 相近时，共同漏判的视盘是否更模糊？ | 真实照片中的关联 |
| 同图局部失焦 | 同样大小、同样强度的模糊放在视盘上，是否比放在别处更影响模型？ | 冻结模型对模拟局部信息损失的敏感性 |
| 固定名额排序 | 给风险排序增加局部质量信息，能否多找到漏判？ | 对新照片的回顾性错误排序增益 |

JustRAIGS 征象标签来自原始照片的转诊评定。用它分层可以问“有盘缘异常的眼底图，做局部失焦后模型分数是否掉得更多”，也可以问“共同漏判是否集中于某些征象”。征象标签本身记录的是发现了什么。定位掩膜记录的是结构在哪里。局部质量数值记录的是像素表现。这三类信息各有用途。局部失焦后的征象是否还能被专家看见、重拍是否改善转诊，仍需相应参考数据。 [JustRAIGS 官方数据说明](https://justraigs.grand-challenge.org/dataset/) · [挑战赛论文](https://doi.org/10.1109/TMI.2025.3596874)

## 数据和边界

| 输入 | 用途 |
|---|---|
| 冻结清单 `data/prepared/expanded_20261113/manifest.csv` 和 `release.json` | AIROGS-light-v2 的 `val` 767 张用于阈值、指标转换和排序拟合。`boundary` 773 张，含 380 张转诊阳性，用于评价。项目预留疾病测试继续封存。 |
| `runs/research_followup_20261121/` 和各种子预测 | 从现有核验函数读取 EfficientNet-B0（E）和 ResNet-50（R）三个匹配种子。主分析固定第 2,400 次更新。验证选中权重用于原有 78 张病例的分组及补充分析。 |
| `runs/research_followup_20261121/disc_visibility_review/analysis-key-do-not-show-readers.csv` | 26 张共同漏判、26 张 q 匹配的正确阳性、26 张阴性对照。用 `matched_case_sample_id` 恢复原有配对。该病例样本用于找机制。 |
| JustRAIGS 公开标签表 | 首先只取 9.2 MB 的 CSV。用与项目同源照片的可信匹配补充征象。项目 AIROGS-light-v2 的文件名例如 `EyePACS-TRAIN-RG-759.jpg`，实际 CSV 字段和标识格式以取得的文件为准。 |
| Chákṣu 官方测试轮廓 | 首选定位器的外部几何验证。项目现有 Chákṣu 样本来自作者的官方训练部分。使用官方测试前，仍须审计图片与已知患者关联。 |
| 本地 `data/external/papila_candidate/PAPILA.zip` | 已核实有 488 张图对应的两套视盘和视杯轮廓。项目已将 PAPILA 整来源留作测试，本轮定位开发用 Chákṣu。后续若对 PAPILA 做几何验证，先冻结定位器和评价规则，并记录其使用。 |

项目标签沿用 AIROGS 的“可转诊／无需转诊”定义。JustRAIGS 公开集均为可判读照片，公开标签里的征象主要用于阳性分层。匹配原图只增加标签，来源仍计入原来的数据角色。关联组跨 `val` 和 `boundary`、清单哈希不一致、角色不符时，停止对应阶段并记录原因。定位器的训练、选模和调整使用独立开发数据，AIROGS 的 `val`、`boundary` 和项目预留测试均排除。AIROGS-light-v2 是缩小后的发布版本，像素数指本地照片或 320×320 模型输入。

[JustRAIGS 下载页](https://zenodo.org/records/10035093) · [Chákṣu 数据说明和下载入口](https://pmc.ncbi.nlm.nih.gov/articles/PMC9898274/) · [PAPILA 原论文](https://pubmed.ncbi.nlm.nih.gov/35680965/) · [项目来源登记](../../../data/DATASETS-1106.md)

## 文件和运行约定

| 计划新增文件 | 职责 |
|---|---|
| `configs/disc_quality_20261122/protocol.json` | 输入路径、角色、检查点、几何、模糊强度、比较顺序和决策阈值。先保存并记录 SHA-256，再读开发结果。 |
| `tools/audit_justraigs_disc_20261122.py` | 输出标签匹配、冲突和分征象可用数。 |
| `tools/measure_disc_quality_20261122.py` | 定位器适配、几何验证、视盘及对照区域测量。 |
| `tools/stress_disc_20261122.py` | 固定几何、生成局部对照、调用既有模型推理。 |
| `tools/analyze_disc_quality_20261122.py` | 真实图配对、征象分层、固定名额比较及配对区间。 |
| `tests/test_disc_quality_20261122.py` | 合成输入和小清单上的回归测试。 |

四个工具统一支持 `--config`，从仓库根目录运行，默认写到 `runs/disc_quality_20261122/`。逐图匹配、掩膜、分数和数据快照保留在运行目录。每阶段写输入和输出哈希、命令、运行设备、配置版本、实际角色和样本分母。相同输入哈希可复用中间结果，变更输入时另建运行目录。最终结果若归档为主报告，依仓库规范放入当日 `docs/progress/`。

现有入口优先复用：[data_for_analysis 与组对齐](../../../tools/rehearse_proposal_review_20261116.py) · [load_seed 与检查点证据](../../../tools/analyze_research_followup_20261121.py) · [ImageRows](../../../training/data.py) · [现有退化与预测](../../../tools/evaluate_expansion_20261113.py) · [全图质量计算](../../../tools/validate_fundus_degradation_20261113.py) · [容量选择](../../../training/review_policy.py)。

下列命令从 `team_project` 根目录执行，使用项目的 Python 环境。

```powershell
$python = '.\.envs\training\python.exe'
$config = 'configs/disc_quality_20261122/protocol.json'
& $python -m pytest -q tests/test_disc_quality_20261122.py
```

## 任务 1　冻结样本并审计 JustRAIGS 标签

- [x] 在 `protocol.json` 固定疾病来源、`val` / `boundary` 角色、模型种子 `20261115, 20261116, 20261117`、重抽样和小样本抽取种子 `20261122`、第 2,400 次更新、完整清单哈希与以下各阶段的参数。由 `data_for_analysis()` 加载参考表，由 `load_seed(seed, "budget_end", val, dev)` 在全来源上核验和对齐后再筛 AIROGS。断言两个角色分别为 767 和 773 张、组无交叉。每个架构、种子分别以验证阴性分数的 95% 分位数（`method="higher"`）作为阈值，`p > t` 判阳。综合质量 q 固定为上轮的 `q_eyeq`。
- [x] 取得官方 CSV 后核对 Zenodo 公布的 MD5 `0d01181f067f57ece1e7e1f07167a78e`，保存 SHA-256 和实际列名及取值。用完整可追溯的图片标识一对一匹配本地元数据和清单。可标准化大小写、路径和扩展名，保留来源前缀与类别部分。在尚未证明 ID 命名规则前，数字尾号不得单独作为匹配依据。类别冲突、一对多、未匹配和缺失全部分开计数，已确认冲突行不进入征象分析。需要核验重编码图时复用[现有关联审计](../../../tools/audit_external_overlap_20261113.py)的证据，近似匹配候选先隔离。未知患者 ID 保持未知。
- [x] 定义接口 `join_features(project_rows, label_rows, schema) -> (joined, audit)`。输出 `justraigs_join.csv` 和 `justraigs_audit.json`，记录 `sample_id, split, related_group, source_image_id, match_status, rg_label`、各征象的三值状态及来源。依据发布字段解释构造征象值。缺失、分歧未决、阴性照片未标该征象均保留空值。对 `ANRS` 和 `ANRI` 预定义“上或下盘缘异常”。任一明确存在则为 1，两项均明确缺如才为 0，其余为空。
- [x] 验证 `test_join_requires_unique_source_identifier`（同尾号异前缀和重复 ID 均不误配）、`test_feature_missing_is_not_absent`（`1+缺失→1`、`0+缺失→缺失`、`0+0→0`）、`test_split_guard_rejects_test_and_cross_role_groups`。运行 `& $python tools/audit_justraigs_disc_20261122.py --config $config`。若 CSV 暂不可用，审计写明 `unavailable`，任务 2 至 4 继续，等待标签的仅是征象分层。第一轮工作量以标签表为限，图像压缩包只有在确需逐图核验时按需获取。

## 任务 2　校验自动定位并测量三个区域

- [x] 首选 AutoMorph 的视盘分割模块。运行前绑定代码版本、权重、许可、预处理和训练来源，将训练来源与 AIROGS 分析集、几何验证集及项目预留清单核对，隔离确认重叠或未决近似匹配。记录患者 ID 不全的比例。训练来源无法核实且可能重叠时，改用 REFUGE 官方训练轮廓开发定位器。该备用方案复用 ImageNet EfficientNet-B0，在 320×320 输入上回归归一化中心和 `log(D / 320)`，目标来自训练掩膜，推理时返回等效圆。固定训练 20 轮、种子 20261122、批量 32、AdamW（学习率及权重衰减均为 `1e-4`）、Smooth L1 损失。冻结第 20 轮权重。对所有分析图直接做定位，并保存坐标逆变换。 [AutoMorph 项目](https://github.com/rmaphoh/AutoMorph) · [AutoMorph 论文](https://pubmed.ncbi.nlm.nih.gov/35833885/) · [REFUGE 官方轮廓说明](https://refuge.grand-challenge.org/Details/)
- [x] 定义 `locate_disc(image_rgb) -> DiscLocation`。返回 `center_xy, diameter_px, mask, status`，均用未缩放文件的图像坐标。对有效视盘掩膜用面积等效直径 `D = 2 × sqrt(area / π)`，中心用掩膜质心。空掩膜、中心越界、视野为空、裁剪越界或软件失败均记录独立状态。与 `ImageRows` 使用相同的补边与缩放，把几何映射到 320×320，另存 `diameter_model_px`。
- [x] 在经过关联审计的 Chákṣu 官方测试部分验证冻结定位器，预设至少 **100 张**有完整专家轮廓的可用图。若下载不可用或审计后不足，备用定位器可在未用过的 REFUGE 官方验证集做一次几何验收，沿用同样门槛和关联审计。若没有符合这一条件的集合，记几何验收为待完成，开发照片上的局部分析仅作探索。通过标准为至少 **90%** 的验收图有定位结果，在全部验收图中至少 **90%** 的图使用边长 `2 × D_pred` 的裁剪覆盖 **95%** 以上的专家视盘面积，且成功定位图的 `中心误差 / D_expert` 第 90 百分位不超过 **0.5**。按总体和相机报告分母、失败及切边情况。
- [x] 定义 `measure_regions(image_rgb, location) -> RegionMeasurements`。在本地文件坐标中，将中心四舍五入到最近整数像素，裁剪方形边长为 `round(2 × D_pred)`。从距视盘中心 `2.25D` 和 `3D` 的八个等间隔方向找同尺寸对照，方向以正右为 0°、顺时针递增。两个裁剪都须位于图内并达到 **90%** 的视野覆盖。排除重叠候选后，选与视盘的视野中心距离差最小者，再按较短偏移、较小角度打破平局。全图保留历史补边后缩到 320×320 的算法，两个局部裁剪用同样的双线性插值缩到 128×128，再算平均亮度、绿色通道标准差和 `log(max(Laplacian 方差, 1e-12))`。在向内腐蚀后的前景掩膜上统计，避免黑边或裁剪边缘产生假清晰度。另存覆盖率与直径。对照区域缺失时保留视盘测量和失败状态。
- [x] 先验收几何，再用既有 78 张开发照片检查流水线能否运行。处理照片时只读图像与定位元数据，等完整 `val` 和 `boundary` 的指标冻结后再载入漏判分组。输出 `localization_validation.json` 与 `disc_features.csv`。后者每个角色每个 `sample_id` 仅一行，含 `related_group`、三套区域指标、几何状态和 `diameter_model_px`。
- [x] 验证 `test_padded_coordinates_round_trip`（512×384 图上下各补 64，原坐标 `(256,192)` 变成 `(160,160)`）、`test_border_or_empty_disc_is_recorded`、`test_control_regions_have_equal_size_and_do_not_overlap`。运行 `& $python tools/measure_disc_quality_20261122.py --config $config`。输出完整 1,540 行，定位或对照失败也应有行。

## 任务 3　做同图局部失焦

- [x] 定义 `apply_local_defocus(image_320, center_xy, radius_px, sigma_px) -> image_320`。在与疾病输入相同的 320×320 RGB 图上生成高斯模糊图，使用以所选区域为中心的圆形软掩膜与原图混合。两区圆的半径均为 `D`，外侧 `0.15D` 内由实到零。将两个中心映射到 320×320 后吸附到整数像素，再平移同一掩膜，保证权重总量相同。模糊强度按 320 像素尺度固定为 `sigma=1.0` 和 `2.0 px`，强档为主、弱档看方向。局部模糊前后共用原始图的定位结果，要求两块掩膜均完整落在有效视野。
- [x] 每张符合条件的图只创建四个变体（两位置 × 两强度），原图分数先复用。对合格图按 `sample_id` 排序，用固定种子无放回抽 16 张。检查六套权重的原图复跑分数，和归档预测最大绝对差须在 `1e-4` 以内。超差时停止正式推理，核查设备、模型加载和预处理。通过后对完整 `boundary` 的合格图用六个冻结权重推理。沿用同一预处理和疾病阈值，逐图保存 `sample_id, related_group, model, seed, region, sigma, score, called_positive` 到 `stress_predictions.csv`，所有不合格图及原因另存。每个架构和种子的配对仅纳入两位置都成功的图片，另报其占原人群的比例和阳／阴性分母。
- [x] 主效应在所有合格转诊阳性图上计算 `logit(p_off_disc) - logit(p_disc)`，正值表示视盘失焦使疾病分数降得更多。计算对数几率前截断到 `[1e-6, 1-1e-6]`。每个架构分别对图取均值，再对三个种子等权平均，用共享关联组抽样给区间。E 主报，R 检查方向是否一致。每个架构和种子的阳转阴分母是其中原判阳性的合格转诊阳性图，误报变化分母是合格参考阴性图。并列报告两区域实际锐度下降的配对差及区间。若实际锐度变化有明显差异，结论描述相同高斯模糊设置下的区域效应，暂缓把差异单独归因于位置。
- [x] 验证 `test_defocus_zero_is_identity`、`test_defocus_changes_only_mask_support`、`test_defocus_pair_uses_equal_geometry`。加 `test_stress_skips_missing_control_as_pair`，断言缺非视盘对照时两侧均不计入效应。运行 `& $python tools/stress_disc_20261122.py --config $config --smoke` 后再移除 `--smoke`。保存原图复跑差值和运行时间。

## 任务 4　分析真实图像、征象和固定名额收益

- [x] 定义 `analyze_matched_cases(case_key, region_features) -> dict`。按现有的 26 对 q 匹配关系分析。以 **视盘局部对数 Laplacian 方差**为主要真实图指标，在两张图均有该指标的配对上取“共同漏判减正确阳性”的均值。以完整配对为重抽样单位，共享 `related_group` 的配对合为一个抽样组。报告配对区间、完成配对数和两组定位失败数。把局部亮度、对比度、尺寸和同尺寸非视盘清晰度作为解释项。阴性对照用于看取景和指标范围。完整 `boundary` 的转诊阳性中并列报告各组清晰度和失败率，显示小样本选择的影响。
- [x] 若任务 1 有匹配数据，在全部匹配到标签的 `boundary` 阳性图中比较“上或下盘缘异常明确存在”与“两项均明确缺如”。预设两个估计量为共同漏判比例之差、任务 3 主效应之差。共同漏判复用档案中的定义，即验证选中权重下，至少两个匹配种子中 E 和 R 都判阴。按关联组给分母、差值、95% 区间。每个估计量的两组各至少 **20 个关联组**才给比较区间。否则仅列可用数和观测值。其他征象列为探索，展示原始分母和缺失率，避免按观测效果挑主征象。报告匹配与未匹配阳性的 q 和漏判比例；征象结果的适用范围是成功匹配的病例。
- [x] 定义 `rank_errors(validation, development, features, seed) -> Scores`。固定 E 的疾病调用和阈值。基线是用 `z = logit(p) - logit(t)`、`abs(z)`、`z²` 拟合的错误风险模型。计算对数几率时用任务 3 的截断规则。分别比较加入 `q_eyeq`、三项全图指标、三项视盘指标、三项非视盘指标的模型。另加 `q_eyeq` 与三项视盘指标并用的一组，检验已有 q 时局部指标的增量。每方案在 `val` 内估计缺失列的中位数、标准化参数和 `C=1` 的逻辑回归。拟合目标是 E 阈值判定的任一错误。定位失败的图保留在全部 773 张图中，测量缺失用验证中位数填补，由同一方案的风险模型统一打分。若某附加指标在验证集全缺，记录该方案不可估计。单独报告定位失败中的阳性和漏判，另做两区域均有效的对照。
- [x] 在每个种子按风险从高到低排，平分时按 `sample_id` 升序，精确取前 **78** 张。主对比为**视盘指标比仅疾病分数多找到的漏判数**。同时报告误报捕获、总错误捕获、以任一错误为正类的平均精确率，以及对全图和非视盘方案的差值。所有方案和种子使用同一组 **2,000** 次关联组配对重抽样。每次抽样在两边按抽样图数取相同的 10% 向上取整容量，再对三个固定种子取均值。各任务的 95% 重抽样区间统一取 2.5% 和 97.5% 百分位。区间描述开发样本的变异，重新训练和重新拟合的变异仍未覆盖。现有双模型在同名额下可作为补充参照，主对比仍保持 E 和疾病阈值固定。
- [x] 验证 `test_missing_roi_stays_in_773_image_denominator`、`test_validation_fit_ignores_development_features_for_imputation`、`test_equal_capacity_and_stable_ties`、`test_feature_stratum_with_fewer_than_20_groups_is_descriptive`。运行 `& $python tools/analyze_disc_quality_20261122.py --config $config`。输出 `matched_cases.json`、`feature_strata.csv`、`ranking_by_seed.csv` 和 `summary.json`，四个文件注明研究角色、纳入分母及不可评估原因。

## 任务 5　据结果决定后续投入

- [x] **核对数据完整性。** 每个阶段的 SHA-256 可重算，关键分母可从逐图记录复算。确认项目预留疾病测试推理数为 0，JustRAIGS 输入只参与征象分析。工程测试通过后，确认组重抽样能复现摘要中的区间。
- [x] **决定是否继续做排序。** 项目内建议门槛为视盘方案相对仅疾病分数在 78 张名额下平均多捕获至少 **2 张漏判**，95% 配对区间下界高于 0，三个种子均无减少，且平均少捕获的误报不超过 **1 张**。同时检查视盘是否胜过全图和非视盘对照。若与对照接近，结论限于局部特征的增量，视盘位置特异性仍待证实。几何与排序均通过后冻结规则，再进入独立测试。
- [x] **决定是否值得重训。** 先通过几何验收，再满足两个条件之一。第一，视盘排序达到上述收益门槛。第二，真实配对中漏判组清晰度较低，且同图失焦对视盘的影响更大，两项主效应的 95% 区间均支持预设方向。下一轮比较同病例、同更新预算下的全图 320、较高分辨率全图、视盘裁剪 320、同大小非视盘裁剪，另报定位失败和计算成本。仅有模拟效应时，交付冻结模型的敏感性结果。征象样本不足时，报告匹配可行性与缺失情况即可。
- [x] **交付可复核的结论。** 摘要分别写清真实图关联、模拟干预、固定名额收益、可用征象和下一步决策。用“捕获的历史漏判”描述排序结果。人工纠错或重拍后的实际收益需要另外测量。随摘要保存配置、运行命令和结果哈希。

## 实现时优先检查的五类问题

1. 同源数据重叠、类别冲突或尾号碰撞造成误匹配。任务 1 要求完整标识、一对一和角色检查。
2. 照片补边后坐标没同步，清晰度其实量到背景。任务 2 校验坐标回转、前景面积与失败处理。
3. 模糊放在视盘时修改像素更多，导致位置效应和剂量混在一起。任务 3 对两区检查相同掩膜面积、核和有效视野。
4. 定位容易的照片被优先选择，剔除困难图后效果虚高。任务 4 固定完整排序分母，并报告定位失败在漏判中的数量。
5. 未标征象被当作明确缺如，或用开发照片估计转换参数。任务 1 保留缺失，任务 4 只在验证集拟合。
