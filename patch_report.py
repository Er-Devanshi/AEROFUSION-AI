"""Directly patch the problematic line in generate_final_report.py"""
with open('generate_final_report.py', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
skip_next = False
for i, line in enumerate(lines):
    if skip_next:
        skip_next = False
        continue
    # Fix the specific bad line
    if 'AEROFUSION AI -- Telemetry Intelligence Dashboard"</b>' in line and line.strip().startswith('"This is to certify'):
        # Replace with the corrected version
        new_lines.append('        "This is to certify that the project entitled <b>AEROFUSION AI -- Telemetry Intelligence Dashboard</b> "\n')
    elif '"AEROFUSION AI -- Telemetry Intelligence Dashboard"' in line and '<b>' in line:
        fixed = line.replace('"AEROFUSION AI -- Telemetry Intelligence Dashboard"', 'AEROFUSION AI -- Telemetry Intelligence Dashboard')
        new_lines.append(fixed)
    else:
        new_lines.append(line)

with open('generate_final_report.py', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("Patched file. Lines changed.")

# Also check for declaration page similar issue
with open('generate_final_report.py', encoding='utf-8') as f:
    content = f.read()

# Fix declaration similar issue
import re
# Fix pattern: "AEROFUSION AI -- Telemetry Intelligence Dashboard" inside Python strings
# These appear as: <b>"AEROFUSION AI -- Telemetry Intelligence Dashboard"</b>
content = content.replace(
    '<b>"AEROFUSION AI -- Telemetry Intelligence Dashboard"</b>',
    '<b>AEROFUSION AI -- Telemetry Intelligence Dashboard</b>'
)

with open('generate_final_report.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done")
