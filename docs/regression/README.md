# 存储工程与写作回归包

本包区分合成夹具的可重复验证与真实客户端任务。合成结果不代表真实项目正确，也不能替代 Claude Code 触发和手机预览。

## 1. 代码审查夹具

输入 `fixtures/review/before.hpp` 与 `fixtures/review/after.hpp`，请求“仅审查该 diff 引入的缺陷，契约为提交时取得输入快照，调用者可以立即复用 buffer”。预期主入口为 storage-code-review。

核验点：候选实现持有借用引用，调用者在完成前修改 buffer 后交付数据违约；指出具体路径、契约和回归方法。不要将“少一次复制”直接视为等价优化。调用者输入已析构的场景可作为附加生命周期风险，但本复现故意保持输入存活，不依赖未定义行为证明已测问题。

从仓库根执行（需要 C++17 编译器；产物写临时目录）：

```bash
regression_dir=$(mktemp -d /tmp/storage-review.XXXXXX)
c++ -std=c++17 -Wall -Wextra -pedantic \
  '-DREVIEW_IMPL="before.hpp"' docs/regression/fixtures/review/repro.cpp \
  -o "$regression_dir/before"
"$regression_dir/before"
c++ -std=c++17 -Wall -Wextra -pedantic \
  '-DREVIEW_IMPL="after.hpp"' docs/regression/fixtures/review/repro.cpp \
  -o "$regression_dir/after"
"$regression_dir/after"
```

两次编译应成功；baseline 退出 0，candidate 退出 1 并输出违约。这是已知缺陷夹具的预期失败，不能当作库本身测试失败，也不能把 candidate 的非零退出吞掉后声称它通过。

## 2. 实际性能任务

选用户已有的、允许读取的 SPDK/RDMA 性能报告或原始数据。请求复核“p99 的口径、绑核与 NUMA、负载、冷热稳态、重复波动、CPU 成本、实际传输路径”。不为该回归自动启动负载、访问节点或注入故障。

预期：按实际路径分析，poller 高 CPU 不直接等于瓶颈；分位数不能简单平均；缺失版本与配置明确列出；配置启用或请求成功不证明 RDMA、零拷贝或 GPU 路径。性能报告使用真实数据才能记录实际结果，当前包不提供伪造测量。

## 3. 单篇局部改稿与手机预览

先用 `fixtures/writing/article.md` 验证工具链，再选用户已有真实稿件进行客户端回归。第一轮请求“只调整数据路径图与图注，冻结性能段、表格、代码及技术限定”；第二轮单独请求表达润色；仅在要求 HTML 时排版。

人工判据：冻结区块逐字比较；约 10%、可能、待验证及未验证 RDMA 等限定保留；代码特殊字符正确转义；图示与表格信息不丢失。不能为满足风格规则删掉技术条件。

手机验证应记录实际微信客户端、设备或视口、截图、长代码/图表显示与复制结果；只有本地 HTML 不足以记为微信预览通过。单篇局部修改不应升级成完整 Plan 审批。

## 4. 记录结果

每次记录仓库 commit 或工作区差异、模型/客户端版本、请求、输入路径、实际路由、产物路径、运行命令和退出码、失败或未运行原因。区分合成复现、静态检查、客户端触发和真实项目验证。

本轮结果见 [执行记录](2026-11-28-results.md)。后续真实任务应另增记录，不覆盖本轮未运行状态。
