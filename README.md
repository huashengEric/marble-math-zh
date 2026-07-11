# Marble · 数学知识图谱 3D(中文版)

小学数学**前置依赖知识图谱**的 3D 交互可视化:每个点是一个微课题,连线是"学这个必须先会什么"。基于 [Marble Skill Taxonomy](https://github.com/withmarbleapp/os-taxonomy) 的数学子集(503 个微课题、985 条前置依赖边),界面与正文已**机器翻译为中文**。

打开 `index.html`(双击即可,纯前端、零依赖),或访问在线版。

## 交互

- **拖拽** = 旋转视角 · **滚轮** = 缩放 · **单击节点** = 查看详情与前置链
- **双击节点** = 只保留该节点的全部前置依赖路径 · **双击空白** = 恢复
- 顶栏可按领域 / 起始年龄筛选,开关"显示名称""自动旋转""软依赖"

## ⚠️ 翻译质量声明

所有中文均为**机器翻译,未经人工校对**,仅供体验与参考,存在错误(例如 "Number bonds to 9" 被误译为"凑十")。正式使用前需教研专家审核。

## 致谢与许可(必须保留)

本仓库的数据派生自 Marble Skill Taxonomy,需按要求署名:

> Marble Skill Taxonomy (v1) · © Generative Spark, Inc. (Marble) · https://withmarble.com · licensed under **ODbL 1.0**(数据库)+ **CC BY-SA 4.0**(内容)

- **数据**(微课题 / 依赖边 / 中文翻译,即 `zh_overrides.json` 及内嵌数据):ODbL 1.0 + CC BY-SA 4.0,衍生需同许可开源并保留署名。
- **可视化代码**(`build_viz3d.py` 及页面脚本):MIT。

## 复现

`index.html` 由 `build_viz3d.py` 从 Marble 原始数据 + `zh_overrides.json` 生成:
```
python3 build_viz3d.py   # 需要 data/topics.json、data/dependencies.json(见上游 Marble 仓库)
```
