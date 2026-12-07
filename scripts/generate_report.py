"""Generate visual diagrams and Word (.docx) report for the CI/CD pipeline lab."""

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "report_assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Calibri"]
plt.rcParams["axes.unicode_minus"] = False


def draw_box(ax, x, y, w, h, title, subtitle, facecolor, edgecolor, title_color="#0F172A"):
    """Draw a rounded box with centered title and subtitle."""
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=1.8,
    )
    ax.add_patch(patch)
    ax.text(
        x + w / 2,
        y + h * 0.64,
        title,
        ha="center",
        va="center",
        fontsize=9.5,
        fontweight="bold",
        color=title_color,
    )
    ax.text(
        x + w / 2,
        y + h * 0.30,
        subtitle,
        ha="center",
        va="center",
        fontsize=7.8,
        color="#334155",
    )


def create_continuous_testing_diagram() -> Path:
    """Create Fig 1: Continuous Testing process schema."""
    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=300)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    ax.text(
        6.0,
        5.82,
        "Схема процесса непрерывного тестирования (Continuous Testing) в CI/CD",
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        6.0,
        5.48,
        "Принцип Shift-Left, автоматические проверки на каждом этапе и быстрая обратная связь (Continuous Feedback)",
        ha="center",
        va="center",
        fontsize=9.2,
        color="#475569",
    )

    # Top row: 6 core pipeline nodes (y = 3.55 .. 4.75)
    boxes = [
        (0.35, 3.65, 1.65, 1.15, "1. Git", "Commit / PR\nHook Trigger", "#EFF6FF", "#2563EB"),
        (2.25, 3.65, 1.65, 1.15, "2. Build", "pip check + compile\ntar.gz + SHA256", "#F0FDF4", "#16A34A"),
        (4.15, 3.65, 1.80, 1.15, "3. Unit Tests", "pytest (44 теста)\nJUnit XML + Coverage", "#FEFCE8", "#CA8A04"),
        (6.20, 3.65, 1.80, 1.15, "4. Static Analysis", "Ruff, Pylint, Bandit\nSonarQube / Cloud", "#FFF7ED", "#EA580C"),
        (8.25, 3.65, 1.65, 1.15, "5. Quality Gate", "Пороги: Cov >= 85%\nPylint >= 8.5, 0 Err", "#FDF2F8", "#DB2777"),
        (10.15, 3.65, 1.50, 1.15, "6. Deploy", "Staging Release\nManifest JSON", "#F0FDFA", "#0D9488"),
    ]
    for b in boxes:
        draw_box(ax, *b)

    # Forward arrows between top boxes
    arrow_xs = [(2.02, 2.23), (3.92, 4.13), (5.97, 6.18), (8.02, 8.23), (9.92, 10.13)]
    for x1, x2 in arrow_xs:
        ax.annotate(
            "",
            xy=(x2, 4.22),
            xytext=(x1, 4.22),
            arrowprops={"arrowstyle": "->", "lw": 2.0, "color": "#1E293B"},
        )

    # Middle row: Artifacts & Reports storage (y = 1.95 .. 2.95)
    draw_box(
        ax,
        2.6,
        1.95,
        6.8,
        0.95,
        "Хранилище артефактов и отчётов (GitHub Actions Artifacts)",
        "junit-report.xml  |  coverage.xml / htmlcov  |  pylint/ruff/bandit JSON  |  quality-gate-result.json",
        "#F8FAFC",
        "#64748B",
    )

    for src_x in [3.08, 5.05, 7.10, 9.08]:
        ax.annotate(
            "",
            xy=(src_x, 2.93),
            xytext=(src_x, 3.62),
            arrowprops={"arrowstyle": "->", "lw": 1.3, "ls": "--", "color": "#64748B"},
        )

    # Bottom row: Continuous Feedback & Notification loop (y = 0.45 .. 1.35)
    draw_box(
        ax,
        1.1,
        0.45,
        9.8,
        0.95,
        "Механизм непрерывной обратной связи и уведомлений (Continuous Feedback & Notifications)",
        "GitHub Step Summary / PR Checks  |  Slack & Telegram Webhook Alerts  |  Мгновенный возврат дефекта разработчику (Commit Fix)",
        "#FEF2F2",
        "#DC2626",
    )

    # Feedback arrow from Quality Gate / Test failure down to Notification and back to Git
    ax.annotate(
        "",
        xy=(1.18, 3.62),
        xytext=(1.18, 1.43),
        arrowprops={"arrowstyle": "->", "lw": 2.0, "color": "#DC2626"},
    )
    ax.text(
        1.28,
        2.45,
        "Исправление\nи повторный Push",
        fontsize=8.0,
        color="#B91C1C",
        fontweight="bold",
        va="center",
    )

    ax.annotate(
        "",
        xy=(9.6, 1.43),
        xytext=(9.6, 3.62),
        arrowprops={"arrowstyle": "->", "lw": 1.6, "color": "#DC2626"},
    )
    ax.text(
        9.72,
        2.45,
        "Fail / Pass\nСтатус",
        fontsize=8.0,
        color="#B91C1C",
        fontweight="bold",
        va="center",
    )

    out_path = ASSETS_DIR / "fig1_continuous_testing_schema.png"
    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def create_pipeline_runs_diagram() -> Path:
    """Create Fig 2: Visual comparison of the 3 real pipeline runs."""
    fig, ax = plt.subplots(figsize=(12, 5.4), dpi=300)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.4)
    ax.axis("off")

    ax.text(
        6.0,
        5.05,
        "Демонстрация работы конвейера CI/CD: Git -> Build -> Test -> Analysis -> Quality Gate -> Deploy",
        ha="center",
        va="center",
        fontsize=12.8,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        6.0,
        4.72,
        "Трассировка трёх реальных запусков: эталонный прогон, сбой на этапе Test и восстановление после исправления",
        ha="center",
        va="center",
        fontsize=9.0,
        color="#475569",
    )

    stages = ["Git", "Build", "Test", "Analysis", "Quality Gate", "Deploy", "Notify"]
    x_positions = [1.85, 3.25, 4.65, 6.05, 7.45, 8.85, 10.25]
    box_w = 1.18
    box_h = 0.72

    runs = [
        {
            "label": "Run #1\n0147cfd\n(v1.0.0)",
            "y": 3.45,
            "statuses": [
                ("PASS", "0.21s", "#DCFCE7", "#16A34A"),
                ("PASS", "7.23s", "#DCFCE7", "#16A34A"),
                ("44/44 OK", "8.33s", "#DCFCE7", "#16A34A"),
                ("10.0 / 10", "7.97s", "#DCFCE7", "#16A34A"),
                ("PASS", "1.59s", "#DCFCE7", "#16A34A"),
                ("DEPLOYED", "0.01s", "#CCFBF1", "#0D9488"),
                ("OK", "0.45s", "#E0F2FE", "#0284C7"),
            ],
        },
        {
            "label": "Run #2\ne6abc1d\n(v1.0.1-fail)",
            "y": 2.05,
            "statuses": [
                ("PASS", "0.20s", "#DCFCE7", "#16A34A"),
                ("PASS", "7.18s", "#DCFCE7", "#16A34A"),
                ("1 FAILED", "6.42s", "#FEE2E2", "#DC2626"),
                ("SKIPPED", "Blocked", "#F1F5F9", "#94A3B8"),
                ("SKIPPED", "Blocked", "#F1F5F9", "#94A3B8"),
                ("BLOCKED", "No Deploy", "#F1F5F9", "#94A3B8"),
                ("ALERT", "0.56s", "#FEF3C7", "#D97706"),
            ],
        },
        {
            "label": "Run #3\nb427eea\n(v1.0.2)",
            "y": 0.65,
            "statuses": [
                ("PASS", "0.19s", "#DCFCE7", "#16A34A"),
                ("PASS", "6.52s", "#DCFCE7", "#16A34A"),
                ("44/44 OK", "6.82s", "#DCFCE7", "#16A34A"),
                ("10.0 / 10", "8.54s", "#DCFCE7", "#16A34A"),
                ("PASS", "1.81s", "#DCFCE7", "#16A34A"),
                ("DEPLOYED", "0.02s", "#CCFBF1", "#0D9488"),
                ("OK", "0.80s", "#E0F2FE", "#0284C7"),
            ],
        },
    ]

    for idx, st_name in enumerate(stages):
        ax.text(
            x_positions[idx] + box_w / 2,
            4.35,
            st_name,
            ha="center",
            va="center",
            fontsize=9.5,
            fontweight="bold",
            color="#1E293B",
        )

    for run in runs:
        y = run["y"]
        ax.text(
            0.9,
            y + box_h / 2,
            run["label"],
            ha="center",
            va="center",
            fontsize=8.8,
            fontweight="bold",
            color="#0F172A",
        )
        for idx, (st_text, sub_text, fc, ec) in enumerate(run["statuses"]):
            x = x_positions[idx]
            draw_box(ax, x, y, box_w, box_h, st_text, sub_text, fc, ec)
            if idx < len(stages) - 1:
                ax.annotate(
                    "",
                    xy=(x_positions[idx + 1] - 0.02, y + box_h / 2),
                    xytext=(x + box_w + 0.02, y + box_h / 2),
                    arrowprops={"arrowstyle": "->", "lw": 1.4, "color": "#475569"},
                )

    out_path = ASSETS_DIR / "fig2_cicd_pipeline_runs.png"
    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def create_coverage_and_metrics_chart() -> Path:
    """Create Fig 3: Module Coverage and Stage Duration charts."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.4), dpi=300)

    modules = ["__init__.py\n(6 stmts)", "models.py\n(7 stmts)", "validator.py\n(32 stmts)", "pricing.py\n(44 stmts)", "inventory.py\n(48 stmts)"]
    line_cov = [100.0, 100.0, 100.0, 100.0, 100.0]
    branch_cov = [100.0, 100.0, 100.0, 100.0, 100.0]

    x = range(len(modules))
    w = 0.35
    ax1.bar([i - w / 2 for i in x], line_cov, width=w, color="#2563EB", label="Покрытие строк (Line %)")
    ax1.bar([i + w / 2 for i in x], branch_cov, width=w, color="#10B981", label="Покрытие веток (Branch %)")
    ax1.axhline(85.0, color="#DC2626", linestyle="--", linewidth=1.8, label="Порог Quality Gate (85%)")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(modules, fontsize=8.3)
    ax1.set_ylim(0, 118)
    ax1.set_ylabel("Покрытие (%)", fontsize=9.5, fontweight="bold")
    ax1.set_title("Покрытие кода тестами по модулям (137 строк, 58 веток)", fontsize=10.5, fontweight="bold")
    ax1.grid(axis="y", linestyle=":", alpha=0.6)
    ax1.legend(loc="lower right", fontsize=8.0)

    # Stage duration comparison Run 1, Run 2 (Fail), Run 3 (Fix)
    stage_names = ["Git", "Build", "Test", "Analysis", "Quality Gate", "Deploy", "Notify"]
    r1_dur = [0.21, 7.23, 8.33, 7.97, 1.59, 0.01, 0.45]
    r2_dur = [0.20, 7.18, 6.42, 0.0, 0.0, 0.0, 0.56]
    r3_dur = [0.19, 6.52, 6.82, 8.54, 1.81, 0.02, 0.80]

    sx = range(len(stage_names))
    bw = 0.26
    ax2.bar([i - bw for i in sx], r1_dur, width=bw, color="#3B82F6", label="Run #1 (Pass, 25.8s)")
    ax2.bar(list(sx), r2_dur, width=bw, color="#EF4444", label="Run #2 (Fail, 14.4s)")
    ax2.bar([i + bw for i in sx], r3_dur, width=bw, color="#16A34A", label="Run #3 (Fix, 24.7s)")
    ax2.set_xticks(list(sx))
    ax2.set_xticklabels(stage_names, fontsize=8.2, rotation=15)
    ax2.set_ylabel("Длительность (сек)", fontsize=9.5, fontweight="bold")
    ax2.set_title("Время выполнения этапов CI/CD по прогонам", fontsize=10.5, fontweight="bold")
    ax2.grid(axis="y", linestyle=":", alpha=0.6)
    ax2.legend(loc="upper right", fontsize=8.0)

    out_path = ASSETS_DIR / "fig3_coverage_and_quality.png"
    fig.tight_layout()
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


# --- Word (.docx) helper utilities ---
def set_cell_bg(cell, fill_hex: str) -> None:
    tc_pr = cell._element.get_or_add_tcPr()
    tc_pr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top=90, bottom=90, left=130, right=130) -> None:
    tc_pr = cell._element.get_or_add_tcPr()
    tc_pr.append(
        parse_xml(
            f'<w:tcMar {nsdecls("w")}>'
            f'<w:top w:w="{top}" w:type="dxa"/>'
            f'<w:left w:w="{left}" w:type="dxa"/>'
            f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
            f'<w:right w:w="{right}" w:type="dxa"/>'
            f"</w:tcMar>"
        )
    )


def set_cell_borders(cell, color="CBD5E1", sz="4") -> None:
    tc_pr = cell._element.get_or_add_tcPr()
    tc_pr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f"</w:tcBorders>"
        )
    )


def add_heading(doc, text: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.keep_with_next = True
    if level == 1:
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(5)
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(14.5)
        r.font.bold = True
        r.font.color.rgb = RGBColor(30, 58, 138)
    else:
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text)
        r.font.name = "Calibri"
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = RGBColor(37, 99, 235)


def add_para(doc, text: str, bold_prefix: str = "") -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.font.name = "Calibri"
        rb.font.size = Pt(10.5)
        rb.font.bold = True
        rb.font.color.rgb = RGBColor(15, 23, 42)
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.color.rgb = RGBColor(30, 41, 59)


def add_code_block(doc, code_text: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    cell = table.cell(0, 0)
    cell.width = Inches(6.7)
    set_cell_bg(cell, "F1F5F9")
    set_cell_margins(cell, top=110, bottom=110, left=160, right=160)
    tc_pr = cell._element.get_or_add_tcPr()
    tc_pr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            f'<w:left w:val="single" w:sz="20" w:space="0" w:color="2563EB"/>'
            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            f"</w:tcBorders>"
        )
    )
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.1
    run = p.add_run(code_text.strip())
    run.font.name = "Consolas"
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(30, 41, 59)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_styled_table(doc, headers: list[str], rows: list[list[str]], col_widths: list[float]) -> None:
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.width = Inches(col_widths[j])
        set_cell_bg(cell, "1E3A8A")
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
        set_cell_borders(cell, color="1E3A8A")
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.font.name = "Calibri"
        r.font.size = Pt(9.5)
        r.font.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)

    for i, row in enumerate(rows):
        bg = "FFFFFF" if i % 2 == 0 else "F8FAFC"
        for j, val in enumerate(row):
            cell = table.cell(i + 1, j)
            cell.width = Inches(col_widths[j])
            set_cell_bg(cell, bg)
            set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
            set_cell_borders(cell, color="CBD5E1")
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.name = "Calibri"
            r.font.size = Pt(9.2)
            r.font.color.rgb = RGBColor(15, 23, 42)
            if "FAIL" in val or "FAILED" in val or "BLOCKED" in val:
                r.font.bold = True
                r.font.color.rgb = RGBColor(185, 28, 28)
            elif "PASS" in val or "DEPLOYED" in val or "SUCCESS" in val:
                r.font.bold = True
                r.font.color.rgb = RGBColor(21, 128, 61)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_figure(doc, image_path: Path, caption: str, width_in: float = 6.6) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(image_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.font.name = "Calibri"
    rc.font.size = Pt(9.2)
    rc.font.italic = True
    rc.font.color.rgb = RGBColor(71, 85, 105)


def build_docx(fig1: Path, fig2: Path, fig3: Path) -> Path:
    """Assemble full Word report Otchet_CICD_Pipeline.docx."""
    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)
        ft = section.footer.paragraphs[0]
        ft.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rft = ft.add_run("Практическая работа: Непрерывная интеграция (CI/CD) и непрерывное тестирование | GitHub Actions & Python")
        rft.font.name = "Calibri"
        rft.font.size = Pt(8.5)
        rft.font.color.rgb = RGBColor(148, 163, 184)

    # Title block
    tp = doc.add_paragraph()
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_after = Pt(4)
    r_tag = tp.add_run("ОТЧЁТ ПО ПРАКТИЧЕСКОЙ РАБОТЕ\n")
    r_tag.font.name = "Calibri"
    r_tag.font.size = Pt(11)
    r_tag.font.bold = True
    r_tag.font.color.rgb = RGBColor(37, 99, 235)

    r_title = tp.add_run("Построение конвейера CI/CD и организация процесса непрерывного тестирования (Continuous Testing)")
    r_title.font.name = "Calibri"
    r_title.font.size = Pt(19)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(15, 23, 42)

    sp = doc.add_paragraph()
    sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sp.paragraph_format.space_after = Pt(12)
    rs = sp.add_run("Логика конвейера: Git -> Build -> Test -> Analysis -> Quality Gate -> Deploy")
    rs.font.name = "Calibri"
    rs.font.size = Pt(11)
    rs.font.italic = True
    rs.font.color.rgb = RGBColor(100, 116, 139)

    add_styled_table(
        doc,
        ["Параметр", "Значение"],
        [
            ["Дисциплина", "Тестирование и контроль качества программного обеспечения"],
            ["Объект разработки", "Сервис обработки заказов order_engine (Python 3.14, 5 модулей)"],
            ["Система контроля версий", "Git (ветка main, коммиты 0147cfd -> e6abc1d -> b427eea, теги v1.0.0 - v1.0.2)"],
            ["Выбранная CI/CD платформа", "GitHub Actions (.github/workflows/ci.yml) + локальный раннер run_local_pipeline.py"],
            ["Тестирование и покрытие", "pytest 9.1.1, pytest-cov 7.1.0, JUnit XML, Cobertura XML, HTML Report"],
            ["Статический анализ и Quality Gate", "Ruff 0.17.1, Pylint 4.1.3, Bandit 1.9.4, SonarQube/SonarCloud (sonar-project.properties)"],
        ],
        [2.3, 4.4],
    )

    # Section 1
    add_heading(doc, "1. Создание Git-репозитория, структура проекта и зависимости")
    add_para(
        doc,
        "В директории cicd_pipeline_lab инициализирован локальный Git-репозиторий с основной веткой main (git init -b main). "
        "Разработан модульный программный проект order_engine, выполняющий валидацию заказов, расчёт скидок, налогов, доставки и управление остатками на складе.",
    )
    add_para(
        doc,
        "В корне репозитория создан файл зависимостей requirements.txt (инструменты тестирования, расчёта покрытия и статического анализа) и pyproject.toml с конфигурацией pytest, coverage, ruff и pylint.",
    )
    add_code_block(
        doc,
        "requirements.txt:\n"
        "pytest>=8.0.0\npytest-cov>=5.0.0\ncoverage>=7.5.0\nruff>=0.4.0\n"
        "pylint>=3.0.0\nbandit>=1.7.8\nPyYAML>=6.0.1",
    )

    # Section 2
    add_heading(doc, "2. Модульные тесты (Unit Tests) и выбор платформы CI/CD")
    add_para(
        doc,
        "Набор модульных тестов размещён в каталоге tests/ и включает 44 тестовых сценария в трёх файлах: "
        "tests/test_inventory.py (10 тестов), tests/test_pricing.py (16 тестов) и tests/test_validator.py (18 тестов). "
        "Использованы фикстуры pytest, параметризация (@pytest.mark.parametrize) и проверка граничных исключений (pytest.raises).",
    )
    add_para(
        doc,
        "В качестве платформы непрерывной интеграции выбрана GitHub Actions, поскольку она нативно интегрируется с Git-репозиториями GitHub, "
        "описывается декларативным YAML-файлом (.github/workflows/ci.yml), поддерживает граф зависимостей заданий (needs), матричные сборки, "
        "встроенное хранилище артефактов (actions/upload-artifact@v4) и простую интеграцию с SonarCloud и Webhook-уведомлениями.",
    )

    # Section 3
    add_heading(doc, "3. Архитектура конвейера CI/CD и настройка этапов")
    add_para(
        doc,
        "Рабочий процесс .github/workflows/ci.yml строго реализует сквозную цепочку Git -> Build -> Test -> Analysis -> Quality Gate -> Deploy, "
        "дополненную обязательным этапом уведомлений (notify с условием if: always()).",
    )
    add_styled_table(
        doc,
        ["Этап (Job)", "Зависимости (needs)", "Выполняемые операции и инструменты", "Выходные артефакты"],
        [
            ["1. Git", "trigger: push / PR", "actions/checkout@v4 (fetch-depth: 0 для Sonar)", "Исходный код и Git-история"],
            ["2. Build", "checkout", "pip check, compileall, smoke-import, сборка .tar.gz и SHA-256", "artifacts/dist/order_engine-*.tar.gz"],
            ["3. Test", "needs: build", "pytest --junitxml + pytest-cov (xml, json, html, term-missing)", "junit-report.xml, coverage.xml/json, htmlcov/"],
            ["4. Analysis", "needs: test", "Ruff (AST-линтер), Pylint (оценка /10), Bandit (SAST), SonarCloud", "ruff-report.json, pylint-report.json, bandit-report.json"],
            ["5. Quality Gate", "needs: [test, analysis]", "scripts/quality_gate.py + sonar.qualitygate.wait=true", "quality-gate-result.json, quality-gate-summary.md"],
            ["6. Deploy", "needs: [build, quality_gate]", "Проверка SHA-256 и развёртывание в staging (только ветка main)", "artifacts/deploy/deployment-manifest.json"],
            ["7. Notify", "needs: all, if: always()", "scripts/notify.py — формирование JSON-сводки и Webhook Slack/TG", "notification-payload.json"],
        ],
        [1.1, 1.3, 2.5, 1.8],
    )

    # Section 4
    add_heading(doc, "4. Среда выполнения и демонстрация трёх прогонов конвейера")
    add_para(
        doc,
        "Синтаксис .github/workflows/ci.yml провалидирован парсером PyYAML (обнаружены все 6 job-заданий: build, test, analysis, quality_gate, deploy, notify). "
        "Поскольку удалённый репозиторий на GitHub в текущей сессии не подключён (утилита gh и SSH-ключи не настроены), все этапы конвейера были реально выполнены локально "
        "через скрипт-оркестратор scripts/run_local_pipeline.py, воспроизводящий точную логику DAG и команды workflow. Для запуска на облачных раннерах GitHub Actions достаточно выполнить git remote add origin и git push -u origin main.",
    )
    add_figure(
        doc,
        fig2,
        "Рисунок 1. Демонстрация конвейера CI/CD на трёх реальных коммитах: Run #1 (успех), Run #2 (сбой теста), Run #3 (исправление и деплой).",
    )

    add_heading(doc, "4.1. Эталонный прогон Run #1 (коммит 0147cfd, тег v1.0.0)", level=2)
    add_para(
        doc,
        "На исходном коммите 0147cfd конвейер успешно прошёл все этапы за 25.79 с: сборка пакета (order_engine-0147cfd.tar.gz), "
        "44 из 44 модульных тестов пройдены, покрытие строк и ветвлений 100.00%, Ruff — 0 замечаний, Pylint — 10.00/10.00, Bandit — 0 уязвимостей. "
        "Quality Gate подтвердил соответствие всем 5 критериям, и релизный пакет был развёрнут в staging.",
    )

    add_heading(doc, "4.2. Моделирование сбоя Run #2 и анализ неуспешного конвейера (коммит e6abc1d, тег v1.0.1-fail)", level=2)
    add_para(
        doc,
        "В файл tests/test_pricing.py (функция test_apply_discount_vip20, строка 37) намеренно внесено ошибочное ожидание: assert discounted == 850.0 вместо корректного 800.0 (скидка 20% от 1000.0). "
        "После фиксации коммита e6abc1d повторный запуск конвейера завершился с кодом возврата 1 на этапе Test.",
    )
    add_code_block(
        doc,
        "Фрагмент реального журнала artifacts_runs/run2_fail/logs/03_test.log:\n"
        "tests/test_pricing.py::test_apply_discount_vip20 FAILED [ 38%]\n"
        "__________________________ test_apply_discount_vip20 __________________________\n"
        "    discounted, amount = apply_discount(1000.0, \"VIP20\")\n"
        ">   assert discounted == 850.0\n"
        "E   assert 800.0 == 850.0\n"
        "tests\\test_pricing.py:37: AssertionError\n"
        "FAILED tests/test_pricing.py::test_apply_discount_vip20 - assert 800.0 == 850.0\n"
        "======================== 1 failed, 43 passed in 2.47s =========================",
    )
    add_para(
        doc,
        "Последствия сбоя в конвейере: этап Test сохранил диагностические артефакты (junit-report.xml с failures=\"1\"), "
        "последующие этапы Analysis, Quality Gate и Deploy были автоматически заблокированы (SKIPPED), "
        "а этап Notify сформировал оповещение о сбое [FAIL] CI/CD Pipeline FAILED on main (e6abc1d).",
    )

    add_heading(doc, "4.3. Исправление ошибки и повторный запуск Run #3 (коммит b427eea, тег v1.0.2)", level=2)
    add_para(
        doc,
        "После анализа JUnit-отчёта утверждение в tests/test_pricing.py:37 восстановлено до assert discounted == 800.0 (коммит b427eea). "
        "Повторный запуск конвейера завершился со статусом PASSED: все 44 теста пройдены за 2.06 с, Quality Gate пройден, артефакт order_engine-b427eea.tar.gz "
        "(SHA-256: d65e129ab9497a61eb3d5c01daa82da1e12fae1042e246ec8de2596fae3c9e59) развёрнут в staging.",
    )

    # Section 5
    add_heading(doc, "5. Анализ покрытия кода, статический анализ и Quality Gate")
    add_figure(
        doc,
        fig3,
        "Рисунок 2. Покрытие строк и ветвлений по модулям (слева) и длительность этапов по трём запускам (справа).",
    )
    add_styled_table(
        doc,
        ["Критерий Quality Gate", "Факт (Run #3)", "Порог допуска", "Статус"],
        [
            ["Упавшие/ошибочные тесты (JUnit failures + errors)", "0 (44 / 44 пройдено)", "== 0", "PASS"],
            ["Покрытие кода строками (Line Coverage)", "100.00% (137 / 137)", ">= 85.00%", "PASS"],
            ["Покрытие ветвлений (Branch Coverage)", "100.00% (58 / 58)", "Информационно", "PASS"],
            ["Оценка качества кода Pylint", "10.00 / 10.00 (0 замечаний)", ">= 8.50", "PASS"],
            ["Нарушения стиля и импортов Ruff", "0 нарушений", "== 0", "PASS"],
            ["Уязвимости безопасности Bandit (HIGH / MEDIUM)", "0 (0 LOW)", "== 0", "PASS"],
        ],
        [2.7, 1.7, 1.3, 1.0],
    )
    add_para(
        doc,
        "Для интеграции с SonarQube / SonarCloud подготовлен файл sonar-project.properties, связывающий пути исходного кода (src/order_engine), "
        "тестов (tests), отчёты pytest (artifacts/junit-report.xml) и покрытия Cobertura XML (artifacts/coverage.xml), а также флаг sonar.qualitygate.wait=true.",
    )

    # Section 6
    add_heading(doc, "6. Артефакты тестирования и механизм уведомлений (Notifications)")
    add_para(
        doc,
        "На каждом прогоне (включая неуспешный Run #2 благодаря условию if: always() в actions/upload-artifact@v4) сохраняются структурированные артефакты "
        "в каталоге artifacts/ и архиве снимков artifacts_runs/: junit-report.xml, coverage.xml, coverage.json, интерактивный HTML-отчёт htmlcov/, "
        "ruff-report.json, pylint-report.json, bandit-report.json, quality-gate-result.json, deployment-manifest.json и полные логи этапов.",
    )
    add_para(
        doc,
        "Механизм уведомлений реализован в задании notify (scripts/notify.py): по завершении конвейера формируется единая сводка по всем этапам "
        "и готовый JSON-payload для отправки в Slack Webhook или Telegram Bot API, а также публикация Markdown-таблицы в GitHub Step Summary ($GITHUB_STEP_SUMMARY). "
        "При сбое на этапе Test разработчик мгновенно получает перечень упавших этапов и ссылку на коммит.",
    )

    # Section 7
    add_heading(doc, "7. Анализ процесса непрерывного тестирования (Continuous Testing) и заключение")
    add_figure(
        doc,
        fig1,
        "Рисунок 3. Схема процесса непрерывного тестирования (Continuous Testing) и цикла обратной связи в CI/CD.",
    )
    add_para(
        doc,
        "Непрерывное тестирование (Continuous Testing) объединяет подход Shift-Left (раннее модульное тестирование и статический анализ до слияния веток) "
        "и автоматизированные ворота качества (Quality Gate) перед развёртыванием. Как показал проведённый эксперимент (Run #2), включение обязательных тестов и анализа "
        "на каждый Git-коммит позволяет локализовать дефект за ~6.4 секунды до попадания кода в среду развёртывания.",
    )
    add_para(
        doc,
        "Заключение: разработанный и проверенный на трёх коммитах (0147cfd -> e6abc1d -> b427eea) конвейер в полной мере реализует требуемую логику "
        "Git -> Build -> Test -> Analysis -> Quality Gate -> Deploy, обеспечивая воспроизводимую сборку, 100%-е покрытие тестами, статический контроль качества, "
        "сохранение артефактов и своевременное уведомление команды.",
        bold_prefix="Итог работы: ",
    )

    out_docx = ROOT / "Otchet_CICD_Pipeline.docx"
    doc.save(out_docx)
    return out_docx


def main() -> int:
    fig1 = create_continuous_testing_diagram()
    fig2 = create_pipeline_runs_diagram()
    fig3 = create_coverage_and_metrics_chart()
    out_docx = build_docx(fig1, fig2, fig3)
    print(f"Generated: {fig1}")
    print(f"Generated: {fig2}")
    print(f"Generated: {fig3}")
    print(f"Generated: {out_docx}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
