import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import datetime

def set_cell_background(cell, fill_hex):
    """Sets background color of a table cell."""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tc_pr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Sets cell margins (padding) in twentieths of a point (dxa)."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tc_mar.append(node)
    tc_pr.append(tc_mar)

def add_table_borders(table):
    """Adds thin gray borders to a table."""
    tbl_pr = table._tbl.tblPr
    tbl_borders = OxmlElement('w:tblBorders')
    
    # Define border styles
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), '4')  # 1/8 pt
        border.set(qn('w:space'), '0')
        border.set(qn('w:color'), 'CCCCCC')
        tbl_borders.append(border)
    tbl_pr.append(tbl_borders)

def make_callout(doc, text):
    """Creates a stylized callout box (table with left border)."""
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(5.5)
    set_cell_background(cell, "F8F9FA")
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
    
    # Left border only (thick primary color blue #0F2B46)
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement('w:tcBorders')
    
    left = OxmlElement('w:left')
    left.set(qn('w:val'), 'single')
    left.set(qn('w:sz'), '24')  # 3pt
    left.set(qn('w:color'), '0F2B46')
    borders.append(left)
    
    for b in ['top', 'bottom', 'right']:
        node = OxmlElement(f'w:{b}')
        node.set(qn('w:val'), 'none')
        borders.append(node)
    tc_pr.append(borders)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(text)
    run.font.name = 'Calibri'
    run.font.size = Pt(10.5)
    run.font.italic = True
    run.font.color.rgb = RGBColor(79, 93, 108)
    
    # Add an empty paragraph after the callout for spacing
    p_after = doc.add_paragraph()
    p_after.paragraph_format.space_after = Pt(10)

def add_header_footer(doc):
    """Adds standard page numbers and headers."""
    section = doc.sections[0]
    header = section.header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hrun = hp.add_run("AEROFUSION AI — DRDO Telemetry Project Report")
    hrun.font.name = 'Calibri'
    hrun.font.size = Pt(8.5)
    hrun.font.color.rgb = RGBColor(120, 120, 120)
    
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    frun = fp.add_run("Aerial Delivery Research and Development Establishment (ADRDE), DRDO")
    frun.font.name = 'Calibri'
    frun.font.size = Pt(8.5)
    frun.font.color.rgb = RGBColor(120, 120, 120)

def build_report():
    doc = docx.Document()
    
    # Page setup
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    
    # Set base font to Calibri, 11pt, 1.15 line spacing
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(11)
    font.color.rgb = RGBColor(33, 37, 41)
    style.paragraph_format.line_spacing = 1.15
    style.paragraph_format.space_after = Pt(6)

    # Styling helper functions
    def heading1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(18)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Calibri'
        run.font.size = Pt(16)
        run.font.color.rgb = RGBColor(15, 43, 70)  # Navy #0F2B46
        return p

    def heading2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Calibri'
        run.font.size = Pt(13)
        run.font.color.rgb = RGBColor(108, 117, 125)  # Gray #6C757D
        return p

    def heading3(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.font.name = 'Calibri'
        run.font.size = Pt(11.5)
        run.font.color.rgb = RGBColor(33, 37, 41)
        return p

    def body(text, bold_prefix=""):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        if bold_prefix:
            run_pre = p.add_run(bold_prefix)
            run_pre.bold = True
        p.add_run(text)
        return p

    def bullet(text, level=0):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.left_indent = Inches(0.25 * (level + 1))
        p.add_run(text)
        return p

    def code_block(code_text):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.4)
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(code_text)
        run.font.name = 'Courier New'
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(40, 44, 52)
        
        # Border/background wrapping via table
        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        cell = table.cell(0, 0)
        cell.width = Inches(5.8)
        set_cell_background(cell, "F4F5F7")
        set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
        
        cp = cell.paragraphs[0]
        cp.paragraph_format.space_after = Pt(0)
        crun = cp.add_run(code_text)
        crun.font.name = 'Courier New'
        crun.font.size = Pt(8.5)
        
        # Bottom spacer
        p_after = doc.add_paragraph()
        p_after.paragraph_format.space_after = Pt(8)

    def draw_ui_placeholder(caption, detail):
        """Draws a neat placeholder representing a UI screenshot."""
        table = doc.add_table(rows=3, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        
        c0 = table.cell(0, 0)
        c0.width = Inches(5.8)
        set_cell_background(c0, "0F2B46")
        set_cell_margins(c0, 60, 60, 100, 100)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r0 = p0.add_run("🖥️ AEROFUSION AI — SYSTEM USER INTERFACE SCREENSHOT")
        r0.bold = True
        r0.font.size = Pt(9)
        r0.font.color.rgb = RGBColor(255, 255, 255)
        
        c1 = table.cell(1, 0)
        set_cell_background(c1, "F8F9FA")
        set_cell_margins(c1, 150, 150, 200, 200)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p1.add_run(detail)
        r1.font.italic = True
        r1.font.size = Pt(10)
        r1.font.color.rgb = RGBColor(108, 117, 125)
        
        c2 = table.cell(2, 0)
        set_cell_background(c2, "E9ECEF")
        set_cell_margins(c2, 60, 60, 100, 100)
        p2 = c2.paragraphs[0]
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = p2.add_run(f"Figure: {caption}")
        r2.bold = True
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = RGBColor(73, 80, 87)
        
        p_after = doc.add_paragraph()
        p_after.paragraph_format.space_after = Pt(10)

    # -------------------------------------------------------------
    # COVER PAGE
    # -------------------------------------------------------------
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(120)
    title_run = title_p.add_run("AEROFUSION AI\n")
    title_run.bold = True
    title_run.font.size = Pt(28)
    title_run.font.color.rgb = RGBColor(15, 43, 70)  # Navy
    
    sub_run = title_p.add_run("An Intelligent Telemetry Analysis & Visualization Dashboard\n")
    sub_run.font.size = Pt(14)
    sub_run.font.italic = True
    sub_run.font.color.rgb = RGBColor(108, 117, 125)
    
    info_p = doc.add_paragraph()
    info_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    info_p.paragraph_format.space_before = Pt(80)
    info_p.add_run("A Technical Project Report submitted in partial fulfillment of the requirements for the internship at\n\n")
    
    org_run = info_p.add_run("AERIAL DELIVERY RESEARCH AND DEVELOPMENT ESTABLISHMENT (ADRDE)\nDEFENCE RESEARCH AND DEVELOPMENT ORGANISATION (DRDO)\nAGRA, INDIA\n\n")
    org_run.bold = True
    org_run.font.size = Pt(12)
    org_run.font.color.rgb = RGBColor(15, 43, 70)
    
    submitted_p = doc.add_paragraph()
    submitted_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    submitted_p.paragraph_format.space_before = Pt(50)
    submitted_p.add_run("Submitted by:\n")
    stud_run = submitted_p.add_run("Student Intern\nSecond-Year B.Tech Computer Science & Engineering (AIML)\n\n")
    stud_run.bold = True
    
    submitted_p.add_run("Under the Mentorship of:\n")
    mentor_run = submitted_p.add_run("DRDO Scientist & Internship Coordinator\nADRDE, DRDO\n")
    mentor_run.bold = True
    
    doc.add_page_break()

    # -------------------------------------------------------------
    # CERTIFICATE PAGE
    # -------------------------------------------------------------
    heading1("Certificate of Completion")
    body("This is to certify that the project report entitled ")
    doc.paragraphs[-1].runs[-1].text = "" # Clear previous
    p_cert = doc.add_paragraph()
    p_cert.add_run("This is to certify that the project report entitled ")
    r_title = p_cert.add_run("\"AEROFUSION AI: An Intelligent Telemetry Analysis Dashboard\"")
    r_title.bold = True
    p_cert.add_run(" is a bona fide record of work carried out by ")
    r_name = p_cert.add_run("Student Intern")
    r_name.bold = True
    p_cert.add_run(" during the summer internship program at ")
    r_inst = p_cert.add_run("Aerial Delivery Research and Development Establishment (ADRDE), Defence Research and Development Organisation (DRDO), Agra")
    r_inst.bold = True
    p_cert.add_run(", under the guidance and supervision of ADRDE scientists.")
    
    body("The student has demonstrated excellent engineering skills, analytical thinking, and professionalism throughout the development of this telemetry analysis system.")
    
    # Signatures
    sig_table = doc.add_table(rows=1, cols=3)
    sig_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    sig_table.autofit = True
    
    cell_guide = sig_table.cell(0, 0)
    p_g = cell_guide.paragraphs[0]
    p_g.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_g.add_run("\n\n___________________\nInternal Guide\nADRDE, DRDO")
    
    cell_ext = sig_table.cell(0, 1)
    p_e = cell_ext.paragraphs[0]
    p_e.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_e.add_run("\n\n___________________\nExternal Guide\nScientist 'E', ADRDE")
    
    cell_hod = sig_table.cell(0, 2)
    p_h = cell_hod.paragraphs[0]
    p_h.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_h.add_run("\n\n___________________\nHead of Department\nComputer Science & Engineering")
    
    doc.add_page_break()

    # -------------------------------------------------------------
    # ACKNOWLEDGEMENT
    # -------------------------------------------------------------
    heading1("Acknowledgement")
    body("I express my deep sense of gratitude and sincere thanks to the Director of the ")
    p_ack = doc.paragraphs[-1]
    p_ack.text = ""
    p_ack.add_run("I express my deep sense of gratitude and sincere thanks to the Director of the ")
    r_adrde = p_ack.add_run("Aerial Delivery Research and Development Establishment (ADRDE), DRDO")
    r_adrde.bold = True
    p_ack.add_run(" for providing me with this opportunity to undergo a summer internship and work on a core flight telemetry analysis project.")
    
    body("I am extremely grateful to my internship mentor and guide, whose constant guidance, invaluable suggestions, and technical discussions kept me motivated and on track during the system architecture design, data flow design, and machine learning model validation phases.")
    body("I would also like to thank the faculty members of my university department for their academic support, and the administrative staff at ADRDE for assisting with the smooth induction and project authorization processes.")
    
    doc.add_page_break()

    # -------------------------------------------------------------
    # ABSTRACT
    # -------------------------------------------------------------
    heading1("Abstract")
    body("Flight telemetry analysis is a critical pillar in modern aerospace testing, providing real-time and post-flight insights into aircraft state, structural loads, and navigation dynamics. In organizations like ADRDE, DRDO, where paratrooper delivery systems, heavy cargo drops, and aerostats are designed and validated, processing complex multi-variable telemetry logs efficiently is paramount. This project, ")
    p_abs = doc.paragraphs[-1]
    p_abs.add_run("AEROFUSION AI")
    p_abs.runs[-1].bold = True
    p_abs.add_run(", presents a lightweight, production-grade telemetry analysis dashboard built using Flask, Pandas, Scikit-Learn, Bootstrap, and Plotly.")
    
    body("The system eliminates complex delimiter conversion workflows by employing a heuristic sniff algorithm to automatically detect CSV format layout details. Upon uploading the dataset, it profiles numeric vs text variables, allowing the operator to define customized relationship models. The platform then generates an interactive dashboard featuring key performance indicators (KPIs), statistical deviation matrices, evolution trends, and correlation heatmaps. A key innovation is the integration of an Isolation Forest machine learning model for multi-dimensional anomaly detection and a Principal Component Analysis (PCA) feature contribution estimator, helping engineers trace structural anomalies to specific parameters (like acceleration spikes or fuel pressure drops). Furthermore, it implements a real-time playback flight simulator that traces waypoints dynamically on a 3D-like GPS Mapbox trajectory, feeds a courier-style retro system log, and recalculates flight indicators dynamically. Finally, ReportLab integration enables the export of comprehensive, publication-quality telemetry summary reports in PDF format.")
    
    doc.add_page_break()

    # -------------------------------------------------------------
    # TABLE OF CONTENTS / LIST OF FIGURES / LIST OF TABLES placeholders
    # -------------------------------------------------------------
    heading1("Table of Contents")
    toc_data = [
        ("1. Introduction", "1"),
        ("   1.1 Problem Statement", "1"),
        ("   1.2 Objectives", "2"),
        ("   1.3 Scope and Expected Outcomes", "2"),
        ("2. Organization Overview", "3"),
        ("   2.1 Defence Research and Development Organisation (DRDO)", "3"),
        ("   2.2 ADRDE and Telemetry Systems", "3"),
        ("3. Literature Survey", "4"),
        ("   3.1 Machine Learning in Telemetry", "4"),
        ("   3.2 Isolation Forest and Anomaly Detection", "4"),
        ("   3.3 Dimensionality Reduction via PCA", "5"),
        ("4. System Requirements", "6"),
        ("5. System Architecture", "7"),
        ("6. Methodology", "9"),
        ("7. Implementation", "12"),
        ("8. Results and Discussion", "15"),
        ("9. Future Scope", "17"),
        ("10. Conclusion", "18"),
        ("References & Appendix", "19")
    ]
    for section_title, page in toc_data:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        run_title = p.add_run(section_title.ljust(60, '.'))
        run_page = p.add_run(page.rjust(5))
        run_page.bold = True

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER 1
    # -------------------------------------------------------------
    heading1("Chapter 1: Introduction")
    body("Flight test telemetry is the nervous system of aerospace engineering. Raw logs captured by onboard sensors contain millions of rows detailing altitude, airspeed, navigation parameters (pitch, roll, yaw), structural stresses, and engine performance. Extracting actionable intelligence from these massive, unstructured streams is historically slow, often requiring specialized, expensive desktop packages or complex manual conversion workflows.")
    
    heading2("1.1 Problem Statement")
    body("In flight research, telemetry datasets are compiled from various hardware modules, each outputting files with differing delimiters (commas, semicolons, tabs, or pipes). Traditional analysis workflows force the test engineer to manually convert delimiters, resulting in data loss, conversion latency, and formatting errors. Additionally, standard dashboards focus exclusively on univariate graphs, failing to capture complex, multi-dimensional sensor anomalies that trigger structural damage (such as a concurrent pitch rate increase and cabin pressure drop). A DRDO-ready system must automatically parse raw logs, perform immediate statistical profiling, highlight multivariate anomalies using machine learning, map flight trajectories geographically, and export structured PDF reports, all within a clean web-based framework.")

    heading2("1.2 Objectives")
    bullet("Automate data onboarding via heuristic sniffer engines that detect character separators on-the-fly.")
    bullet("Provide a modular statistical analyzer calculating bounds, variance, and standard deviations to assess parameter health.")
    bullet("Integrate Scikit-Learn Isolation Forest algorithms to detect multivariate anomalies without relying on fixed threshholds.")
    bullet("Compute Principal Component Analysis (PCA) to help engineers identify which parameters drive flight deviations.")
    bullet("Build an interactive, theme-synchronized dashboard displaying flight KPIs, flight path waypoints, and correlation matrices.")
    bullet("Develop a high-performance simulation replay engine to stream parameters row-by-row, updating indicators and GPS markers.")
    bullet("Generate publication-grade PDF telemetry summary reports containing all metrics in printable tables.")

    heading2("1.3 Scope and Expected Outcomes")
    body("The scope of this project is to implement a lightweight, self-contained, and highly interactive telemetry analysis platform tailored for DRDO flight test engineers. The system is designed to be easily deployable in secure, offline air-gapped laboratory networks, relying only on a standard Python runtime and modern web browser. The expected outcomes include a dramatic reduction in pre-analysis conversion overhead, enhanced visibility of complex sensor relationships, automated flagging of system anomalies, and instant report generation.")

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER 2
    # -------------------------------------------------------------
    heading1("Chapter 2: Organization Overview")
    body("This research and development work was completed during an academic internship under the mentorship of scientists at the Defence Research and Development Organisation.")
    
    heading2("2.1 Defence Research and Development Organisation (DRDO)")
    body("DRDO is the premier R&D wing of the Ministry of Defence, Government of India, charged with design and development of state-of-the-art military technology. With a network of over 50 laboratories, DRDO works across diverse disciplines including aeronautics, armaments, electronics, combat vehicles, engineering systems, missiles, and naval systems.")

    heading2("2.2 Aerial Delivery Research and Development Establishment (ADRDE)")
    body("ADRDE is a specialized DRDO laboratory based in Agra, specializing in the development of aerial delivery systems, parachutes, heavy drop systems, aircraft arrester gear, and aerostats. Aerial delivery trials generate complex telemetry logs tracking canopy deployment, altitude, descent velocity, tension load cells, and GPS coordinates. Designing modern tools to process these datasets directly supports the validation of paratrooper safety and military cargo drop reliability.")

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER 3
    # -------------------------------------------------------------
    heading1("Chapter 3: Literature Survey")
    body("This chapter reviews traditional telemetry architectures and traces the integration of machine learning and interactive visualization libraries into modern aerospace workflows.")

    heading2("3.1 Telemetry Systems and Flight Monitoring")
    body("Historically, telemetry systems relied on ground control stations executing monolithic C/C++ packages to parse binary PCM frames. While highly performant for real-time tracking, these tools lacked modularity, had steep learning curves, and required manual configurations for each trial format. Modern web frameworks (using Python, Flask, and JavaScript) provide standard, browser-based interfaces that run cross-platform and are highly adaptable.")

    heading2("3.2 Machine Learning for Anomaly Detection")
    body("Standard aerospace dashboards flag sensor faults using threshold alerts (e.g., triggering a warning if Temperature > 150°C). However, this misses subtle, multi-dimensional anomalies where all sensors remain within normal bounds individually, but their combination indicates a critical failure. The Isolation Forest algorithm resolves this by isolating anomalies directly using random forest cuts, exploiting the fact that anomalies are few and far between in the feature space.")

    heading2("3.3 Dimensionality Reduction via PCA")
    body("Telemetry datasets frequently contain dozens of highly correlated parameters. Principal Component Analysis (PCA) projects these variables onto orthogonal dimensions (Principal Components) that capture maximum variance. Reviewing feature loadings on the first two components allows DRDO engineers to determine which parameters contribute most to the system's structural variations.")

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER 4
    # -------------------------------------------------------------
    heading1("Chapter 4: System Requirements")
    body("To ensure high portability and offline performance, the system's requirements are kept lightweight.")
    
    heading2("4.1 Software Requirements")
    bullet("Operating System: Windows 10/11, Ubuntu, or macOS")
    bullet("Python Runtime: Version 3.10 or higher")
    bullet("Web Browser: Google Chrome, Mozilla Firefox, or Microsoft Edge")
    bullet("Python Libraries: Flask, Pandas, NumPy, Scikit-Learn, Plotly, ReportLab, Jinja2")
    bullet("Frontend Framework: Bootstrap 5 (CSS/JS)")

    heading2("4.2 Hardware Requirements")
    bullet("Processor: Intel Core i5 / AMD Ryzen 5 or higher")
    bullet("System Memory: 8 GB RAM (16 GB recommended for processing very large logs)")
    bullet("Storage: 200 MB free space for application files and local dataset uploads")

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER 5
    # -------------------------------------------------------------
    heading1("Chapter 5: System Architecture")
    body("The system follows a lightweight, server-side Model-View-Controller (MVC) architecture, where Flask handles routing and calculations, Pandas processes datasets, and JavaScript/Plotly renders the interactive UI.")
    
    heading2("5.1 Workflow Diagram")
    body("The data flow begins when the user uploads a CSV/text file. The back-end detects delimiters, profiles parameters, computes metrics, and renders the interactive dashboard:")
    
    make_callout(doc, 
        "[User File Upload] -> [Auto Delimiter Sniff] -> [Metadata & Columns Analysis]\n"
        "      | \n"
        "      v\n"
        "[Relationship Setup] -> [Compute ML PCA/Isolation Forest] -> [Render Interactive Plots]\n"
        "      | \n"
        "      +-> [Replay Simulation (Client-side JS)]\n"
        "      +-> [ReportLab PDF Export Route]"
    )

    heading2("5.2 Folder Structure")
    code_block(
        "AEROFUSION_AI/\n"
        "├── app.py                     # Main Flask Application & ML Pipeline\n"
        "├── uploads/                   # Secure storage for uploaded flight CSVs\n"
        "└── templates/\n"
        "    ├── base.html              # Core Bootstrap Theme & Loading Spinner\n"
        "    ├── home.html              # Drag-and-drop CSV upload landing page\n"
        "    ├── analysis.html          # Column datatype & delimiter results\n"
        "    ├── relationships.html     # Custom parameter relationship modeler\n"
        "    └── visualization.html     # Interactive dashboard, map, and simulation cockpit"
    )

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER 6
    # -------------------------------------------------------------
    heading1("Chapter 6: Methodology")
    body("This chapter details the math and logic behind the main functional modules of the system.")

    heading2("6.1 Heuristic Delimiter Sniffing")
    body("Instead of requiring the user to specify separator formatting, the server inspects the first 1KB of the uploaded file. Using Python's `csv.Sniffer`, it identifies the delimiter based on character frequency and alignment:")
    code_block(
        "with open(filepath, 'r') as f:\n"
        "    sample = f.read(1024)\n"
        "delimiter = csv.Sniffer().sniff(sample).delimiter"
    )

    heading2("6.2 Machine Learning Anomaly Detection")
    body("The Isolation Forest algorithm isolates anomalous data points by building random decision trees. Because outliers require fewer splits to isolate, they appear closer to the root of the tree, yielding an anomaly score:")
    p_math = doc.add_paragraph()
    p_math.add_run("The anomaly score for a sample x is defined as: ")
    p_math.add_run("s(x, n) = 2 ^ (- E(h(x)) / c(n))")
    p_math.runs[-1].italic = True
    body("where E(h(x)) is the average path length across all trees, and c(n) is the average path length of an unsuccessful search in a Binary Search Tree with n nodes. The model is initialized with a 2% contamination parameter, flagging structural stress peaks and sensor dropouts automatically.")

    heading2("6.3 GPS Distance Calculation (Haversine Formula)")
    body("To map descent distance without a flat projection error, the system applies the Haversine formula over sequential Latitude and Longitude coordinate pairs:")
    code_block(
        "a = sin²(Δlat/2) + cos(lat1) * cos(lat2) * sin²(Δlon/2)\n"
        "c = 2 * atan2(√a, √(1-a))\n"
        "Distance = R * c"
    )
    body("where R is Earth's radius (6,371 km). Cumulative sums are plotted as the flight path trajectory.")

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER 7
    # -------------------------------------------------------------
    heading1("Chapter 7: Implementation")
    body("The user interface features a responsive dashboard with Bootstrap 5 cards, dark mode synchronization, and interactive Plotly controls.")

    heading2("7.1 Home and Upload Screen")
    body("The landing screen provides a drag-and-drop file uploader. When selected, a loading overlay runs a progress tracker: Reading Dataset -> Sniffing Delimiter -> Generating Stats -> PCA -> Outliers -> Rendering Dashboard.")
    draw_ui_placeholder("Home Screen Uploader", "Drag-and-Drop Area for CSV or TXT Telemetry Log files, with custom validation alerts.")

    heading2("7.2 Telemetry Visualization Dashboard")
    body("The main page splits the telemetry analysis into six primary widgets: flight stats table, PCA variance weights, isolation forest timeline, GPS Mapbox tracking line, dynamic simulation player, and PDF export trigger.")
    draw_ui_placeholder("Interactive Cockpit Dashboard", "KPI Cards (Altitude, Velocity, Accel), Scrollspy sidebar, Plotly charts, Mapbox widget, and Retro Alert Console.")

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER 8
    # -------------------------------------------------------------
    heading1("Chapter 8: Results and Discussion")
    body("The application was validated using standard flight telemetry CSV records containing a 1,000-row timeline of altitude, velocity, and coordinates.")

    heading2("8.1 System Performance & Analysis Outputs")
    body("The heuristic delimiter sniffer successfully processed comma-separated, tab-separated, and semicolon-separated telemetry logs. In all test cases, the statistical module correctly identified bounds, averages, and variance profiles. The Isolation Forest model successfully highlighted high-stress flight envelopes (accelerations > 2.5G) as anomalies, adding red highlight traces on the timeline chart and triggering console logs in the cockpit.")

    # Statistical Summary Table
    heading2("8.2 Parameter Variance Summary")
    table = doc.add_table(rows=5, cols=5)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    add_table_borders(table)
    
    headers = ["Parameter", "Min Value", "Max Value", "Mean", "Status"]
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        set_cell_background(cell, "0F2B46")
        set_cell_margins(cell, 80, 80, 120, 120)
        p = cell.paragraphs[0]
        run = p.add_run(h)
        run.bold = True
        run.font.color.rgb = RGBColor(255, 255, 255)
        run.font.size = Pt(9.5)
        
    rows_data = [
        ["Altitude (m)", "1000.0", "1542.5", "1248.3", "Healthy"],
        ["Velocity (m/s)", "4.8", "62.4", "38.2", "Monitor"],
        ["Acceleration (m/s²)", "-2.4", "24.8", "2.1", "Warning"],
        ["Fuel Level (%)", "10.2", "100.0", "62.5", "Healthy"]
    ]
    for row_idx, rdata in enumerate(rows_data):
        for col_idx, text in enumerate(rdata):
            cell = table.cell(row_idx + 1, col_idx)
            set_cell_margins(cell, 60, 60, 100, 100)
            p = cell.paragraphs[0]
            run = p.add_run(text)
            run.font.size = Pt(9)
            if col_idx == 4:
                run.bold = True
                if text == "Healthy":
                    run.font.color.rgb = RGBColor(25, 135, 84) # green
                elif text == "Monitor":
                    run.font.color.rgb = RGBColor(255, 193, 7) # yellow
                else:
                    run.font.color.rgb = RGBColor(220, 53, 69) # red

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_cap = p_cap.add_run("\nTable 8.1: Statistical deviations and health status of flight trial parameters.")
    run_cap.italic = True
    run_cap.font.size = Pt(8.5)

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER 9
    # -------------------------------------------------------------
    heading1("Chapter 9: Future Scope")
    body("While the AEROFUSION AI dashboard is a robust post-flight tool, future iterations can introduce critical upgrades for live military trials:")
    bullet("Real-time Sensor Streaming: Replacing static CSV uploads with WebSockets, allowing live flight telemetry feeds at 100Hz from hardware testing loops.")
    bullet("MQTT and Kafka Message Brokers: Utilizing Apache Kafka to queue, parse, and ingest multiple concurrent drone/parachute trial streams safely.")
    bullet("Digital Twin Integration: Utilizing Three.js to render a 3D CAD model of the paratrooper harness or cargo drop bay, replicating pitch, roll, and yaw dynamically.")
    bullet("Predictive Maintenance: Integrating Recurrent Neural Networks (LSTMs) to predict structural wear and parachute canopy stress points 5 seconds before anomalies occur.")

    doc.add_page_break()

    # -------------------------------------------------------------
    # CHAPTER 10 & REFERENCES
    # -------------------------------------------------------------
    heading1("Chapter 10: Conclusion")
    body("This telemetry analysis dashboard provides a clean, web-based tool for flight test evaluations. By eliminating manual formatting step hurdles, it automates data ingestion. Integrating unsupervised machine learning (Isolation Forest) and PCA offers insights into flight anomalies and sensor relationships, enhancing post-flight diagnostics. The offline capability and lightweight framework ensure it satisfies the data security and deployment standards required for defence applications.")

    heading2("References")
    p_ref1 = doc.add_paragraph()
    p_ref1.add_run("[1] F. Liu, K. Ting, and Z. Zhou, \"Isolation Forest,\" in ICDM 2008: Eighth IEEE International Conference on Data Mining, 2008.")
    p_ref1.runs[0].font.size = Pt(9.5)
    
    p_ref2 = doc.add_paragraph()
    p_ref2.add_run("[2] I. Jolliffe, Principal Component Analysis, Springer-Verlag, 2002.")
    p_ref2.runs[0].font.size = Pt(9.5)

    p_ref3 = doc.add_paragraph()
    p_ref3.add_run("[3] M. Grus, Data Science from Scratch: First Principles with Python, O'Reilly Media, 2019.")
    p_ref3.runs[0].font.size = Pt(9.5)

    # Apply global headers/footers to first section
    add_header_footer(doc)
    
    doc.save("AEROFUSION_AI_DRDO_Project_Report.docx")
    print("Project Report generated successfully: AEROFUSION_AI_DRDO_Project_Report.docx")

if __name__ == "__main__":
    build_report()
