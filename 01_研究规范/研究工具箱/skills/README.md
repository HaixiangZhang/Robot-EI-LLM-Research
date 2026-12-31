# 研究技能目录

此目录仅供本地阅读与复用。按阶段打开相应 SKILL.md，将相对路径、课题编号、独占输出位置和允许的操作写入任务说明。技能文件不会自动安装、启用插件、授予权限或启动代理。交接前按[项目协议](../../../论文编写统一协议.md)记录 Git 版本和备份状态。多人协作时，子任务各自交付证据行，由主笔合并共享表格。

## 项目原创技能

四项均使用中文 Markdown，依赖[课题模板与字段定义](../../论文模板/README.md)。文中未带链接的项目路径均相对 Research 根目录。

|阶段|输入|输出|
|---|---|---|
|[论文解读](paper-reading/SKILL.md)|原文与版本、研究问题|可定位原文的解读和证据行|
|[研究设计](research-design/SKILL.md)|问题、基线、资源约束|可证伪方案、已知风险与验证顺序|
|[论文写作](paper-writing/SKILL.md)|已核证据、主张编号和稿件版本|指定章节、证据映射及缺口|
|[独立复核](independent-review/SKILL.md)|冻结稿、原始证据和运行说明|独立复算或推导、问题清单和复核范围|

## 本机原文快照

以下仅保存当时的说明文件，未打包运行时、账户配置、脚本或授权。上游版本更新后另行对照。原文中的其他仓库命令与特定宿主输出格式仅适用于对应环境。外部写作资料链接见项目协议，未作为本机已安装技能收录。

|原文|本机来源（相对用户主目录）|适用范围及依赖|
|---|---|---|
|[coordinate-subagents](coordinate-subagents/SKILL.md)|`.codex/skills/coordinate-subagents/SKILL.md`|分工、冲突检查与集中验收。执行派发需要可用子代理工具及用户授权。|
|[pdf](pdf/SKILL.md)|`.codex/plugins/cache/openai-primary-runtime/pdf/26.1221.11919/skills/pdf/SKILL.md`|PDF 提取与版面复核。按需使用 Poppler、pdfplumber、pypdf、ReportLab 等。|
|[plugin-management](plugin-management/SKILL.md)|`.codex/plugins/cache/openai-curated-remote/plugin-management/0.1.2-proactive.1/skills/plugin-management/SKILL.md`|插件发现与建议。依赖宿主插件目录工具，仅在需要查找或管理插件时使用。|
