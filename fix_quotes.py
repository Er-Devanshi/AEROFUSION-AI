"""Fix all quote-in-quote string issues in generate_final_report.py"""
import re

with open('generate_final_report.py', encoding='utf-8') as f:
    content = f.read()

# Replace straight double-quotes that are used as typographic quotes inside HTML bold tags
# Pattern: <b>"text"</b>  ->  <b>text</b>
content = content.replace('<b>"AEROFUSION AI -- Telemetry Intelligence Dashboard"</b>', '<b>AEROFUSION AI -- Telemetry Intelligence Dashboard</b>')
content = content.replace('<b>"This is to certify', '<b>This is to certify')

# Also fix declaration page
content = content.replace('"AEROFUSION AI -- Telemetry Intelligence Dashboard"', 'AEROFUSION AI -- Telemetry Intelligence Dashboard')

with open('generate_final_report.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Done patching quotes")
