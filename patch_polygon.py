"""Patch polygon calls in generate_final_report.py - replace canvas.polygon with canvas.beginPath/lineTo"""
with open('generate_final_report.py', encoding='utf-8') as f:
    content = f.read()

# Replace all occurrences of c.polygon([...], fill=1, stroke=0) with proper path drawing
# The polygon calls are in _arrow method and _box - let's just patch the _arrow method
# to use drawOn/path approach

# Fix 1: in _arrow method of ArchitectureDiagram, replace polygon with path
old_arrow = '''    def _arrow(self, c, x1, y1, x2, y2):
        c.setStrokeColor(GRAY)
        c.setLineWidth(1)
        c.line(x1, y1, x2, y2)
        # arrowhead
        c.setFillColor(GRAY)
        c.setStrokeColor(GRAY)
        if y2 < y1:  # pointing down
            c.polygon([x2, y2, x2-4, y2+8, x2+4, y2+8], fill=1, stroke=0)
        else:
            c.polygon([x2, y2, x2-4, y2-8, x2+4, y2-8], fill=1, stroke=0)'''

new_arrow = '''    def _arrow(self, c, x1, y1, x2, y2):
        c.setStrokeColor(GRAY)
        c.setLineWidth(1)
        c.line(x1, y1, x2, y2)
        # arrowhead using path
        c.setFillColor(GRAY)
        c.setStrokeColor(GRAY)
        p = c.beginPath()
        if y2 < y1:  # pointing down
            p.moveTo(x2, y2)
            p.lineTo(x2-4, y2+8)
            p.lineTo(x2+4, y2+8)
        else:
            p.moveTo(x2, y2)
            p.lineTo(x2-4, y2-8)
            p.lineTo(x2+4, y2-8)
        p.close()
        c.drawPath(p, fill=1, stroke=0)'''

content = content.replace(old_arrow, new_arrow)

# Fix DataFlowDiagram arrows
old_arrow2 = '''                c.setFillColor(GRAY)
                c.setStrokeColor(GRAY)
                c.setLineWidth(0.8)
                c.line(ax, ay, ax + 0.08*cm, ay)
                c.polygon([ax+0.08*cm, ay, ax-0.02*cm, ay+3, ax-0.02*cm, ay-3], fill=1, stroke=0)'''
new_arrow2 = '''                c.setFillColor(GRAY)
                c.setStrokeColor(GRAY)
                c.setLineWidth(0.8)
                c.line(ax, ay, ax + 0.08*cm, ay)
                p2 = c.beginPath()
                p2.moveTo(ax+0.08*cm, ay)
                p2.lineTo(ax-0.02*cm, ay+3)
                p2.lineTo(ax-0.02*cm, ay-3)
                p2.close()
                c.drawPath(p2, fill=1, stroke=0)'''
content = content.replace(old_arrow2, new_arrow2)

# Fix MLPipelineDiagram arrows
old_arrow3 = '''                    c.setFillColor(GRAY)
                    c.setStrokeColor(GRAY)
                    c.setLineWidth(0.7)
                    c.line(ax, ay, ax+0.06*cm, ay)
                    c.polygon([ax+0.06*cm, ay, ax-0.01*cm, ay+3, ax-0.01*cm, ay-3], fill=1, stroke=0)'''
new_arrow3 = '''                    c.setFillColor(GRAY)
                    c.setStrokeColor(GRAY)
                    c.setLineWidth(0.7)
                    c.line(ax, ay, ax+0.06*cm, ay)
                    p3 = c.beginPath()
                    p3.moveTo(ax+0.06*cm, ay)
                    p3.lineTo(ax-0.01*cm, ay+3)
                    p3.lineTo(ax-0.01*cm, ay-3)
                    p3.close()
                    c.drawPath(p3, fill=1, stroke=0)'''
content = content.replace(old_arrow3, new_arrow3)

with open('generate_final_report.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("All polygon calls patched.")
