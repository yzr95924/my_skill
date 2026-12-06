#!/usr/bin/env python3
"""Fixture smoke test for scan_fingerprints.

钉住的 bug 类型：一直上报或从不上报的扫描器都能通过"能不能查破折号"这类朴素检查，
所以下方夹具全部双向：prose 命中必须产生命中，代码围栏 / 行内代码 / 干净文本必须零命中。
元提及（讨论符号本身的行）有意上报，由调用方豁免，不是需要压掉的 bug。

Run: python3 tools/tests/smoke_test_scan_fingerprints.py  (from yzr-writing-style/)
Exit 0 = all green, 1 = regression.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent

sys.path.insert(0, str(SKILL_ROOT))

from tools.scan_fingerprints import DASH, PATTERNS, iter_targets, scan_text  # noqa: E402

CASES: List = []


def expect(cond, msg="") -> None:
    """条件不成立时抛 AssertionError；显式 raise 替代 assert（python -O 不吞）。"""
    if not cond:
        raise AssertionError(msg)


def case(fn):
    CASES.append(fn)
    return fn


@case
def positive_prose_hit():
    text = "先判断用户属于哪一种——再介入。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].line == 1 and hits[0].pid == "DASH", hits)


@case
def positive_multiple_on_one_line():
    text = "A——B——C\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].count == 2, hits)


@case
def negative_single_em_dash_not_matched():
    text = "范围 1—10 之间。\n"
    expect(scan_text(text, "a.md") == [])


@case
def negative_inline_code_span():
    text = "输出格式 `LEVEL: 文件:行 证据 —— 修法` 是契约。\n"
    expect(scan_text(text, "a.md") == [])


@case
def negative_double_backtick_span():
    text = "示例 ``" + DASH + "`` 属字面串。\n"
    expect(scan_text(text, "a.md") == [])


@case
def negative_inside_fence():
    text = "```bash\ngrep foo —— bar\n```\n"
    expect(scan_text(text, "a.md") == [])


@case
def negative_inside_tilde_fence():
    text = "~~~bash\ngrep foo —— bar\n~~~\n"
    expect(scan_text(text, "a.md") == [])


@case
def positive_after_fence_resumes():
    text = "```python\n# " + DASH + "\n```\n" + "正文" + DASH + "继续。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].line == 4, hits)


@case
def positive_meta_mention_reported():
    # 指纹行在谈符号本身：有意上报的候选
    text = "- **破折号" + chr(0x201C) + DASH + chr(0x201D) + "/ em-dash**：默认一律换常规标点\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1, hits)


@case
def positive_clean_text_zero():
    text = "正常句子，用逗号：冒号、括号（如这些）。\n\n另一段。\n"
    expect(scan_text(text, "a.md") == [])


@case
def corner_quote_positive_prose_hit():
    text = "别的入口用「按该节执行」式指针复用。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "CORNER-QUOTE" and hits[0].count == 1, hits)


@case
def corner_quote_negative_inline_code():
    text = "参数 `--tier「default」` 照抄。\n"
    expect(scan_text(text, "a.md") == [])


@case
def corner_quote_negative_inside_fence():
    text = "```md\n「引用块」\n```\n"
    expect(scan_text(text, "a.md") == [])


@case
def arrow_positive_prose_hit():
    text = "基线 ⇒ 目标值，状态 ⟶ 迁移，双向 ⇄，➡ 下一步。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "ARROW" and hits[0].count == 4, hits)


@case
def arrow_negative_ascii_forms():
    # 零容忍只管 Unicode 箭头区段：ASCII 的 -> / => / --> 是 Mermaid 与命令行的常规写法
    text = "链路为 下单 -> 队列 => 扣减，Mermaid 写 A --> B。\n"
    expect(scan_text(text, "a.md") == [])


@case
def arrow_negative_inline_code():
    text = "写法 `现象 → 修法` 是旧格式。\n"
    expect(scan_text(text, "a.md") == [])


@case
def arrow_negative_inside_fence():
    text = "```md\nA → B\n```\n"
    expect(scan_text(text, "a.md") == [])


@case
def emoji_positive_prose_hit():
    text = "🚀 快速开始：先跑安装命令。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "EMOJI" and hits[0].count == 1, hits)


@case
def emoji_positive_bullet_lead():
    text = "- ✨ 亮点\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "EMOJI", hits)


@case
def emoji_negative_midline():
    # 规则面（装饰性 emoji）比脚本面（行首锚定）宽：行中装饰 emoji 由调用方补齐，不进候选
    text = "文中提到 🚀 命令。\n"
    expect(scan_text(text, "a.md") == [])


@case
def emoji_negative_table_symbols():
    # ★ ● ▶ 行首属装饰符号要报（见 geometric_lead_positive_bullet），此处只留表格 / 行文的正当符号
    text = "| a | ✅ |\n跑完 ✓ 检查。\n⚠ 注意\n"
    expect(scan_text(text, "a.md") == [])


@case
def emoji_negative_inline_code():
    text = "参数 `--icon 🚀` 照抄。\n"
    expect(scan_text(text, "a.md") == [])


@case
def emoji_negative_inside_fence():
    text = "```md\n🚀 标题\n```\n"
    expect(scan_text(text, "a.md") == [])


@case
def width_mix_positive_comma_adjacent():
    text = "我们先看延迟, 再看成本。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "WIDTH-MIX" and hits[0].count == 1, hits)


@case
def width_mix_positive_paren_contains_cjk():
    text = "部署 Redis(cache 层) 作为缓存。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "WIDTH-MIX" and hits[0].count == 1, hits)


@case
def width_mix_positive_exclamation_after_cjk():
    text = "现在就开始! 完成。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "WIDTH-MIX", hits)


@case
def width_mix_positive_comma_after_latin():
    text = "Runbook 写着 'Roll back first, then investigate', 但我们没有回滚。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "WIDTH-MIX" and hits[0].count == 1, hits)


@case
def width_mix_negative_numeric_and_coords():
    # 豁免清单成反例：时间 / 比例 / file:line / md 链接里的半角合法
    text = "故障 12:30 发生，延迟比 3:1，详见 [手册](redis.conf:42)。\n"
    expect(scan_text(text, "a.md") == [])


@case
def width_mix_negative_english_label_heading():
    # Step 1: 与 file:章节名 式 Latin 后冒号属标签 / 坐标，反向不收（本 skill 自身标题即此风格）
    text = "### Step 1: 收集输入\n详见 file:章节名 式坐标。\n"
    expect(scan_text(text, "a.md") == [])


@case
def width_mix_negative_link_target_anchor():
    # 中文标题锚的链接目标经掩码豁免（链接闭括号后紧跟汉字曾是系统性误报源）
    text = "路由见[章节](#step-3-形态路由)的说明。\n"
    expect(scan_text(text, "a.md") == [])


@case
def width_mix_negative_english_clause_boundary():
    # ! 属英文小句句末，反向邻接不收（反向只收 ,;）
    text = "Run it now! 现在回滚。\n"
    expect(scan_text(text, "a.md") == [])


@case
def width_mix_negative_inline_code():
    text = "参数 `Redis(缓存)` 照抄。\n"
    expect(scan_text(text, "a.md") == [])


@case
def width_mix_negative_inside_fence():
    text = "```\nredis.conf:42, 行内\n```\n"
    expect(scan_text(text, "a.md") == [])


@case
def quote_mix_positive_prose_hit():
    text = '他说"走吧"就走了。\n'
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "QUOTE-MIX" and hits[0].count == 2, hits)


@case
def quote_mix_negative_curly_quotes():
    # 中文行文的正确形态：弯引号不收
    text = "他说\u201c走吧\u201d就走了。\n"
    expect(scan_text(text, "a.md") == [])


@case
def quote_mix_negative_english_prose():
    text = 'The "quick" fox runs.\n'
    expect(scan_text(text, "a.md") == [])


@case
def quote_mix_negative_inline_code():
    text = '参数 `"--flag"` 照抄。\n'
    expect(scan_text(text, "a.md") == [])


@case
def quote_mix_negative_inside_fence():
    text = '```bash\necho "hi" # 注释\n```\n'
    expect(scan_text(text, "a.md") == [])


@case
def fullwidth_form_positive_letters():
    text = "优先级Ａ级处理，状态为ＯＫ。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "FULLWIDTH-FORM" and hits[0].count == 3, hits)


@case
def fullwidth_form_positive_digits_and_signs():
    text = "数量１２３，折扣５０％。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "FULLWIDTH-FORM" and hits[0].count == 6, hits)


@case
def fullwidth_form_positive_ideographic_space():
    text = "词语　间隔不当。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "FULLWIDTH-FORM", hits)


@case
def fullwidth_form_negative_punctuation_whitelist():
    # 合法全角标点全部豁免：，。：；？！（）［］｛｝
    text = "正常句子，标点：合法（含括号）！问号？分号；列表［一］。\n"
    expect(scan_text(text, "a.md") == [])


@case
def fullwidth_form_negative_inline_code():
    text = "参数 `ＡＢＣ` 照抄。\n"
    expect(scan_text(text, "a.md") == [])


@case
def fullwidth_form_negative_inside_fence():
    text = "```md\nＡＢＣ１２３\n```\n"
    expect(scan_text(text, "a.md") == [])


@case
def non_typeable_positive_superscript_footnote():
    text = "磁盘占用按活 LBA/seg（M）⁴ 估算。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "NON-TYPEABLE" and hits[0].count == 1, hits)


@case
def non_typeable_positive_subscript():
    text = "水分子是 H₂O。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "NON-TYPEABLE" and hits[0].count == 1, hits)


@case
def non_typeable_positive_zero_width_and_invisible():
    text = "\ufeff软连字\u00ad符，词连接\u2060符，零宽\u200d连接，方向\u202e控制，行\u2028段\u2029分隔。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "NON-TYPEABLE" and hits[0].count == 7, hits)


@case
def non_typeable_positive_unusual_spaces():
    text = "词\u00a0间隔，窄\u202f空格，细\u2009空格。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "NON-TYPEABLE" and hits[0].count == 3, hits)


@case
def non_typeable_positive_variation_selector_midline():
    # 行中 emoji 的变体选择符：EMOJI 行首锚定够不着，由本模式收
    text = "跑完 ✅\ufe0f 再继续。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "NON-TYPEABLE" and hits[0].count == 1, hits)


@case
def non_typeable_positive_control_chars():
    text = "粘贴的终端输出\x1b[31m红色\x1b[0m结束。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "NON-TYPEABLE" and hits[0].count == 2, hits)


@case
def non_typeable_negative_unit_exponents():
    # ² ³ 是 m² / m³ 式常规单位写法，Latin-1 区位不收
    text = "面积 5 m²，体积 3 m³。\n"
    expect(scan_text(text, "a.md") == [])


@case
def non_typeable_negative_typeable_symbols():
    # 制表符与输入法符号表能打出的数学符号不收
    text = "列 A\t列 B\n误差 ±5%，a ≠ b，x ≈ y。\n"
    expect(scan_text(text, "a.md") == [])


@case
def non_typeable_negative_ideographic_space_not_double_counted():
    # 全角空格归 FULLWIDTH-FORM，本模式不重复收
    text = "词语\u3000间隔。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "FULLWIDTH-FORM", hits)


@case
def non_typeable_negative_inline_code():
    text = "示例 `10⁴` 照抄。\n"
    expect(scan_text(text, "a.md") == [])


@case
def non_typeable_negative_inside_fence():
    text = "```\n10⁴\n```\n"
    expect(scan_text(text, "a.md") == [])


@case
def non_typeable_positive_line_internal_control_chars():
    # \f \x1e \x85 曾被 splitlines 当换行吃掉，按 \n 分行后才扫得到
    text = "段内换页\x0c符，记录\x1e分隔，下一行\x85符。\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "NON-TYPEABLE" and hits[0].count == 3, hits)


@case
def line_split_ignores_exotic_separators():
    # U+2028 不拆行：命中行号只按 \n 计
    text = "a\u2028b\n句子" + DASH + "尾巴。\n"
    hits = scan_text(text, "a.md")
    dash = [h for h in hits if h.pid == "DASH"]
    expect(len(dash) == 1 and dash[0].line == 2, hits)


@case
def line_split_keeps_crlf_hit():
    text = "句子" + DASH + "尾巴。\r\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].line == 1, hits)


@case
def geometric_lead_positive_bullet():
    # ★ 类图形符号与 emoji 同走行首锚定
    text = "- ★ 重点\n"
    hits = scan_text(text, "a.md")
    expect(len(hits) == 1 and hits[0].pid == "EMOJI", hits)


@case
def geometric_negative_table_symbol():
    text = "| a | ★ |\n表格里 ● 合法由调用方裁量。\n"
    expect(scan_text(text, "a.md") == [])


@case
def directory_scan_prunes_vendor_dirs():
    with tempfile.TemporaryDirectory() as td:
        doc = Path(td) / "doc.md"
        doc.write_text("正常句子。\n", encoding="utf-8")
        nm = Path(td) / "node_modules"
        nm.mkdir()
        (nm / "dep.md").write_text("句子" + DASH + "尾巴。\n", encoding="utf-8")
        git = Path(td) / ".git" / "hooks"
        git.mkdir(parents=True)
        (git / "h.md").write_text("句子" + DASH + "尾巴。\n", encoding="utf-8")
        found = iter_targets(Path(td))
        expect([f.name for f in found] == ["doc.md"], found)
        # 显式点名的 vendor 内文件照扫
        expect(iter_targets(nm / "dep.md") == [nm / "dep.md"], found)


@case
def rule_pointers_resolve_in_skill_md():
    skill_md = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    for pat in PATTERNS:
        name = pat.rule.split("\u201c")[1].split("\u201d")[0]
        expect("- **" + name in skill_md, pat)


@case
def cli_contract():
    with tempfile.TemporaryDirectory() as td:
        md = Path(td) / "doc.md"
        md.write_text("句子" + DASH + "尾巴。\n", encoding="utf-8")
        script = SKILL_ROOT / "tools" / "scan_fingerprints.py"
        for extra, check in ((["--json"], "DASH"), ([], "INFO")):
            proc = subprocess.run(
                [sys.executable, str(script), str(md)] + extra,
                capture_output=True,
                text=True,
                universal_newlines=True,
            )
            expect(proc.returncode == 0, proc)  # 候选即提示，不是门禁
            expect(check in proc.stdout, (extra, proc.stdout))
        proc = subprocess.run([sys.executable, str(script), str(md), "--json"], capture_output=True, text=True)
        data = json.loads(proc.stdout)
        expect(data[0]["file"] == str(md) and data[0]["count"] == 1, data)


@case
def cli_missing_path_fails_loudly():
    # 缺路径静默退 0 会把"扫了个寂寞"伪装成"零命中"（老 skill 自审时踩过写错路径）
    with tempfile.TemporaryDirectory() as td:
        script = SKILL_ROOT / "tools" / "scan_fingerprints.py"
        proc = subprocess.run([sys.executable, str(script), str(Path(td) / "nope.md")], capture_output=True, text=True)
        expect(proc.returncode != 0, proc)
        expect("ERROR" in proc.stderr, proc.stderr)


@case
def cli_skipped_non_utf8_exits_two():
    # 跳过只在 stderr 告警时，"没扫到"会被当成"零命中"，退出码要能区分
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "good.md").write_text("句子" + DASH + "尾巴。\n", encoding="utf-8")
        (Path(td) / "gbk.md").write_bytes("句子，尾巴。\n".encode("gbk"))
        script = SKILL_ROOT / "tools" / "scan_fingerprints.py"
        proc = subprocess.run([sys.executable, str(script), td], capture_output=True, text=True)
        expect(proc.returncode == 2, proc)
        expect("WARNING" in proc.stderr and "DASH" in proc.stdout, proc)


def main() -> int:
    failures = []
    for fn in CASES:
        try:
            fn()
        except AssertionError as exc:
            failures.append(f"{fn.__name__}: {exc}")
    for name in failures:
        print("FAIL", name)
    print(f"{len(CASES) - len(failures)}/{len(CASES)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
