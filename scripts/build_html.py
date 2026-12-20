#!/usr/bin/env python3
"""Build a self-contained, GitHub Pages-ready HTML tutorial from final_shopping_tutorial_v3.ipynb.

Uses only the Python standard library (zero external dependencies).
Run from repo root:
    python scripts/build_html.py final_shopping_tutorial_v3.ipynb index.html
"""

from __future__ import annotations

import html
import io
import json
import keyword
import re
import sys
import tokenize
from pathlib import Path
from typing import Dict, List, Tuple

# Default-visible vs folded code cells (0-based cell indices in final_shopping_tutorial_v3.ipynb)
EXPOSED_CODE_CELLS = {18, 20, 22, 24, 35, 39, 43, 45, 53, 57, 59, 61, 68, 70, 72, 73, 77, 83}
COLLAPSED_CODE_LABELS: Dict[int, str] = {
    3: "Python 코드 보기 — 라이브러리 및 공통 설정",
    5: "Python 코드 보기 — 한글 폰트와 그래프 스타일",
    7: "Python 코드 보기 — 원본 데이터 다운로드 및 무결성 검증 함수",
    10: "심화 코드 보기 — 군집 공분산·구매율·추세 검정 함수",
    12: "Python 코드 보기 — 비교 그래프 및 요약표 출력 함수",
    14: "Python 코드 보기 — 탐색량 구간화 및 검정 기록 함수",
    16: "심화 코드 보기 — 비정규화 MLE 로지스틱 회귀와 군집 표준오차",
    26: "Python 코드 보기 — 방문 순서·재방문 간격 변수 생성",
    28: "Python 코드 보기 — 이전 세션 상품 재접촉·재조회 변수 생성",
    30: "Python 코드 보기 — 재방문 구매 상품의 과거 행동 이력 추적",
    32: "Python 코드 보기 — 세션 간격 민감도 점검 및 무결성 검증",
    37: "시각화 코드 보기 — 두 데이터셋 기본 특성 그래프",
    41: "시각화·집계 코드 보기 — 조회 간격 히트맵 및 고탐색 프로파일",
    47: "심화 코드 보기 — UCI 내부 요인 및 단계별 로지스틱 회귀",
    49: "시각화 코드 보기 — RetailRocket 재방문 여정 그래프",
    51: "심화 코드 보기 — 주말 효과 통제 분석 및 시차 점검",
    63: "시각화 코드 보기 — 시간 누수 비교 그래프",
    66: "심화 코드 보기 — 공통 머신러닝 파이프라인 및 평가 함수",
    75: "시각화 코드 보기 — 입력 변수 확장 성능 그래프",
    81: "Python 코드 보기 — 예측 점수 구간별 세션 프로파일 계산 함수",
}

# Auxiliary / preview / duplicate HTML outputs to fold cleanly (cell_idx, output_idx)
FOLDED_HTML_OUTPUTS: Dict[Tuple[int, int], str] = {
    (20, 1): "표 보기 — RetailRocket 이벤트 유형별 원본 건수",
    (20, 3): "표 보기 — RetailRocket 원본 이벤트 데이터 미리보기 (head)",
    (22, 1): "표 보기 — 세션 ID가 부여된 이벤트 예시 (head)",
    (24, 1): "표 보기 — 세션별 행동 집계 결과 미리보기 (head)",
    (26, 1): "표 보기 — 방문 순서·재방문 간격 파생변수 예시 (head)",
    (32, 1): "표 보기 — 20·30·60분 세션 간격 민감도 표 (4.2절 동일 표 사전 점검)",
    (47, 5): "보조 표 보기 — UCI 저전환 주요 유입 경로(TrafficType 1·3·13번) 구성",
    (49, 3): "보조 표 보기 — 리테일로켓 방문 횟수·복귀 간격·재조회 요약표",
}

HELPER_STATUS_CELLS = {3, 5, 7, 10, 12, 14, 16, 59, 66, 81}

PY_BUILTINS = {
    "abs", "all", "any", "bool", "dict", "enumerate", "float", "int", "isinstance",
    "len", "list", "max", "min", "print", "range", "round", "set", "sorted", "str",
    "sum", "tuple", "zip", "open", "type", "ValueError", "RuntimeError", "KeyError",
    "AssertionError", "Exception",
}


def escape_stray_lt(text: str) -> str:
    """Escape '<' that does not begin a valid HTML tag/comment (e.g., '< 0.001', '<6시간')."""
    return re.sub(r"<(?=[^a-zA-Z/!])", "&lt;", text)


def sanitize_embedded_html(raw: str) -> str:
    """Keep pandas/notebook HTML clean, static, and safely escaped for GitHub Pages."""
    cleaned = raw
    # Strip embedded <script> blocks (Colab interactive widgets that error offline)
    cleaned = re.sub(r"<script\b[^>]*>[\s\S]*?</script>", "", cleaned, flags=re.I)
    # Strip embedded <style scoped> blocks (leaks global .dataframe thead th { text-align: right })
    cleaned = re.sub(r"<style\b[^>]*>[\s\S]*?</style>", "", cleaned, flags=re.I)
    # Strip Colab interactive toolbar buttons
    cleaned = re.sub(r'<div class="colab-df-buttons">[\s\S]*?</div>', "", cleaned, flags=re.I)
    cleaned = re.sub(r'<div class="colab-df-quickchart">[\s\S]*?</div>', "", cleaned, flags=re.I)
    cleaned = re.sub(r'<button class="colab-df-convert"[\s\S]*?</button>', "", cleaned, flags=re.I)
    # Remove inline right-align from pandas header rows so headers align cleanly above left-aligned cells
    cleaned = re.sub(r'<tr\s+style="text-align:\s*right;">', "<tr>", cleaned, flags=re.I)
    # Escape stray '<' (e.g., '< 0.001', '<6시간') so they render literally
    cleaned = escape_stray_lt(cleaned)
    return cleaned.strip()


def real_code_lines(src: str) -> int:
    return sum(1 for l in src.splitlines() if l.strip() and not l.strip().startswith("#"))


def highlight_python(code: str) -> str:
    """Syntax-highlight Python code using the stdlib tokenizer."""
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(code).readline))
    except tokenize.TokenError:
        return html.escape(code)

    lines = code.splitlines(keepends=True)
    if not lines:
        return ""
    line_offsets = [0]
    for l in lines:
        line_offsets.append(line_offsets[-1] + len(l))

    def pos_to_idx(row: int, col: int) -> int:
        if row - 1 < len(line_offsets):
            return line_offsets[row - 1] + col
        return len(code)

    parts: List[str] = []
    cursor = 0
    for tok in tokens:
        if tok.type in (tokenize.ENDMARKER, tokenize.ENCODING):
            continue
        start = pos_to_idx(*tok.start)
        end = pos_to_idx(*tok.end)
        if start < cursor:
            continue
        if start > cursor:
            parts.append(html.escape(code[cursor:start]))
        seg = html.escape(code[start:end])
        cls = None
        if tok.type == tokenize.COMMENT:
            cls = "tok-com"
        elif tok.type == tokenize.STRING:
            cls = "tok-str"
        elif tok.type == tokenize.NUMBER:
            cls = "tok-num"
        elif tok.type == tokenize.NAME:
            if tok.string in keyword.kwlist or tok.string in ("True", "False", "None"):
                cls = "tok-kw"
            elif tok.string in PY_BUILTINS:
                cls = "tok-bi"
        elif tok.type == tokenize.OP:
            if tok.string == "@":
                cls = "tok-kw"
        if cls:
            parts.append(f'<span class="{cls}">{seg}</span>')
        else:
            parts.append(seg)
        cursor = end

    if cursor < len(code):
        parts.append(html.escape(code[cursor:]))
    return "".join(parts)


# -------------------- Markdown -> HTML renderer --------------------

def render_inline(text: str) -> str:
    """Render inline Markdown (code, bold, italic, links, safe <br>, stray '<')."""
    # Protect inline code spans first
    code_tokens: List[str] = []

    def stash_code(m: re.Match) -> str:
        idx = len(code_tokens)
        code_tokens.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{idx}\x00"

    s = re.sub(r"`([^`]+)`", stash_code, text)

    # Protect intentional <br> tags
    s = re.sub(r"<br\s*/?>", "\x00BR\x00", s, flags=re.I)

    # Escape remaining HTML-unsafe characters (preserving valid <a ...></a> anchors only)
    anchor_tokens: List[str] = []

    def stash_anchor(m: re.Match) -> str:
        idx = len(anchor_tokens)
        anchor_tokens.append(m.group(0))
        return f"\x00ANC{idx}\x00"

    s = re.sub(r'<a\s+id="[A-Za-z0-9_-]+">\s*</a>', stash_anchor, s)
    s = html.escape(s, quote=False)

    # Links: [label](url)
    def repl_link(m: re.Match) -> str:
        label = m.group(1)
        url = m.group(2).strip()
        safe_url = html.escape(url, quote=True)
        if url.startswith("#"):
            return f'<a href="{safe_url}" class="internal-link">{label}</a>'
        return f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer">{label}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, s)

    # Bold then italic
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<em>\1</em>", s)

    # Restore tokens
    s = s.replace("\x00BR\x00", "<br>")
    for i, a in enumerate(anchor_tokens):
        s = s.replace(f"\x00ANC{i}\x00", a)
    for i, c in enumerate(code_tokens):
        s = s.replace(f"\x00CODE{i}\x00", c)
    return s


def split_table_row(line: str) -> List[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", s)]


def parse_table_align(sep_line: str) -> List[str]:
    aligns = []
    for col in split_table_row(sep_line):
        c = col.strip()
        if c.startswith(":") and c.endswith(":"):
            aligns.append("center")
        elif c.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    return aligns


def is_table_sep(line: str) -> bool:
    st = line.strip()
    if not ("|" in st or "-" in st):
        return False
    cols = split_table_row(st)
    return len(cols) >= 1 and all(re.match(r"^:?-{2,}:?$", c.replace(" ", "")) for c in cols if c != "")


def render_markdown(md: str) -> str:
    """Convert Markdown text (supporting headings, anchors, fences, tables, blockquotes, nested lists) to HTML."""
    lines = md.replace("\r\n", "\n").split("\n")
    out: List[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        st = line.strip()

        if not st:
            i += 1
            continue

        # Raw anchor line: <a id="..."></a>
        if re.match(r'^<a\s+id="[A-Za-z0-9_-]+">\s*</a>$', st):
            out.append(st)
            i += 1
            continue

        # Fenced code block
        fm = re.match(r"^```(\w*)\s*$", st)
        if fm:
            lang = fm.group(1) or "text"
            code_lines = []
            i += 1
            while i < n and not re.match(r"^```\s*$", lines[i].strip()):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            out.append(
                f'<pre class="md-fence"><code class="lang-{html.escape(lang)}">'
                f"{html.escape(chr(10).join(code_lines))}</code></pre>"
            )
            continue

        # Horizontal rule
        if re.match(r"^-{3,}\s*$", st):
            out.append("<hr>")
            i += 1
            continue

        # Heading
        hm = re.match(r"^(#{1,6})\s+(.*)$", st)
        if hm:
            lvl = len(hm.group(1))
            content = render_inline(hm.group(2).strip())
            out.append(f"<h{lvl}>{content}</h{lvl}>")
            i += 1
            continue

        # Blockquote (Conclusion callout)
        if st.startswith(">"):
            bq_lines = []
            while i < n and lines[i].strip().startswith(">"):
                raw = re.sub(r"^\s*>\s?", "", lines[i])
                bq_lines.append(raw)
                i += 1
            inner_html = render_markdown("\n".join(bq_lines))
            is_conclusion = "결론" in inner_html[:120]
            cls = "callout callout-conclusion" if is_conclusion else "callout"
            out.append(f'<blockquote class="{cls}">{inner_html}</blockquote>')
            continue

        # GFM Table
        if "|" in st and i + 1 < n and is_table_sep(lines[i + 1]):
            headers = split_table_row(lines[i])
            aligns = parse_table_align(lines[i + 1])
            i += 2
            rows = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(split_table_row(lines[i]))
                i += 1
            th_html = "".join(
                f'<th style="text-align:{aligns[idx] if idx < len(aligns) else "left"}">'
                f"{render_inline(h)}</th>"
                for idx, h in enumerate(headers)
            )
            tr_html_list = []
            for r in rows:
                tds = "".join(
                    f'<td style="text-align:{aligns[idx] if idx < len(aligns) else "left"}">'
                    f"{render_inline(val)}</td>"
                    for idx, val in enumerate(r)
                )
                tr_html_list.append(f"<tr>{tds}</tr>")
            out.append(
                '<div class="table-wrap"><table class="md-table">'
                f"<thead><tr>{th_html}</tr></thead>"
                f'<tbody>{"".join(tr_html_list)}</tbody></table></div>'
            )
            continue

        # Lists (ul / ol with simple nesting)
        if re.match(r"^[-*]\s+", st) or re.match(r"^\d+\.\s+", st):
            list_html, i = parse_list(lines, i)
            out.append(list_html)
            continue

        # Paragraph (collect consecutive non-block lines)
        para_lines = []
        while i < n:
            cur = lines[i]
            cst = cur.strip()
            if (
                not cst
                or re.match(r"^(#{1,6})\s+", cst)
                or cst.startswith(">")
                or cst.startswith("```")
                or re.match(r"^-{3,}\s*$", cst)
                or re.match(r'^<a\s+id="[A-Za-z0-9_-]+">\s*</a>$', cst)
                or re.match(r"^[-*]\s+", cst)
                or re.match(r"^\d+\.\s+", cst)
                or ("|" in cst and i + 1 < n and is_table_sep(lines[i + 1]))
            ):
                break
            para_lines.append(cur)
            i += 1

        # Preserve Markdown hard line breaks (trailing two spaces)
        rendered_parts = []
        for idx, pl in enumerate(para_lines):
            hard = pl.endswith("  ")
            rendered_parts.append(render_inline(pl.strip()))
            if idx < len(para_lines) - 1:
                rendered_parts.append("<br>" if hard else " ")
        out.append(f'<p>{"".join(rendered_parts)}</p>')

    return "\n".join(out)


def parse_list(lines: List[str], start: int) -> Tuple[str, int]:
    """Parse contiguous ul/ol lines with single-level indentation nesting."""
    def item_match(line: str):
        m_ul = re.match(r"^(\s*)[-*]\s+(.*)$", line)
        if m_ul:
            return len(m_ul.group(1)), "ul", m_ul.group(2)
        m_ol = re.match(r"^(\s*)\d+\.\s+(.*)$", line)
        if m_ol:
            return len(m_ol.group(1)), "ol", m_ol.group(2)
        return None

    first = item_match(lines[start])
    assert first is not None
    base_indent, list_tag, _ = first
    items: List[str] = []
    i = start
    n = len(lines)

    while i < n:
        if not lines[i].strip():
            # Allow blank line inside list only if next non-empty line is a list item at >= base_indent
            j = i + 1
            while j < n and not lines[j].strip():
                j += 1
            if j < n:
                nxt = item_match(lines[j])
                if nxt and nxt[0] >= base_indent and (nxt[0] > base_indent or nxt[1] == list_tag):
                    i = j
                    continue
            break

        m = item_match(lines[i])
        if not m:
            break
        ind, tag, body = m
        if ind < base_indent:
            break
        if ind == base_indent and tag != list_tag:
            break
        if ind > base_indent:
            # Nested list attached to previous item
            sub_html, i = parse_list(lines, i)
            if items:
                items[-1] = items[-1][:-5] + sub_html + "</li>"
            else:
                items.append(f"<li>{sub_html}</li>")
            continue

        i += 1
        # Collect immediate indented nested list lines
        nested = ""
        if i < n:
            nm = item_match(lines[i])
            if nm and nm[0] > base_indent:
                nested, i = parse_list(lines, i)
        items.append(f"<li>{render_inline(body.strip())}{nested}</li>")

    return f'<{list_tag}>{"".join(items)}</{list_tag}>', i


# -------------------- Cell renderers --------------------

def render_outputs(cell_idx: int, outputs: list) -> str:
    parts: List[str] = []
    is_folded_helper = cell_idx in HELPER_STATUS_CELLS

    for oi, out in enumerate(outputs):
        otype = out.get("output_type")
        if otype == "stream":
            txt = "".join(out.get("text", []))
            if not txt.strip():
                continue
            if is_folded_helper and len(txt.strip().splitlines()) <= 2:
                parts.append(f'<div class="status-pill">✓ 실행 완료: {html.escape(txt.strip())}</div>')
            else:
                parts.append(f'<pre class="stream-out">{html.escape(txt.rstrip())}</pre>')
        elif otype in ("display_data", "execute_result"):
            data = out.get("data", {})
            if "image/png" in data:
                b64 = data["image/png"]
                if isinstance(b64, list):
                    b64 = "".join(b64)
                b64 = b64.strip()
                parts.append(
                    f'<figure class="chart-wrap">'
                    f'<img src="data:image/png;base64,{b64}" alt="분석 시각화 그래프 (셀 {cell_idx})">'
                    f"</figure>"
                )
            elif "text/html" in data:
                raw_html = "".join(data["text/html"])
                safe_html = sanitize_embedded_html(raw_html)
                # Do NOT double-wrap native <details> (e.g., Cell 39 out[7] 3.1 detail table)
                if "<details" in safe_html.lower():
                    parts.append(f'<div class="native-details-wrap">{safe_html}</div>')
                elif (cell_idx, oi) in FOLDED_HTML_OUTPUTS:
                    label = html.escape(FOLDED_HTML_OUTPUTS[(cell_idx, oi)])
                    parts.append(
                        f'<details class="output-fold">'
                        f"<summary>{label}</summary>"
                        f'<div class="table-wrap">{safe_html}</div>'
                        f"</details>"
                    )
                else:
                    parts.append(f'<div class="table-wrap">{safe_html}</div>')
            elif "text/markdown" in data:
                md_out = "".join(data["text/markdown"])
                parts.append(f'<div class="md-output">{render_markdown(md_out)}</div>')
            elif "text/plain" in data:
                txt = "".join(data["text/plain"])
                if txt.strip():
                    parts.append(f'<pre class="stream-out">{html.escape(txt.rstrip())}</pre>')
        elif otype == "error":
            tb = "\n".join(out.get("traceback", []))
            parts.append(f'<pre class="error-out">{html.escape(tb)}</pre>')

    return "\n".join(parts)


def is_compact_helper_cell(cell_idx: int, outputs: list) -> Tuple[bool, str]:
    """Check if a folded helper cell only has short 1-2 line stdout status messages."""
    if cell_idx in EXPOSED_CODE_CELLS or cell_idx not in HELPER_STATUS_CELLS or not outputs:
        return False, ""
    texts: List[str] = []
    for out in outputs:
        if out.get("output_type") != "stream":
            return False, ""
        t = "".join(out.get("text", [])).strip()
        if len(t.splitlines()) > 2:
            return False, ""
        if t:
            texts.append(t)
    return (len(texts) > 0), " · ".join(texts)


def render_code_cell(cell_idx: int, cell: dict) -> str:
    src = "".join(cell.get("source", []))
    ec = cell.get("execution_count")
    ec_str = f"In [{ec}]" if ec is not None else "In [ ]"
    rl = real_code_lines(src)
    highlighted = highlight_python(src)
    outputs = cell.get("outputs", [])
    compact_helper, helper_msg = is_compact_helper_cell(cell_idx, outputs)

    code_box = (
        f'<div class="code-box">'
        f'<div class="code-head">'
        f'<span class="exec-badge">{ec_str}</span>'
        f'<span class="code-meta">Python</span>'
        f'<button type="button" class="copy-btn" onclick="copyCode(this)">복사</button>'
        f"</div>"
        f'<pre class="code-pre"><code>{highlighted}</code></pre>'
        f"</div>"
    )

    if cell_idx in EXPOSED_CODE_CELLS:
        code_html = f'<div class="core-code-wrap">{code_box}</div>'
        out_html = render_outputs(cell_idx, outputs)
        out_block = f'<div class="cell-outputs">{out_html}</div>' if out_html else ""
        sec_cls = "cell cell-code"
    elif compact_helper:
        label = COLLAPSED_CODE_LABELS.get(cell_idx, f"Python 코드 보기 — 셀 {cell_idx}")
        log_html = f'<div class="fold-log">✓ 실행 완료: {html.escape(helper_msg)}</div>'
        code_html = (
            f'<details class="code-fold">'
            f'<summary><span class="fold-title">{html.escape(label)}</span>'
            f'<span class="fold-status">✓ 완료</span>'
            f'<span class="fold-meta">{ec_str}</span></summary>'
            f"{code_box}{log_html}"
            f"</details>"
        )
        out_block = ""
        sec_cls = "cell cell-code cell-code-compact"
    else:
        label = COLLAPSED_CODE_LABELS.get(cell_idx, f"Python 코드 보기 — 셀 {cell_idx}")
        code_html = (
            f'<details class="code-fold">'
            f'<summary><span class="fold-title">{html.escape(label)}</span>'
            f'<span class="fold-meta">{ec_str}</span></summary>'
            f"{code_box}"
            f"</details>"
        )
        out_html = render_outputs(cell_idx, outputs)
        out_block = f'<div class="cell-outputs">{out_html}</div>' if out_html else ""
        sec_cls = "cell cell-code"

    return f'<section class="{sec_cls}" id="cell-{cell_idx}">{code_html}{out_block}</section>'


QUICK_NAV_HTML = """
<nav class="quick-nav" aria-label="장 빠른 이동">
  <div class="quick-nav-inner">
    <a href="#top">1. 동기</a>
    <a href="#data-prep">2. 데이터</a>
    <a href="#axis1-exploration">3. 탐색</a>
    <a href="#axis2-history">4. 재방문</a>
    <a href="#confounding-weekend">4.5 주말</a>
    <a href="#axis3-ml">5. 머신러닝</a>
    <a href="#conclusion">6. 결론</a>
  </div>
</nav>
"""

CONTROL_BAR_HTML = """
<div class="control-bar" role="region" aria-label="튜토리얼 보기 설정 및 다운로드">
  <div class="guide-text">
    <strong>읽기 안내:</strong> 기본 화면에서는 핵심 <strong>코드 18개·그래프 13개·핵심 표 14개</strong>를 펼쳐 두고, 세부 구현 코드 <strong>20개</strong>와 보조 표 <strong>8개</strong>는 접어 두었습니다. 아래 버튼으로 코드 표시 모드를 자유롭게 바꿀 수 있습니다.
  </div>
  <div class="control-actions">
    <div class="mode-group" role="group" aria-label="코드 보기 모드">
      <button type="button" class="ctrl-btn mode-btn" data-mode="results" aria-pressed="false" onclick="setCodeMode('results')">결과 중심으로 보기 (코드 0개)</button>
      <button type="button" class="ctrl-btn mode-btn is-active" data-mode="core" aria-pressed="true" onclick="setCodeMode('core')">핵심 코드만 보기 · 기본 (18개)</button>
      <button type="button" class="ctrl-btn mode-btn" data-mode="all" aria-pressed="false" onclick="setCodeMode('all')">전체 코드 보기 (38개)</button>
    </div>
    <button type="button" class="ctrl-btn" onclick="toggleAuxTables(this)">보조 표 모두 펼치기</button>
    <a class="ctrl-link" href="./final_shopping_tutorial_v3.ipynb" download>원본 .ipynb 다운로드</a>
    <a class="ctrl-link ctrl-link-accent" href="https://colab.research.google.com/github/ilwoo-maker/ilwoo-maker.github.io/blob/main/final_shopping_tutorial_v3.ipynb" target="_blank" rel="noopener noreferrer">Google Colab에서 열기</a>
  </div>
</div>
"""


def build_html(nb_path: Path, out_path: Path) -> None:
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    cells = nb["cells"]

    # Split Cell 00 right before "## 1." to insert the compact control bar beneath the title & authors
    c0_src = "".join(cells[0]["source"])
    split_m = re.search(r"^##\s+1\.", c0_src, flags=re.M)
    if split_m:
        hero_md = c0_src[:split_m.start()].strip()
        intro_md = c0_src[split_m.start():].strip()
        hero_html = f'<header class="hero">{render_markdown(hero_md)}</header>'
        cell0_html = f"{hero_html}{CONTROL_BAR_HTML}<section class=\"cell cell-md\" id=\"cell-0\">{render_markdown(intro_md)}</section>"
    else:
        cell0_html = f'<section class="cell cell-md" id="cell-0">{render_markdown(c0_src)}</section>{CONTROL_BAR_HTML}'

    body_parts = [cell0_html]
    for idx in range(1, len(cells)):
        c = cells[idx]
        if c["cell_type"] == "markdown":
            md_html = render_markdown("".join(c.get("source", [])))
            body_parts.append(f'<section class="cell cell-md" id="cell-{idx}">{md_html}</section>')
        elif c["cell_type"] == "code":
            body_parts.append(render_code_cell(idx, c))

    page_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>클릭에서 구매까지: 온라인 쇼핑 행동 패턴 분석 — 이일우 · 정서진</title>
<meta name="description" content="UCI와 RetailRocket을 활용한 소비자 행동 비교와 관련 요인 분석 (21501755 AI 및 데이터 분석 실습 Final Tutorial)">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&family=Noto+Sans+KR:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
  :root {{
    --bg: #f6f8fb;
    --paper: #ffffff;
    --text: #1f2937;
    --muted: #526071;
    --border: #dfe5ee;
    --accent: #1d4e89;
    --accent-soft: #eef4fb;
    --accent-border: #bfd4ec;
    --teal: #0f766e;
    --teal-soft: #eefaf8;
    --code-bg: #f8fafc;
    --code-head: #eef2f7;
    --shadow: 0 2px 14px rgba(15, 23, 42, 0.05);
  }}
  * {{ box-sizing: border-box; }}
  html {{ scroll-behavior: smooth; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: 'Noto Sans KR', -apple-system, BlinkMacSystemFont, 'Malgun Gothic', sans-serif;
    font-size: 16px;
    line-height: 1.72;
    word-break: keep-all;
    overflow-wrap: break-word;
  }}
  .quick-nav {{
    position: sticky;
    top: 0;
    z-index: 40;
    background: rgba(255, 255, 255, 0.94);
    backdrop-filter: blur(8px);
    border-bottom: 1px solid var(--border);
    box-shadow: 0 1px 6px rgba(15, 23, 42, 0.04);
  }}
  .quick-nav-inner {{
    max-width: 980px;
    margin: 0 auto;
    padding: 8px 18px;
    display: flex;
    align-items: center;
    gap: 6px;
    overflow-x: auto;
    scrollbar-width: thin;
  }}
  .quick-nav a {{
    border: none;
    white-space: nowrap;
    font-size: 0.84rem;
    font-weight: 600;
    color: var(--muted);
    padding: 4px 10px;
    border-radius: 999px;
    transition: background 0.15s, color 0.15s;
  }}
  .quick-nav a:hover {{
    background: var(--accent-soft);
    color: var(--accent);
    border: none;
  }}
  .container {{
    max-width: 980px;
    margin: 20px auto 64px;
    padding: 36px 44px 52px;
    background: var(--paper);
    border: 1px solid var(--border);
    border-radius: 14px;
    box-shadow: var(--shadow);
  }}
  .hero {{
    padding-bottom: 18px;
    border-bottom: 2px solid var(--accent);
    margin-bottom: 18px;
  }}
  .hero h1 {{
    margin: 0 0 10px;
    font-size: 2rem;
    line-height: 1.3;
    letter-spacing: -0.02em;
    color: #0f172a;
  }}
  .hero p {{
    margin: 6px 0;
    color: var(--muted);
    font-size: 1.02rem;
  }}
  .hero p:last-child {{
    color: var(--text);
    font-size: 0.96rem;
  }}
  .control-bar {{
    background: var(--accent-soft);
    border: 1px solid var(--accent-border);
    border-radius: 10px;
    padding: 14px 18px;
    margin: 18px 0 26px;
  }}
  .guide-text {{
    font-size: 0.91rem;
    color: #1e3a5f;
    margin-bottom: 10px;
    line-height: 1.55;
  }}
  .control-actions {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }}
  .mode-group {{
    display: inline-flex;
    flex-wrap: wrap;
    gap: 6px;
    padding-right: 6px;
    border-right: 1px solid var(--accent-border);
  }}
  .ctrl-btn.is-active {{
    background: var(--accent);
    color: #fff;
    border-color: var(--accent);
  }}
  .ctrl-btn.is-active:hover {{
    background: #163d6b;
    color: #fff;
    border-color: #163d6b;
  }}
  body.hide-core-code .core-code-wrap,
  body.hide-core-code details.code-fold {{
    display: none;
  }}
  .ctrl-btn, .ctrl-link {{
    appearance: none;
    border: 1px solid var(--accent-border);
    background: #fff;
    color: var(--accent);
    font-family: inherit;
    font-size: 0.85rem;
    font-weight: 600;
    padding: 6px 12px;
    border-radius: 7px;
    cursor: pointer;
    text-decoration: none;
    transition: background 0.15s, border-color 0.15s;
  }}
  .ctrl-btn:hover, .ctrl-link:hover {{
    background: #e4eef9;
    border-color: var(--accent);
  }}
  .ctrl-link-accent {{
    background: var(--accent);
    color: #fff;
    border-color: var(--accent);
  }}
  .ctrl-link-accent:hover {{
    background: #163d6b;
    color: #fff;
  }}
  .cell-md {{ margin: 14px 0; }}
  .cell-code {{ margin: 14px 0 22px; }}
  .cell-code-compact {{ margin: 8px 0 10px; }}
  a {{ color: var(--accent); text-decoration: none; border-bottom: 1px solid rgba(29, 78, 137, 0.28); }}
  a:hover {{ border-bottom-color: var(--accent); }}
  a[id] {{ display: block; position: relative; top: -64px; visibility: hidden; border: none; }}
  h2 {{
    margin: 34px 0 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border);
    font-size: 1.48rem;
    color: #0f172a;
    line-height: 1.35;
  }}
  h3 {{
    margin: 26px 0 10px;
    font-size: 1.2rem;
    color: #16324f;
    line-height: 1.4;
  }}
  h4 {{
    margin: 20px 0 8px;
    font-size: 1.04rem;
    color: #1f2937;
    line-height: 1.45;
  }}
  h5 {{
    margin: 16px 0 6px;
    font-size: 0.96rem;
    color: #334155;
  }}
  p {{ margin: 10px 0; }}
  ul, ol {{ margin: 8px 0 12px; padding-left: 24px; }}
  li {{ margin: 5px 0; }}
  hr {{
    border: none;
    border-top: 1px solid var(--border);
    margin: 26px 0;
  }}
  code {{
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 0.87em;
    background: #eef2f6;
    color: #0f172a;
    padding: 1px 5px;
    border-radius: 4px;
  }}
  .callout {{
    margin: 16px 0;
    padding: 14px 18px;
    background: var(--teal-soft);
    border-left: 4px solid var(--teal);
    border-radius: 0 8px 8px 0;
    font-size: 0.96rem;
  }}
  .callout p:first-child {{ margin-top: 0; }}
  .callout p:last-child {{ margin-bottom: 0; }}
  .callout ul {{ margin-bottom: 0; }}
  .table-wrap {{
    position: relative;
    width: 100%;
    overflow-x: auto;
    margin: 12px 0;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: #fff;
  }}
  .table-wrap.is-scrollable {{
    box-shadow: inset -14px 0 14px -14px rgba(15, 23, 42, 0.22);
  }}
  .scroll-hint {{
    display: none;
    text-align: right;
    font-size: 0.76rem;
    color: var(--muted);
    padding: 3px 10px;
    background: #f8fafc;
    border-bottom: 1px solid var(--border);
  }}
  .table-wrap.is-scrollable > .scroll-hint {{
    display: block;
  }}
  .table-wrap table, .md-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.84rem;
    line-height: 1.48;
  }}
  .table-wrap th, .table-wrap td, .md-table th, .md-table td {{
    padding: 7px 9px;
    border-bottom: 1px solid var(--border);
    text-align: left;
    vertical-align: top;
  }}
  .table-wrap thead th, .md-table thead th {{
    background: #f1f5f9;
    color: #0f172a;
    font-weight: 600;
    text-align: left !important;
    white-space: nowrap;
  }}
  .table-wrap tbody tr:nth-child(even) td {{ background: #fafcff; }}
  .table-wrap tbody tr:last-child td {{ border-bottom: none; }}
  .table-wrap tbody th {{
    background: #f8fafc;
    font-weight: 600;
    white-space: nowrap;
    border-bottom: 1px solid var(--border);
  }}
  .table-wrap style {{ display: none; }}
  .code-box {{
    border: 1px solid #d5dde7;
    border-radius: 8px;
    overflow: hidden;
    background: var(--code-bg);
  }}
  .code-head {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 6px 12px;
    background: var(--code-head);
    border-bottom: 1px solid #d5dde7;
    font-size: 0.8rem;
    color: var(--muted);
  }}
  .exec-badge {{
    font-family: 'JetBrains Mono', monospace;
    font-weight: 500;
    color: var(--accent);
    background: #fff;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    padding: 1px 6px;
  }}
  .code-meta {{ flex: 1; }}
  .copy-btn {{
    appearance: none;
    background: #fff;
    border: 1px solid #cbd5e1;
    border-radius: 5px;
    padding: 2px 8px;
    font-family: inherit;
    font-size: 0.78rem;
    color: #334155;
    cursor: pointer;
  }}
  .copy-btn:hover {{ background: #e2e8f0; }}
  .code-pre, .md-fence {{
    margin: 0;
    padding: 13px 16px;
    overflow-x: auto;
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 13.5px;
    line-height: 1.52;
    tab-size: 4;
    background: var(--code-bg);
  }}
  .code-pre code, .md-fence code {{
    background: none;
    padding: 0;
    font-size: inherit;
  }}
  .tok-kw {{ color: #7c3aed; font-weight: 500; }}
  .tok-str {{ color: #047857; }}
  .tok-com {{ color: #64748b; font-style: italic; }}
  .tok-num {{ color: #b45309; }}
  .tok-bi {{ color: #0369a1; }}
  details.code-fold, details.output-fold, .native-details-wrap details {{
    border: 1px solid var(--border);
    border-radius: 8px;
    background: #fafbfc;
    margin: 10px 0;
  }}
  details.code-fold > summary,
  details.output-fold > summary,
  .native-details-wrap details > summary {{
    cursor: pointer;
    padding: 9px 14px;
    font-size: 0.89rem;
    font-weight: 600;
    color: #334155;
    display: flex;
    justify-content: flex-start;
    align-items: center;
    gap: 8px;
    list-style: none;
    user-select: none;
  }}
  details.code-fold > summary::-webkit-details-marker,
  details.output-fold > summary::-webkit-details-marker,
  .native-details-wrap details > summary::-webkit-details-marker {{ display: none; }}
  details.code-fold > summary::before,
  details.output-fold > summary::before,
  .native-details-wrap details > summary::before {{
    content: "▸";
    color: var(--accent);
    margin-right: 2px;
    transition: transform 0.15s;
    display: inline-block;
    flex-shrink: 0;
  }}
  details[open] > summary::before {{ transform: rotate(90deg); }}
  .fold-title {{ flex: 1; }}
  .fold-status {{
    font-size: 0.76rem;
    font-weight: 600;
    color: #0f766e;
    background: #eefaf8;
    border: 1px solid #cceee8;
    border-radius: 999px;
    padding: 1px 8px;
    white-space: nowrap;
    margin-left: auto;
  }}
  .fold-meta {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.78rem;
    font-weight: 400;
    color: var(--muted);
    white-space: nowrap;
    margin-left: auto;
  }}
  .fold-status + .fold-meta {{
    margin-left: 6px;
  }}
  .fold-log {{
    padding: 6px 14px;
    font-size: 0.82rem;
    color: #0f766e;
    background: #eefaf8;
    border-top: 1px solid #d5eee9;
    border-radius: 0 0 8px 8px;
  }}
  details.code-fold > .code-box {{
    border: none;
    border-top: 1px solid var(--border);
    border-radius: 0 0 8px 8px;
  }}
  details.output-fold > .table-wrap {{
    margin: 0;
    border: none;
    border-top: 1px solid var(--border);
    border-radius: 0 0 8px 8px;
  }}
  .native-details-wrap details > div,
  .native-details-wrap details > table {{
    overflow-x: auto;
    padding: 0 8px 8px;
  }}
  .cell-outputs {{ margin-top: 10px; }}
  .status-pill {{
    display: inline-block;
    font-size: 0.82rem;
    color: #0f766e;
    background: #eefaf8;
    border: 1px solid #cceee8;
    border-radius: 999px;
    padding: 2px 10px;
    margin: 4px 0 0;
  }}
  .stream-out {{
    margin: 8px 0;
    padding: 10px 14px;
    background: #f8fafc;
    border: 1px solid var(--border);
    border-left: 3px solid #94a3b8;
    border-radius: 0 6px 6px 0;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    line-height: 1.48;
    overflow-x: auto;
    color: #334155;
  }}
  .error-out {{
    background: #fef2f2;
    border: 1px solid #fecaca;
    color: #991b1b;
    padding: 10px 14px;
    border-radius: 6px;
    overflow-x: auto;
  }}
  .chart-wrap {{
    margin: 16px 0;
    text-align: center;
    background: #fff;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px;
  }}
  .chart-wrap img {{
    max-width: 100%;
    height: auto;
    display: block;
    margin: 0 auto;
  }}
  .md-output {{
    margin: 8px 0;
    padding: 10px 14px;
    background: #fbfcfe;
    border: 1px solid #e6ecf4;
    border-radius: 8px;
    font-size: 0.92rem;
  }}
  .md-output p:first-child {{ margin-top: 0; }}
  .md-output p:last-child {{ margin-bottom: 0; }}
  .md-output ul {{ margin: 4px 0; }}
  footer.page-footer {{
    margin-top: 40px;
    padding-top: 18px;
    border-top: 1px solid var(--border);
    font-size: 0.88rem;
    color: var(--muted);
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 10px;
  }}
  .top-btn {{
    position: fixed;
    right: 20px;
    bottom: 20px;
    background: var(--accent);
    color: #fff;
    border: none;
    border-radius: 999px;
    padding: 9px 14px;
    font-family: inherit;
    font-size: 0.84rem;
    font-weight: 600;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.18);
    cursor: pointer;
    text-decoration: none;
    opacity: 0.9;
  }}
  .top-btn:hover {{ opacity: 1; border: none; }}
  @media (max-width: 720px) {{
    .container {{ margin: 0; padding: 20px 16px 40px; border-radius: 0; border: none; }}
    .hero h1 {{ font-size: 1.55rem; }}
    .control-actions {{ gap: 6px; }}
    .ctrl-btn, .ctrl-link {{ font-size: 0.8rem; padding: 5px 9px; }}
    .code-pre {{ font-size: 12.5px; }}
    .top-btn {{ right: 12px; bottom: 12px; padding: 7px 11px; }}
  }}
</style>
</head>
<body id="top">
  {QUICK_NAV_HTML}
  <main class="container">
    {"".join(body_parts)}
    <footer class="page-footer">
      <span>클릭에서 구매까지: 온라인 쇼핑 행동 패턴 분석 · 이일우 · 정서진 (21501755)</span>
      <span><a href="./final_shopping_tutorial_v3.ipynb" download>원본 Notebook (.ipynb)</a> · <a href="#top">맨 위로 ↑</a></span>
    </footer>
  </main>
  <a href="#top" class="top-btn" aria-label="맨 위로 이동">↑ 맨 위로</a>
  <script>
    function setCodeMode(mode) {{
      document.body.classList.toggle('hide-core-code', mode === 'results');
      document.querySelectorAll('details.code-fold').forEach(function(el) {{
        el.open = (mode === 'all');
      }});
      document.querySelectorAll('.mode-btn').forEach(function(btn) {{
        var active = btn.getAttribute('data-mode') === mode;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      }});
    }}
    function toggleAuxTables(btn) {{
      var nodes = Array.from(document.querySelectorAll('details.output-fold, .native-details-wrap details'));
      var allOpen = nodes.length > 0 && nodes.every(function(el) {{ return el.open; }});
      nodes.forEach(function(el) {{ el.open = !allOpen; }});
      btn.textContent = allOpen ? '보조 표 모두 펼치기' : '보조 표 모두 접기';
    }}
    function copyCode(btn) {{
      var pre = btn.closest('.code-box').querySelector('pre.code-pre code');
      if (!pre) return;
      navigator.clipboard.writeText(pre.innerText).then(function() {{
        var prev = btn.textContent;
        btn.textContent = '복사됨';
        setTimeout(function() {{ btn.textContent = prev; }}, 1400);
      }});
    }}
    function updateTableScrollHints() {{
      document.querySelectorAll('.table-wrap').forEach(function(wrap) {{
        var overflows = wrap.scrollWidth > wrap.clientWidth + 4;
        wrap.classList.toggle('is-scrollable', overflows);
        if (overflows && !wrap.querySelector(':scope > .scroll-hint')) {{
          var hint = document.createElement('div');
          hint.className = 'scroll-hint';
          hint.textContent = '↔ 좌우로 스크롤하여 전체 열 보기';
          wrap.insertBefore(hint, wrap.firstChild);
        }}
      }});
    }}
    document.addEventListener('DOMContentLoaded', updateTableScrollHints);
    window.addEventListener('resize', updateTableScrollHints);
    document.addEventListener('toggle', function() {{
      setTimeout(updateTableScrollHints, 30);
    }}, true);
  </script>
</body>
</html>
"""
    out_path.write_text(page_html, encoding="utf-8")
    print(f"Built {out_path} ({len(page_html):,} bytes)")


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage: python scripts/build_html.py <input.ipynb> <output.html>")
        sys.exit(1)
    build_html(Path(sys.argv[1]), Path(sys.argv[2]))


if __name__ == "__main__":
    main()
