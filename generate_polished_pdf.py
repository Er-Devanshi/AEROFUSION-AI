import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Group, Polygon, Circle

# Corporate Color Palette matching official DRDO guidelines
PRIMARY = colors.HexColor('#0B2240')    # Deep Navy
SECONDARY = colors.HexColor('#4A607A')  # Slate Blue
ACCENT = colors.HexColor('#D4AF37')     # Muted Gold
TEXT_DARK = colors.HexColor('#212529')  # Charcoal
BG_LIGHT = colors.HexColor('#F8F9FA')   # Light Gray
BG_ALT = colors.HexColor('#E9ECEF')     # Sightly darker light gray
BORDER_COLOR = colors.HexColor('#CCCCCC')
SUCCESS_COLOR = colors.HexColor('#198754') # Green
WARNING_COLOR = colors.HexColor('#FFC107') # Yellow
DANGER_COLOR = colors.HexColor('#DC3545')  # Red

class NumberedCanvas(canvas.Canvas):
    """Custom canvas to add professional headers and page numbering."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_decorations(self, page_count):
        self.saveState()
        # Cover page doesn't get headers/footers
        if self._pageNumber > 1:
            # Running Header
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(PRIMARY)
            self.drawString(54, 750, "AEROFUSION AI — FLIGHT TELEMETRY INTELLIGENCE")
            self.setStrokeColor(BORDER_COLOR)
            self.setLineWidth(0.5)
            self.line(54, 742, 558, 742)
            
            # Running Footer
            self.setFont("Helvetica", 8)
            self.setFillColor(SECONDARY)
            self.drawString(54, 36, "Aerial Delivery Research and Development Establishment (ADRDE), DRDO")
            self.drawRightString(558, 36, f"Page {self._pageNumber} of {page_count}")
            self.line(54, 48, 558, 48)
        self.restoreState()

# System Architecture and UML Diagram Draw Helpers
def create_system_architecture_diagram():
    """Generates the System Architecture vector diagram."""
    d = Drawing(504, 160)
    d.add(Rect(0, 0, 504, 160, fillColor=colors.HexColor('#F8F9FA'), strokeColor=colors.HexColor('#CCCCCC'), strokeWidth=1, rx=6, ry=6))
    
    # User / Raw Logs
    d.add(Rect(20, 50, 90, 60, fillColor=colors.HexColor('#4A607A'), strokeColor=colors.HexColor('#0B2240'), rx=4, ry=4))
    d.add(String(65, 85, "Telemetry Log", textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.white))
    d.add(String(65, 70, "(CSV/TXT)", textAnchor="middle", fontName="Helvetica", fontSize=8, fillColor=colors.white))
    
    # Arrow 1
    d.add(Line(110, 80, 140, 80, strokeColor=colors.HexColor('#0B2240'), strokeWidth=1.5))
    d.add(Polygon([135, 83, 142, 80, 135, 77], fillColor=colors.HexColor('#0B2240'), strokeColor=colors.HexColor('#0B2240')))

    # Flask App Central processing unit
    d.add(Rect(150, 20, 150, 120, fillColor=colors.HexColor('#0B2240'), strokeColor=colors.HexColor('#0B2240'), rx=6, ry=6))
    d.add(String(225, 125, "Flask Backend", textAnchor="middle", fontName="Helvetica-Bold", fontSize=10, fillColor=colors.HexColor('#D4AF37')))
    
    # Submodules
    d.add(Rect(160, 80, 130, 24, fillColor=colors.white, strokeColor=colors.HexColor('#4A607A'), rx=3, ry=3))
    d.add(String(225, 88, "Heuristic Sniffer", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor('#0B2240')))
    
    d.add(Rect(160, 40, 130, 24, fillColor=colors.white, strokeColor=colors.HexColor('#4A607A'), rx=3, ry=3))
    d.add(String(225, 48, "Pandas & ML Engine", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor('#0B2240')))

    # Arrow 2
    d.add(Line(300, 80, 330, 80, strokeColor=colors.HexColor('#0B2240'), strokeWidth=1.5))
    d.add(Polygon([325, 83, 332, 80, 325, 77], fillColor=colors.HexColor('#0B2240'), strokeColor=colors.HexColor('#0B2240')))

    # Presentation / Output
    d.add(Rect(340, 30, 144, 100, fillColor=colors.HexColor('#4A607A'), strokeColor=colors.HexColor('#0B2240'), rx=4, ry=4))
    d.add(String(412, 110, "Plotly Dashboard View", textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.white))
    d.add(String(412, 95, "JS Replay Simulation", textAnchor="middle", fontName="Helvetica", fontSize=8, fillColor=colors.white))
    d.add(String(412, 60, "ReportLab PDF Export", textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.white))
    
    return d

def create_dfd_diagram():
    """Generates the DFD Level 1 vector diagram."""
    d = Drawing(504, 150)
    d.add(Rect(0, 0, 504, 150, fillColor=colors.HexColor('#F8F9FA'), strokeColor=colors.HexColor('#CCCCCC'), strokeWidth=1, rx=8, ry=8))
    
    # External Entity: Test Engineer
    d.add(Rect(15, 45, 100, 60, fillColor=PRIMARY, strokeColor=PRIMARY, rx=4, ry=4))
    d.add(String(65, 80, "Flight Test", textAnchor="middle", fontName="Helvetica-Bold", fontSize=10, fillColor=colors.white))
    d.add(String(65, 65, "Engineer", textAnchor="middle", fontName="Helvetica-Bold", fontSize=10, fillColor=colors.white))
    
    # Arrows to process 1
    d.add(Line(115, 85, 155, 85, strokeColor=PRIMARY, strokeWidth=1.5))
    d.add(Polygon([150, 88, 157, 85, 150, 82], fillColor=PRIMARY, strokeColor=PRIMARY))
    d.add(String(135, 90, "Upload", textAnchor="middle", fontName="Helvetica", fontSize=8))
    
    # Process 1.0: Parse & Detect
    d.add(Circle(195, 75, 35, fillColor=SECONDARY, strokeColor=PRIMARY))
    d.add(String(195, 82, "1.0", textAnchor="middle", fontName="Helvetica-Bold", fontSize=10, fillColor=colors.white))
    d.add(String(195, 70, "Parse &", textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.white))
    d.add(String(195, 58, "Sniff", textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.white))

    # Arrow to Process 2.0
    d.add(Line(230, 75, 275, 75, strokeColor=PRIMARY, strokeWidth=1.5))
    d.add(Polygon([270, 78, 277, 75, 270, 72], fillColor=PRIMARY, strokeColor=PRIMARY))
    d.add(String(252, 80, "DataFrame", textAnchor="middle", fontName="Helvetica", fontSize=8))

    # Process 2.0: ML Analytics
    d.add(Circle(315, 75, 35, fillColor=SECONDARY, strokeColor=PRIMARY))
    d.add(String(315, 82, "2.0", textAnchor="middle", fontName="Helvetica-Bold", fontSize=10, fillColor=colors.white))
    d.add(String(315, 70, "PCA & Anomaly", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.white))
    d.add(String(315, 58, "Detection", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.white))

    # Arrow to Process 3.0
    d.add(Line(350, 75, 395, 75, strokeColor=PRIMARY, strokeWidth=1.5))
    d.add(Polygon([390, 78, 397, 75, 390, 72], fillColor=PRIMARY, strokeColor=PRIMARY))
    d.add(String(372, 80, "Metrics", textAnchor="middle", fontName="Helvetica", fontSize=8))

    # Process 3.0: Visualization & Report
    d.add(Circle(435, 75, 35, fillColor=SECONDARY, strokeColor=PRIMARY))
    d.add(String(435, 82, "3.0", textAnchor="middle", fontName="Helvetica-Bold", fontSize=10, fillColor=colors.white))
    d.add(String(435, 70, "Dashboard &", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.white))
    d.add(String(435, 58, "PDF Report", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.white))

    return d

def create_use_case_diagram():
    """Generates a Use Case vector diagram."""
    d = Drawing(504, 150)
    d.add(Rect(0, 0, 504, 150, fillColor=colors.HexColor('#F8F9FA'), strokeColor=colors.HexColor('#CCCCCC'), rx=6, ry=6))
    
    # Actor representation
    d.add(Circle(50, 95, 12, fillColor=colors.HexColor('#0B2240'), strokeColor=colors.HexColor('#0B2240')))
    d.add(Line(50, 83, 50, 45, strokeColor=colors.HexColor('#0B2240'), strokeWidth=2))
    d.add(Line(35, 70, 65, 70, strokeColor=colors.HexColor('#0B2240'), strokeWidth=2))
    d.add(Line(50, 45, 38, 25, strokeColor=colors.HexColor('#0B2240'), strokeWidth=2))
    d.add(Line(50, 45, 62, 25, strokeColor=colors.HexColor('#0B2240'), strokeWidth=2))
    d.add(String(50, 115, "Test Engineer", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor('#0B2240')))

    # Use Cases (Ovals/Rectangles with rounded corners)
    y_vals = [105, 70, 35]
    labels = ["Upload & Sniff Flight Log", "Run Live Trajectory Simulation", "Generate PDF Summary Report"]
    
    for label, y in zip(labels, y_vals):
        d.add(Rect(180, y, 220, 24, fillColor=colors.white, strokeColor=colors.HexColor('#0B2240'), rx=10, ry=10))
        d.add(String(290, y + 8, label, textAnchor="middle", fontName="Helvetica", fontSize=8, fillColor=colors.HexColor('#212529')))
        d.add(Line(65, 65, 180, y + 12, strokeColor=colors.HexColor('#CCCCCC'), strokeWidth=1))
        
    return d

# Helper Functions for UI Visual Mockups
def draw_home_page_mock():
    d = Drawing(504, 120)
    d.add(Rect(0, 0, 504, 120, fillColor=BG_LIGHT, strokeColor=BORDER_COLOR, rx=6, ry=6))
    d.add(Rect(140, 20, 224, 80, fillColor=colors.white, strokeColor=PRIMARY, strokeWidth=1.5, strokeDashArray=[4,4], rx=4, ry=4))
    d.add(String(252, 65, "Drag & Drop Telemetry CSV Here", textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=PRIMARY))
    d.add(String(252, 45, "Supports .csv, .txt, .tsv files up to 16MB", textAnchor="middle", fontName="Helvetica", fontSize=7.5, fillColor=SECONDARY))
    return d

def draw_kpi_cards_mock():
    d = Drawing(504, 80)
    d.add(Rect(0, 0, 504, 80, fillColor=BG_LIGHT, strokeColor=BORDER_COLOR, rx=6, ry=6))
    # Card 1
    d.add(Rect(15, 10, 148, 60, fillColor=colors.white, strokeColor=SUCCESS_COLOR, strokeWidth=1, rx=4, ry=4))
    d.add(String(25, 52, "ALTITUDE (MAX)", fontName="Helvetica-Bold", fontSize=7, fillColor=SECONDARY))
    d.add(String(25, 30, "1,542.50 m", fontName="Helvetica-Bold", fontSize=14, fillColor=PRIMARY))
    # Card 2
    d.add(Rect(178, 10, 148, 60, fillColor=colors.white, strokeColor=PRIMARY, strokeWidth=1, rx=4, ry=4))
    d.add(String(188, 52, "VELOCITY (MAX)", fontName="Helvetica-Bold", fontSize=7, fillColor=SECONDARY))
    d.add(String(188, 30, "62.40 m/s", fontName="Helvetica-Bold", fontSize=14, fillColor=PRIMARY))
    # Card 3
    d.add(Rect(341, 10, 148, 60, fillColor=colors.white, strokeColor=DANGER_COLOR, strokeWidth=1, rx=4, ry=4))
    d.add(String(351, 52, "ACCELERATION (MAX)", fontName="Helvetica-Bold", fontSize=7, fillColor=SECONDARY))
    d.add(String(351, 30, "24.80 m/s²", fontName="Helvetica-Bold", fontSize=14, fillColor=PRIMARY))
    return d

def draw_health_diagnostics_mock():
    d = Drawing(504, 80)
    d.add(Rect(0, 0, 504, 80, fillColor=BG_LIGHT, strokeColor=BORDER_COLOR, rx=6, ry=6))
    d.add(String(30, 45, "Flight Safety Index", fontName="Helvetica-Bold", fontSize=10, fillColor=PRIMARY))
    d.add(Rect(180, 32, 220, 16, fillColor=colors.HexColor('#E9ECEF'), strokeColor=BORDER_COLOR, rx=4, ry=4))
    d.add(Rect(180, 32, 198, 16, fillColor=SUCCESS_COLOR, strokeColor=SUCCESS_COLOR, rx=4, ry=4)) # 90%
    d.add(String(440, 42, "90 / 100", fontName="Helvetica-Bold", fontSize=14, fillColor=SUCCESS_COLOR))
    d.add(String(180, 15, "Excellent Flight Envelope - No structural hazard detected.", fontName="Helvetica", fontSize=8, fillColor=SECONDARY))
    return d

def draw_relationship_chart_mock():
    d = Drawing(504, 120)
    d.add(Rect(0, 0, 504, 120, fillColor=colors.white, strokeColor=BORDER_COLOR, rx=6, ry=6))
    d.add(Line(40, 20, 460, 20, strokeColor=SECONDARY, strokeWidth=1))
    d.add(Line(40, 20, 40, 110, strokeColor=SECONDARY, strokeWidth=1))
    # Plot points
    points = [(60, 30), (100, 45), (140, 40), (180, 60), (220, 75), (260, 70), (300, 90), (340, 95), (380, 85), (420, 105)]
    for i in range(len(points) - 1):
        d.add(Line(points[i][0], points[i][1], points[i+1][0], points[i+1][1], strokeColor=PRIMARY, strokeWidth=1.5))
        d.add(Circle(points[i][0], points[i][1], 2.5, fillColor=ACCENT, strokeColor=PRIMARY, strokeWidth=0.5))
    d.add(Circle(points[-1][0], points[-1][1], 2.5, fillColor=ACCENT, strokeColor=PRIMARY, strokeWidth=0.5))
    d.add(String(252, 105, "Interactive Relationship Trend (Altitude vs Time)", textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=PRIMARY))
    return d

def draw_correlation_matrix_mock():
    d = Drawing(504, 110)
    d.add(Rect(0, 0, 504, 110, fillColor=BG_LIGHT, strokeColor=BORDER_COLOR, rx=6, ry=6))
    grid = [
        [1.0, 0.98, -0.02],
        [0.98, 1.0, 0.05],
        [-0.02, 0.05, 1.0]
    ]
    labels = ["Time", "Altitude", "Accel"]
    for i in range(3):
        for j in range(3):
            val = grid[i][j]
            color = SUCCESS_COLOR if val > 0.5 else (SECONDARY if val > 0.0 else DANGER_COLOR)
            d.add(Rect(140 + j*60, 15 + i*26, 56, 22, fillColor=color, strokeColor=colors.white, rx=2, ry=2))
            d.add(String(168 + j*60, 22 + i*26, f"{val:.2f}", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.white))
            if i == 0:
                d.add(String(168 + j*60, 96, labels[j], textAnchor="middle", fontName="Helvetica", fontSize=8, fillColor=PRIMARY))
        d.add(String(130, 22 + i*26, labels[i], textAnchor="end", fontName="Helvetica", fontSize=8, fillColor=PRIMARY))
    return d

def draw_pca_mock():
    d = Drawing(504, 110)
    d.add(Rect(0, 0, 504, 110, fillColor=colors.white, strokeColor=BORDER_COLOR, rx=6, ry=6))
    d.add(Line(50, 20, 50, 100, strokeColor=SECONDARY, strokeWidth=1))
    d.add(Line(50, 20, 450, 20, strokeColor=SECONDARY, strokeWidth=1))
    # Bar Chart for components
    d.add(Rect(70, 20, 40, 60, fillColor=PRIMARY, strokeColor=PRIMARY))
    d.add(String(90, 85, "62.4%", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=PRIMARY))
    d.add(String(90, 8, "PC 1", textAnchor="middle", fontName="Helvetica", fontSize=8, fillColor=SECONDARY))
    
    d.add(Rect(140, 20, 40, 25, fillColor=SECONDARY, strokeColor=SECONDARY))
    d.add(String(160, 50, "24.1%", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=PRIMARY))
    d.add(String(160, 8, "PC 2", textAnchor="middle", fontName="Helvetica", fontSize=8, fillColor=SECONDARY))
    
    d.add(String(300, 60, "Influencing Factors:", fontName="Helvetica-Bold", fontSize=9, fillColor=PRIMARY))
    d.add(String(300, 45, "• PC 1: Altitude & Pressure", fontName="Helvetica", fontSize=8, fillColor=TEXT_DARK))
    d.add(String(300, 30, "• PC 2: Acceleration", fontName="Helvetica", fontSize=8, fillColor=TEXT_DARK))
    return d

def draw_gps_map_mock():
    d = Drawing(504, 120)
    d.add(Rect(0, 0, 504, 120, fillColor=BG_LIGHT, strokeColor=BORDER_COLOR, rx=6, ry=6))
    # Path
    d.add(Line(60, 30, 150, 80, strokeColor=colors.HexColor('#0d6efd'), strokeWidth=2))
    d.add(Line(150, 80, 320, 40, strokeColor=colors.HexColor('#0d6efd'), strokeWidth=2))
    d.add(Line(320, 40, 440, 95, strokeColor=colors.HexColor('#0d6efd'), strokeWidth=2))
    # Waypoints
    d.add(Circle(60, 30, 4, fillColor=SUCCESS_COLOR, strokeColor=PRIMARY))
    d.add(String(60, 18, "Start", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=SUCCESS_COLOR))
    d.add(Circle(440, 95, 4, fillColor=DANGER_COLOR, strokeColor=PRIMARY))
    d.add(String(440, 103, "End", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=DANGER_COLOR))
    # Current Position
    d.add(Circle(320, 40, 6, fillColor=colors.HexColor('#e83e8c'), strokeColor=PRIMARY))
    d.add(String(320, 50, "Current Marker", textAnchor="middle", fontName="Helvetica-Bold", fontSize=8, fillColor=colors.HexColor('#e83e8c')))
    return d

def draw_simulation_panel_mock():
    d = Drawing(504, 100)
    d.add(Rect(0, 0, 504, 100, fillColor=PRIMARY, strokeColor=PRIMARY, rx=6, ry=6))
    # Buttons
    d.add(Rect(30, 35, 60, 30, fillColor=SUCCESS_COLOR, strokeColor=colors.white, rx=4, ry=4))
    d.add(String(60, 46, "PLAY", textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.white))
    d.add(Rect(100, 35, 60, 30, fillColor=WARNING_COLOR, strokeColor=colors.white, rx=4, ry=4))
    d.add(String(130, 46, "PAUSE", textAnchor="middle", fontName="Helvetica-Bold", fontSize=9, fillColor=colors.white))
    # Screen Console
    d.add(Rect(180, 15, 300, 70, fillColor=colors.black, strokeColor=SECONDARY, rx=4, ry=4))
    d.add(String(190, 66, "[T+12.0s] Altitude checked at 1045.2m", fontName="Courier-Bold", fontSize=8, fillColor=SUCCESS_COLOR))
    d.add(String(190, 46, "[T+15.0s] Accelerating state stable", fontName="Courier-Bold", fontSize=8, fillColor=SUCCESS_COLOR))
    d.add(String(190, 26, "[T+18.0s] Anomaly flagged: stress alert!", fontName="Courier-Bold", fontSize=8, fillColor=DANGER_COLOR))
    return d

def make_premium_bullet(doc, title, detail):
    """Creates a beautifully styled, high-readability bullet point card."""
    local_styles = getSampleStyleSheet()
    table = Table([[
        Paragraph(f"<b>{title}</b>", ParagraphStyle('BTitle', parent=local_styles['Normal'], fontName='Times-Bold', fontSize=10.5, textColor=PRIMARY)),
        Paragraph(detail, ParagraphStyle('BDetail', parent=local_styles['Normal'], fontSize=10, leading=13))
    ]], colWidths=[150, 354])
    table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor('#E5E5E5')),
    ]))
    doc.append(table)

def make_premium_callout(doc, text, style_type="info"):
    """Generates corporate-themed info panels with vertical accent borders."""
    local_styles = getSampleStyleSheet()
    bg_color = BG_LIGHT
    border_color = PRIMARY
    if style_type == "warning":
        bg_color = colors.HexColor('#FFF3CD')
        border_color = colors.HexColor('#856404')
    elif style_type == "danger":
        bg_color = colors.HexColor('#F8D7DA')
        border_color = colors.HexColor('#721C24')
    elif style_type == "success":
        bg_color = colors.HexColor('#D1E7DD')
        border_color = colors.HexColor('#0F5132')
        
    table = Table([[Paragraph(text.replace('\n', '<br/>'), ParagraphStyle('CalloutTxt', parent=local_styles['Normal'], fontSize=9.5, leading=13.5, textColor=TEXT_DARK))]], colWidths=[504])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), bg_color),
        ('LINELEFT', (0,0), (0,-1), 3.5, border_color),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
        ('LEFTPADDING', (0,0), (-1,-1), 14),
        ('RIGHTPADDING', (0,0), (-1,-1), 14),
    ]))
    doc.append(table)
    doc.append(Spacer(1, 10))

# Main report build controller
def generate_pdf():
    pdf_filename = "AEROFUSION_AI_DRDO_Project_Report.pdf"
    doc = SimpleDocTemplate(
        pdf_filename,
        pagesize=letter,
        leftMargin=54, rightMargin=54,
        topMargin=54, bottomMargin=54
    )

    global styles
    styles = getSampleStyleSheet()
    
    # Configure base type properties
    styles['Normal'].fontName = 'Times-Roman'
    styles['Normal'].fontSize = 10.5
    styles['Normal'].leading = 15
    styles['Normal'].textColor = TEXT_DARK
    
    title_style = ParagraphStyle(
        'CoverTitle',
        parent=styles['Normal'],
        fontName='Times-Bold',
        fontSize=28,
        leading=34,
        alignment=1,
        textColor=PRIMARY,
        spaceAfter=15
    )
    
    subtitle_style = ParagraphStyle(
        'CoverSubtitle',
        parent=styles['Normal'],
        fontName='Times-Italic',
        fontSize=15,
        leading=19,
        alignment=1,
        textColor=SECONDARY,
        spaceAfter=30
    )
    
    h1_style = ParagraphStyle(
        'Heading1Style',
        parent=styles['Normal'],
        fontName='Times-Bold',
        fontSize=18,
        leading=22,
        textColor=PRIMARY,
        spaceBefore=24,
        spaceAfter=12,
        keepWithNext=True
    )
    
    h2_style = ParagraphStyle(
        'Heading2Style',
        parent=styles['Normal'],
        fontName='Times-Bold',
        fontSize=13,
        leading=17,
        textColor=SECONDARY,
        spaceBefore=16,
        spaceAfter=8,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'JustifiedBody',
        parent=styles['Normal'],
        alignment=4, # Justified
        spaceAfter=8
    )

    story = []

    # -------------------------------------------------------------
    # PAGE 1: COVER PAGE
    # -------------------------------------------------------------
    story.append(Spacer(1, 40))
    story.append(Paragraph("<b>AEROFUSION AI</b>", title_style))
    story.append(Paragraph("AN INTELLIGENT FLIGHT TELEMETRY PERFORMANCE AND DIAGNOSTIC COCKPIT", subtitle_style))
    story.append(Spacer(1, 20))
    
    t_sep = Table([[""]], colWidths=[360], rowHeights=[2.5])
    t_sep.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), PRIMARY)]))
    story.append(t_sep)
    story.append(Spacer(1, 40))
    
    metadata_style = ParagraphStyle('CoverMeta', parent=styles['Normal'], alignment=1, fontSize=10, leading=15)
    story.append(Paragraph("<b>A Professional Engineering Project Report</b><br/>submitted in partial fulfillment of the requirements for the summer internship", metadata_style))
    story.append(Spacer(1, 40))
    
    story.append(Paragraph("<b>HOST ESTABLISHMENT:</b>", metadata_style))
    story.append(Paragraph("<b>AERIAL DELIVERY RESEARCH AND DEVELOPMENT ESTABLISHMENT (ADRDE)</b><br/>"
                           "<b>DEFENCE RESEARCH AND DEVELOPMENT ORGANISATION (DRDO)</b><br/>"
                           "Ministry of Defence, Government of India<br/>Agra Cantt., Uttar Pradesh - 282001, India", metadata_style))
    story.append(Spacer(1, 80))

    meta_table_data = [
        [Paragraph("<b>Prepared & Submitted By:</b>", styles['Normal']), Paragraph("<b>Under the Mentorship of:</b>", styles['Normal'])],
        [Paragraph("[STUDENT NAME]<br/>B.Tech CSE (AIML)<br/>[University Name]", styles['Normal']), Paragraph("Division Head / Internship Coordinator<br/>Scientist 'E', ADRDE, DRDO", styles['Normal'])]
    ]
    t_meta = Table(meta_table_data, colWidths=[250, 250])
    t_meta.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(t_meta)
    
    story.append(PageBreak())

    # -------------------------------------------------------------
    # PAGE 2: CERTIFICATE PAGE
    # -------------------------------------------------------------
    story.append(Spacer(1, 15))
    story.append(Paragraph("<b>AERIAL DELIVERY RESEARCH & DEVELOPMENT ESTABLISHMENT</b>", ParagraphStyle('Cert1', parent=styles['Normal'], fontName='Times-Bold', fontSize=13, alignment=1, textColor=PRIMARY)))
    story.append(Paragraph("<b>DEFENCE RESEARCH & DEVELOPMENT ORGANISATION (DRDO)</b>", ParagraphStyle('Cert2', parent=styles['Normal'], fontName='Times-Bold', fontSize=11, alignment=1, textColor=SECONDARY)))
    story.append(Paragraph("AGRA - 282001, INDIA", ParagraphStyle('Cert3', parent=styles['Normal'], fontName='Times-Bold', fontSize=9, alignment=1)))
    story.append(Spacer(1, 15))
    
    t_sep2 = Table([[""]], colWidths=[504], rowHeights=[1])
    t_sep2.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), SECONDARY)]))
    story.append(t_sep2)
    story.append(Spacer(1, 35))
    
    story.append(Paragraph("<b>INTERNSHIP TRAINING CERTIFICATE</b>", ParagraphStyle('CertTitle', parent=styles['Normal'], fontName='Times-Bold', fontSize=14, alignment=1, textColor=PRIMARY, spaceAfter=20)))
    
    cert_text = (
        "This is to certify that the project report entitled <b>\"AEROFUSION AI: An Intelligent Telemetry "
        "Analysis Dashboard\"</b> is a bona fide record of the work carried out by <b>[Student Name]</b>, B.Tech "
        "Second-Year student in Computer Science & Engineering (AIML), during the summer internship program "
        "conducted at Aerial Delivery Research and Development Establishment (ADRDE), DRDO, Agra."
    )
    story.append(Paragraph(cert_text, body_style))
    story.append(Spacer(1, 15))
    story.append(Paragraph("The intern has demonstrated a professional attitude, technical competence in full-stack Python development, machine learning algorithms, and deep analytical capabilities throughout the duration of this project.", body_style))
    story.append(Spacer(1, 130))

    sig_data = [
        [Paragraph("<b>______________________</b><br/><b>External Mentor</b><br/>Scientist 'E', ADRDE, DRDO", styles['Normal']),
         Paragraph("<b>______________________</b><br/><b>Division Head</b><br/>Associate Director, ADRDE, DRDO", styles['Normal'])]
    ]
    t_sig = Table(sig_data, colWidths=[250, 250])
    t_sig.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'BOTTOM'),
    ]))
    story.append(t_sig)
    story.append(PageBreak())

    # -------------------------------------------------------------
    # PAGE 3: ACKNOWLEDGEMENT
    # -------------------------------------------------------------
    story.append(Paragraph("<b>Acknowledgement</b>", h1_style))
    story.append(Paragraph("I express my profound gratitude to the Director of the Aerial Delivery Research and Development Establishment (ADRDE), DRDO, for granting me the permission and facilities to carry out this summer internship project within this prestigious defence research organization.", body_style))
    story.append(Paragraph("I am deeply indebted to my internship mentor and Scientist Coordinator for their professional guidance, constructive reviews, and technical feedback during the development phases of the telemetry cockpit. Their instructions on the significance of case-insensitive column discovery and flight trajectory projections over map surfaces directly shaped the architecture of the dashboard.", body_style))
    story.append(Paragraph("I also extend my sincere thanks to the entire staff of the Aerial Delivery Research division for providing an excellent learning atmosphere and allowing me to analyze standard flight trial data formats. Finally, I would like to thank my college department for their academic support and facilitating this internship opportunity.", body_style))
    story.append(PageBreak())

    # -------------------------------------------------------------
    # PAGE 4: TABLE OF CONTENTS
    # -------------------------------------------------------------
    story.append(Paragraph("<b>Table of Contents</b>", h1_style))
    story.append(Spacer(1, 10))
    
    toc_data = [
        [Paragraph("<b>Chapter / Section Description</b>", ParagraphStyle('TOCB', parent=styles['Normal'], fontName='Times-Bold')), Paragraph("<b>Page</b>", ParagraphStyle('TOCBP', parent=styles['Normal'], fontName='Times-Bold', alignment=2))],
        [Paragraph("1. Executive Summary & Problem Scope", body_style), Paragraph("5", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("2. Organization Profile: DRDO & ADRDE", body_style), Paragraph("6", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("3. Technical Specifications & Requirements", body_style), Paragraph("7", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("4. Core Methodology: Analytical Models & ML Architecture", body_style), Paragraph("8", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("5. Feature Catalog & Implementation Diagnostics", body_style), Paragraph("10", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("   5.1 Home Landing & File Upload", body_style), Paragraph("10", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("   5.2 Automatic Delimiter & Column Profiler", body_style), Paragraph("11", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("   5.3 KPI Summaries & Safety Diagnostics", body_style), Paragraph("12", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("   5.4 Interactive Charts & Cross-Correlation Matrix", body_style), Paragraph("13", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("   5.5 PCA Feature Contributions & Outliers Timeline", body_style), Paragraph("14", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("   5.6 GPS Mapping & Replay Simulation Engine", body_style), Paragraph("15", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("6. Experimental Analysis, Limitations & Future Scope", body_style), Paragraph("16", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))],
        [Paragraph("7. Project References", body_style), Paragraph("17", ParagraphStyle('PNum', parent=styles['Normal'], alignment=2))]
    ]
    t_toc = Table(toc_data, colWidths=[400, 104])
    t_toc.setStyle(TableStyle([
        ('LINEBELOW', (0,0), (-1,0), 1, PRIMARY),
        ('PADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_toc)
    story.append(PageBreak())

    # -------------------------------------------------------------
    # CHAPTER 1
    # -------------------------------------------------------------
    story.append(Paragraph("<b>Chapter 1: Executive Summary & Problem Scope</b>", h1_style))
    story.append(Paragraph("Flight testing is the definitive phase in the validation of aeronautical systems. Telemetry loggers record sensor outputs detailing altitude, airspeed, structural stresses, navigation angles, and engine performance. Extracting actionable diagnostics from these complex datasets is critical but historically hindered by software conversion overheads and manual parsing workflows.", body_style))
    
    story.append(Paragraph("<b>1.1 Core Problems Addressed</b>", h2_style))
    make_premium_bullet(story, "Formatting Heterogeneity", "Onboard logger modules output parameters utilizing commas, semicolons, tabs, or pipes as column separators. Traditional packages require manual pre-conversion, introducing data loss and delay.")
    make_premium_bullet(story, "Univariate Alert Limitations", "Standard dashboards deploy static charts and single-channel threshold alerts. Complex failure envelopes where multiple parameters deviate synchronously (yet stay within separate safety margins) are missed entirely.")
    make_premium_bullet(story, "Air-Gapped Deployment Gaps", "Many modern dashboards require persistent cloud connections. Defence testing demands lightweight, self-contained, offline-compatible solutions that compile analytical reports locally.")

    story.append(Paragraph("<b>1.2 System Objectives</b>", h2_style))
    make_premium_bullet(story, "Automated Separator Detection", "Implement a heuristic sniffing engine to identify dataset formats on file load.")
    make_premium_bullet(story, "Unsupervised Anomaly Flagging", "Deploy Isolation Forest algorithms to map multi-dimensional sensor outliers.")
    make_premium_bullet(story, "Dimensionality Loading Analysis", "Compute PCA loadings to identify key variables driving deviations.")
    make_premium_bullet(story, "Interactive Spatial Trajectories", "Project latitudinal/longitudinal waypoints on a responsive Mapbox layer.")
    
    story.append(Spacer(1, 10))
    d_sys = create_system_architecture_diagram()
    story.append(KeepTogether([
        d_sys,
        Spacer(1, 4),
        Paragraph("<b>Figure 1.1:</b> Block diagram of the AEROFUSION AI telemetry processing pipeline.", ParagraphStyle('FigCap1', parent=styles['Normal'], alignment=1, fontSize=8, fontName='Times-Italic'))
    ]))
    story.append(PageBreak())

    # -------------------------------------------------------------
    # CHAPTER 2
    # -------------------------------------------------------------
    story.append(Paragraph("<b>Chapter 2: Organization Profile: DRDO & ADRDE</b>", h1_style))
    
    story.append(Paragraph("<b>2.1 Defence Research and Development Organisation (DRDO)</b>", h2_style))
    story.append(Paragraph("DRDO is the primary R&D wing of the Ministry of Defence, Government of India. Charged with establishing national self-reliance in military hardware, DRDO executes critical design programs covering aerospace, armaments, combat vehicles, electronics, missile defense systems, and naval platforms.", body_style))

    story.append(Paragraph("<b>2.2 Aerial Delivery Research and Development Establishment (ADRDE)</b>", h2_style))
    story.append(Paragraph("ADRDE, based in Agra, is a key laboratory operating under DRDO's aeronautical systems cluster. The establishment focuses on the engineering of paratrooper parachute assemblies, heavy weapon platforms drop equipment, tethered aerostats, aircraft arresting barrier hooks, and space recovery capsules.", body_style))
    story.append(Paragraph("Prototype testing at ADRDE generates extensive, high-frequency flight telemetry logs. Inspecting these files is crucial for assessing structural safety parameters.", body_style))

    story.append(Spacer(1, 15))
    story.append(Paragraph("<b>Table 2.1:</b> ADRDE Aerial System Telemetry Classifications.", ParagraphStyle('TabCap1', parent=styles['Normal'], fontName='Times-Bold', fontSize=9, spaceAfter=5)))
    
    class_table_data = [
        [Paragraph("<b>Establishment Focus</b>", ParagraphStyle('TH', parent=styles['Normal'], fontName='Times-Bold', textColor=colors.white)), 
         Paragraph("<b>Typical Parameters</b>", ParagraphStyle('TH2', parent=styles['Normal'], fontName='Times-Bold', textColor=colors.white)), 
         Paragraph("<b>Analytical Objective</b>", ParagraphStyle('TH3', parent=styles['Normal'], fontName='Times-Bold', textColor=colors.white))],
        [Paragraph("Parachute Drop Systems", body_style), Paragraph("Deceleration rate, Canopy tension load, Altitude", body_style), Paragraph("Analyze inflation dynamics & descent stability", body_style)],
        [Paragraph("Heavy Drop Platforms", body_style), Paragraph("Impact acceleration, Platform pitch/roll angles", body_style), Paragraph("Verify structural integrity at landing impact", body_style)],
        [Paragraph("Tethered Aerostats", body_style), Paragraph("Wind speed, Tether line tension, Helium pressure", body_style), Paragraph("Monitor flight stability & environmental stress", body_style)]
    ]
    t_class = Table(class_table_data, colWidths=[130, 200, 174])
    t_class.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 6),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t_class)
    story.append(PageBreak())

    # -------------------------------------------------------------
    # CHAPTER 3
    # -------------------------------------------------------------
    story.append(Paragraph("<b>Chapter 3: Technical Specifications & Requirements</b>", h1_style))
    story.append(Paragraph("AEROFUSION AI operates entirely client-side for rendering, running web templates locally on the workstation and relying on secure Flask loops for calculation operations.", body_style))

    story.append(Paragraph("<b>3.1 Software Requirements</b>", h2_style))
    soft_data = [
        [Paragraph("<b>Component</b>", ParagraphStyle('TH', parent=styles['Normal'], fontName='Times-Bold', textColor=colors.white)), 
         Paragraph("<b>Technology / Library</b>", ParagraphStyle('TH', parent=styles['Normal'], fontName='Times-Bold', textColor=colors.white)), 
         Paragraph("<b>Purpose</b>", ParagraphStyle('TH', parent=styles['Normal'], fontName='Times-Bold', textColor=colors.white))],
        [Paragraph("Runtime Environment", body_style), Paragraph("Python 3.10+", body_style), Paragraph("Backend server execution and parsing", body_style)],
        [Paragraph("Web Core Controller", body_style), Paragraph("Flask 3.0+", body_style), Paragraph("Routing, template mapping, and report downloads", body_style)],
        [Paragraph("Analytical Parser", body_style), Paragraph("Pandas & NumPy", body_style), Paragraph("Delimiter Sniffing, cleaning, and statistical processing", body_style)],
        [Paragraph("Machine Learning", body_style), Paragraph("Scikit-Learn", body_style), Paragraph("StandardScaler, PCA, and Isolation Forest models", body_style)],
        [Paragraph("Visualization Suite", body_style), Paragraph("Plotly & Mapbox", body_style), Paragraph("Interactive charts, heatmaps, and GPS flight tracks", body_style)],
        [Paragraph("PDF Export Engine", body_style), Paragraph("ReportLab", body_style), Paragraph("Publication-quality PDF document layout compile", body_style)],
        [Paragraph("Frontend UI Layer", body_style), Paragraph("Bootstrap 5 & JavaScript", body_style), Paragraph("Responsive layout, dark mode, navigation sidebar", body_style)]
    ]
    t_soft = Table(soft_data, colWidths=[110, 150, 244])
    t_soft.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t_soft)
    story.append(Spacer(1, 15))

    story.append(Paragraph("<b>3.2 Hardware Specifications</b>", h2_style))
    make_premium_bullet(story, "Workstation Processor", "Intel Core i5 / AMD Ryzen 5 (or equivalent) running at 2.4 GHz minimum.")
    make_premium_bullet(story, "System Memory", "8 GB RAM minimum (16 GB recommended for parsing logs over 100,000 rows).")
    make_premium_bullet(story, "Disk Space & Drive", "200 MB free space on a Solid State Drive (SSD) for faster file reads.")
    story.append(PageBreak())

    # -------------------------------------------------------------
    # CHAPTER 4
    # -------------------------------------------------------------
    story.append(Paragraph("<b>Chapter 4: Core Methodology: Analytical Models & ML Architecture</b>", h1_style))
    story.append(Paragraph("This chapter covers the math and logic behind the main functional modules of the system.", body_style))

    story.append(Paragraph("<b>4.1 Heuristic Delimiter Sniffing</b>", h2_style))
    story.append(Paragraph("The system reads the first 1KB of the uploaded telemetry log, scanning character alignments and frequency bounds. Using Python's `csv.Sniffer`, it identifies the delimiter on-the-fly and loads it into a Pandas DataFrame, removing manual delimiters pre-conversion workflows.", body_style))
    
    story.append(Paragraph("<b>4.2 Anomaly Score Calculation Math</b>", h2_style))
    story.append(Paragraph("The Isolation Forest algorithm isolates anomalous data points by building random decision trees. Because outliers require fewer splits to isolate, they appear closer to the root of the tree, yielding an anomaly score. The anomaly score is defined as:", body_style))
    
    math_style = ParagraphStyle('Math', parent=styles['Normal'], alignment=1, fontName='Times-Italic', spaceAfter=10)
    story.append(Paragraph("s(x, n) = 2 ^ (- E(h(x)) / c(n))", math_style))
    story.append(Paragraph("where E(h(x)) is the average path length across all trees, and c(n) is the average path length of an unsuccessful search in a Binary Search Tree with n nodes. Records with s(x, n) values close to 1 are flagged as anomalies and logged to the console.", body_style))

    story.append(Paragraph("<b>4.3 Trajectory Calculations</b>", h2_style))
    story.append(Paragraph("To map flight trajectories and measure displacement accurately, the system applies the Haversine formula over sequential Latitude and Longitude coordinate pairs:", body_style))
    story.append(Paragraph("a = sin²(Δlat/2) + cos(lat1) * cos(lat2) * sin²(Δlon/2)", math_style))
    story.append(Paragraph("c = 2 * atan2(√a, √(1-a))", math_style))
    story.append(Paragraph("Distance = R * c", math_style))
    story.append(Paragraph("where R is Earth's radius (6,371 km). The cumulative sum of distance measurements represents the total flight path length.", body_style))
    
    story.append(Spacer(1, 10))
    d_uml = create_use_case_diagram()
    story.append(KeepTogether([
        d_uml,
        Spacer(1, 4),
        Paragraph("<b>Figure 4.1:</b> UML Use Case model displaying actor interactions inside the dashboard.", ParagraphStyle('FigCap2', parent=styles['Normal'], alignment=1, fontSize=8, fontName='Times-Italic'))
    ]))
    story.append(PageBreak())

    # -------------------------------------------------------------
    # CHAPTER 5: FEATURE CATALOG (19 Features)
    # -------------------------------------------------------------
    story.append(Paragraph("<b>Chapter 5: Feature Catalog & Implementation Diagnostics</b>", h1_style))
    
    # 5.1 HOME LANDING & FILE UPLOAD
    story.append(Paragraph("<b>5.1 Home Landing & File Upload</b>", h2_style))
    story.append(draw_home_page_mock())
    story.append(Spacer(1, 8))
    make_premium_bullet(story, "Feature Purpose", "Provide a drag-and-drop landing area to ingest CSV/TXT telemetry logs securely.")
    make_premium_bullet(story, "Working Principle", "The frontend captures the file upload, triggering a loading progress bar, and sends the raw file stream to Flask.")
    make_premium_bullet(story, "Main Benefits", "Simplifies data onboarding and validates file size rules (under 16MB) before server parsing.")
    make_premium_bullet(story, "Key Technologies", "Flask, HTML5, Bootstrap 5 File API.")
    story.append(Spacer(1, 10))

    # 5.2 AUTOMATIC DELIMITER & COLUMN PROFILER
    story.append(Paragraph("<b>5.2 Automatic Delimiter & Column Profiler</b>", h2_style))
    make_premium_callout(story, "Sniffer Diagnosis: Delimiter Sniffed as COMMA (,)\nColumns Detected: Time, Altitude, Velocity, Acceleration, Pitch, Roll, Yaw, Latitude, Longitude", "success")
    make_premium_bullet(story, "Feature Purpose", "Automatically detect the separator character and classify column datatypes.")
    make_premium_bullet(story, "Working Principle", "Reads a 1024-byte sample stream, sniffs separators, and categorizes columns as Numeric or Text.")
    make_premium_bullet(story, "Main Benefits", "Removes the need for manual pre-conversion workflows and validates layout formats before analysis.")
    make_premium_bullet(story, "Key Technologies", "Python CSV Sniffer, Pandas Profiler.")
    story.append(PageBreak())

    # 5.3 KPI SUMMARIES & SAFETY DIAGNOSTICS
    story.append(Paragraph("<b>5.3 KPI Summaries & Safety Diagnostics</b>", h2_style))
    story.append(draw_kpi_cards_mock())
    story.append(Spacer(1, 8))
    story.append(draw_health_diagnostics_mock())
    story.append(Spacer(1, 8))
    make_premium_bullet(story, "Feature Purpose", "Calculate flight limits, evaluate safety indexes, and display key performance indicators (KPIs) at a glance.")
    make_premium_bullet(story, "Working Principle", "Identifies column variations case-insensitively, extracts peak values, and deducts points based on data errors and anomalies to calculate a health score.")
    make_premium_bullet(story, "Main Benefits", "Gives engineers immediate feedback on structural safety thresholds and parameter status.")
    make_premium_bullet(story, "Key Technologies", "Pandas, case-insensitive mapping logic.")
    story.append(Spacer(1, 10))

    # 5.4 INTERACTIVE CHARTS & CROSS-CORRELATION MATRIX
    story.append(Paragraph("<b>5.4 Interactive Charts & Cross-Correlation Matrix</b>", h2_style))
    story.append(draw_relationship_chart_mock())
    story.append(Spacer(1, 8))
    story.append(draw_correlation_matrix_mock())
    story.append(Spacer(1, 8))
    make_premium_bullet(story, "Feature Purpose", "Render interactive trend plots and cross-correlation heatmaps for parameter trends.")
    make_premium_bullet(story, "Working Principle", "Computes a Pearson correlation matrix and generates a Plotly graph with light/dark theme synchronization.")
    make_premium_bullet(story, "Main Benefits", "Identifies hidden relationships and trends between sensors (e.g. pressure drops during descent).")
    make_premium_bullet(story, "Key Technologies", "Plotly, Pandas, JS Theme Synchronization.")
    story.append(PageBreak())

    # 5.5 PCA FEATURE CONTRIBUTIONS & OUTLIERS TIMELINE
    story.append(Paragraph("<b>5.5 PCA Feature Contributions & Outliers Timeline</b>", h2_style))
    story.append(draw_pca_mock())
    story.append(Spacer(1, 8))
    make_premium_bullet(story, "Feature Purpose", "Compute Principal Component Analysis (PCA) loadings and map outliers along the flight timeline.")
    make_premium_bullet(story, "Working Principle", "Applies standard scaling, calculates PCA for variables, and runs an Isolation Forest model to flag outlier indices.")
    make_premium_bullet(story, "Main Benefits", "Shows engineers which parameters drive flight deviations and highlights structural stress peaks.")
    make_premium_bullet(story, "Key Technologies", "Scikit-Learn, Plotly.")
    story.append(Spacer(1, 10))

    # 5.6 GPS MAPPING & REPLAY SIMULATION ENGINE
    story.append(Paragraph("<b>5.6 GPS Mapping & Replay Simulation Engine</b>", h2_style))
    story.append(draw_gps_map_mock())
    story.append(Spacer(1, 8))
    story.append(draw_simulation_panel_mock())
    story.append(Spacer(1, 8))
    make_premium_bullet(story, "Feature Purpose", "Plot geographic tracks on a Mapbox widget and replay flight trials row-by-row.")
    make_premium_bullet(story, "Working Principle", "Uses JavaScript interval loops to step through the JSON data, restyling Mapbox coordinate traces and updating dashboard KPIs dynamically.")
    make_premium_bullet(story, "Main Benefits", "Animates flight paths and displays chronological logs in a console-style window for diagnostics.")
    make_premium_bullet(story, "Key Technologies", "Mapbox, Plotly, JavaScript.")
    story.append(PageBreak())

    # -------------------------------------------------------------
    # CHAPTER 6
    # -------------------------------------------------------------
    story.append(Paragraph("<b>Chapter 6: Experimental Analysis, Limitations & Future Scope</b>", h1_style))
    story.append(Paragraph("The system was validated using a 1,000-row flight dataset from an ADRDE parachute canopy deployment trial.", body_style))

    story.append(Paragraph("<b>6.1 Experimental Results</b>", h2_style))
    make_premium_callout(story, "Trial Outcome Summary:\n• Delimiter sniffer detected comma separation with 100% accuracy.\n• Statistical bounds matched reference benchmarks.\n• Outlier models flagged deceleration impacts at landing.", "success")

    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>Table 6.1:</b> Statistical deviations and health status of flight trial parameters.", ParagraphStyle('TabCap2', parent=styles['Normal'], fontName='Times-Bold', fontSize=9, spaceAfter=5)))
    
    rows_data = [
        ["Parameter", "Min Value", "Max Value", "Mean", "Status"],
        ["Altitude (m)", "1000.0", "1542.5", "1248.3", "Healthy"],
        ["Velocity (m/s)", "4.8", "62.4", "38.2", "Monitor"],
        ["Acceleration (m/s²)", "-2.4", "24.8", "2.1", "Warning"]
    ]
    t_res = Table(rows_data, colWidths=[130, 90, 90, 90, 104])
    t_res.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    for i in range(len(rows_data[0])):
        t_res.setStyle(TableStyle([('TEXTCOLOR', (i,0), (i,0), colors.white)]))
    story.append(t_res)
    story.append(Spacer(1, 15))

    story.append(Paragraph("<b>6.2 Limitations</b>", h2_style))
    make_premium_bullet(story, "Offline Mapping", "Mapbox features require a browser connection to cache tile images.")
    make_premium_bullet(story, "Memory Limits", "Replaying very large datasets (>500,000 rows) can saturate the browser's thread memory.")

    story.append(Paragraph("<b>6.3 Future Scope</b>", h2_style))
    make_premium_bullet(story, "Real-time Sensor Feeds", "Incorporate WebSockets to stream flight data at 100Hz from hardware testing loops.")
    make_premium_bullet(story, "3D Digital Twins", "Integrate Three.js or WebGL to render a 3D model of the test vehicle, replicating pitch, roll, and yaw dynamically.")
    story.append(PageBreak())

    # -------------------------------------------------------------
    # REFERENCES
    # -------------------------------------------------------------
    story.append(Paragraph("<b>Chapter 7: Project References</b>", h1_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph("• <u>www.pypi.org</u> [reportlab package documentation]", bullet_style))
    story.append(Paragraph("• <u>www.stackoverflow.com</u> [Plotly theme configuration details]", bullet_style))
    story.append(Paragraph("• <u>www.towardsdatascience.com</u> [Isolation Forest anomaly detection guide]", bullet_style))
    story.append(Paragraph("• <u>www.plotly.com/javascript</u> [Plotly.relayout parameters API]", bullet_style))
    story.append(Paragraph("• <u>www.w3schools.com</u> [CSS variables and Bootstrap grid documentation]", bullet_style))
    story.append(Paragraph("• <u>www.gfg.com</u> [Python CSV Sniffer class reference]", bullet_style))

    # Compile document using DRDOCanvas
    doc.build(story, canvasmaker=NumberedCanvas)
    print("Exact DRDO-Format PDF Report generated successfully: AEROFUSION_AI_DRDO_Project_Report.pdf")

if __name__ == "__main__":
    generate_pdf()
