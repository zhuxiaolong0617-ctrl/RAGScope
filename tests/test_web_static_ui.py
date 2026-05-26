from pathlib import Path


STATIC_DIR = Path("src/rag_app/web/static")


def read_static_file(name: str) -> str:
    return (STATIC_DIR / name).read_text(encoding="utf-8")


def test_index_uses_two_column_learning_workbench():
    html = read_static_file("index.html")

    assert 'class="top-bar"' in html
    assert 'class="taskbench"' in html
    assert 'class="control-rail"' in html
    assert 'class="result-rail"' in html
    assert "操作控制台" in html
    assert "答案与证据" in html
    assert "历史复盘" in html


def test_css_bounds_long_reading_regions():
    css = read_static_file("styles.css")

    assert ".taskbench" in css
    assert ".answer-box" in css
    assert ".evidence-window" in css
    assert ".history-list" in css
    assert "overflow-y: auto" in css
    assert "max-height" in css


def test_javascript_renders_chinese_evaluation_actions():
    js = read_static_file("app.js")

    assert "清空标记" in js
    assert "evaluation-pass" in js
    assert "evaluation-partial" in js
    assert "evaluation-fail" in js
    assert "暂无来源。" in js
