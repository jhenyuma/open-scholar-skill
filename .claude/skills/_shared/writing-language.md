# Writing Language Resolver

Loaded by `scholar-write` and `scholar-polish` in Step 0.

## Priority

1. `$ARGUMENTS` contains `lang:zh` / `lang:en` / `中文` / `英文` (case-insensitive for `lang:`)
2. Project file `.claude/writing-lang.json` field `language` (`zh`|`en`)
3. Default: `en`

## Project config shape

```json
{
  "language": "zh",
  "target_journals": ["社会学研究", "社会"]
}
```

## Bash resolver (eval this block)

```bash
# writing-language.md — resolve WRITING_LANG
WRITING_LANG="en"
WRITING_LANG_SOURCE="default"
_ARGS_LC="$(printf '%s' "${ARGUMENTS:-}" | tr '[:upper:]' '[:lower:]')"
if printf '%s' "$_ARGS_LC" | grep -Eq '(^|[^a-z])lang:zh([^a-z]|$)|中文'; then
  WRITING_LANG="zh"
  WRITING_LANG_SOURCE="arg"
elif printf '%s' "$_ARGS_LC" | grep -Eq '(^|[^a-z])lang:en([^a-z]|$)|英文'; then
  WRITING_LANG="en"
  WRITING_LANG_SOURCE="arg"
elif [ -f ".claude/writing-lang.json" ] && command -v jq >/dev/null 2>&1; then
  _PLANG="$(jq -r '.language // empty' .claude/writing-lang.json 2>/dev/null || true)"
  case "$_PLANG" in
    zh|en)
      WRITING_LANG="$_PLANG"
      WRITING_LANG_SOURCE="project"
      ;;
  esac
fi
export WRITING_LANG WRITING_LANG_SOURCE
echo "[writing-language] WRITING_LANG=${WRITING_LANG} source=${WRITING_LANG_SOURCE}"
```

Agents must log `language_resolved` / `source` into the skill RAO trace after resolving.
