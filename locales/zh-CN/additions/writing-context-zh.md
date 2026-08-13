# 中文写作上下文契约

中文写作任务统一读取 `.claude/writing-context.json`。该文件区分交互语言、稿件语言和来源语言，避免把“翻译中文稿为英文”错误解析为中文输出。

```json
{
  "schema_version": 1,
  "interface_language": "zh-CN",
  "manuscript_language": "zh-CN",
  "source_languages": ["zh-CN", "en"],
  "target_journal": null,
  "article_type": "empirical",
  "method_profile": "quantitative-observational",
  "rhetorical_profile": "general-cn-sociology",
  "length_unit": "han_chars",
  "citation_profile": "cn-author-year",
  "font_profile": "songti-times"
}
```

解析优先级：

1. 用户明确指定的输出语言；
2. 用户明确指定的目标期刊；
3. 项目配置；
4. 任务语义推断；
5. 默认值。

发生冲突时不得依靠匹配顺序静默决定，应在不阻断安全工作的前提下指出冲突并请求确认。上下游技能必须原样传播已确定的字段，不得私自改回英文默认值。
