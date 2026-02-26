#!/usr/bin/env python3
"""Convert INTERVIEW_GUIDE.md to a styled HTML file and open it for Print-to-PDF."""
import markdown
from pathlib import Path

md_path = Path(__file__).parent / "INTERVIEW_GUIDE.md"
out_path = Path(__file__).parent / "INTERVIEW_GUIDE.html"

md_text = md_path.read_text()
html_body = markdown.markdown(md_text, extensions=["tables", "fenced_code"])

html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Property Insight Engine — Interview Guide</title>
<style>
  @import url('https://api.fontshare.com/v2/css?f[]=satoshi@400,500,600,700&display=swap');

  * {{ margin: 0; padding: 0; box-sizing: border-box; }}

  body {{
    font-family: 'Satoshi', -apple-system, sans-serif;
    color: #1a1a2e;
    line-height: 1.7;
    max-width: 800px;
    margin: 0 auto;
    padding: 40px 32px;
    font-size: 14px;
  }}

  h1 {{
    font-size: 28px;
    font-weight: 700;
    color: #111;
    margin: 0 0 8px 0;
    padding-bottom: 12px;
    border-bottom: 3px solid #F97316;
  }}

  h2 {{
    font-size: 20px;
    font-weight: 700;
    color: #F97316;
    margin: 36px 0 12px 0;
    padding-bottom: 6px;
    border-bottom: 1px solid #e5e7eb;
  }}

  h3 {{
    font-size: 16px;
    font-weight: 600;
    color: #374151;
    margin: 24px 0 8px 0;
  }}

  h4 {{
    font-size: 14px;
    font-weight: 600;
    color: #6b7280;
    margin: 16px 0 6px 0;
  }}

  p {{
    margin: 8px 0;
    color: #374151;
  }}

  blockquote {{
    margin: 12px 0;
    padding: 12px 16px;
    background: #FFF7ED;
    border-left: 4px solid #F97316;
    border-radius: 0 8px 8px 0;
    color: #1f2937;
    font-style: normal;
  }}

  blockquote p {{
    color: #1f2937;
    margin: 4px 0;
  }}

  code {{
    background: #f3f4f6;
    padding: 2px 6px;
    border-radius: 4px;
    font-size: 13px;
    font-family: 'SF Mono', 'Fira Code', monospace;
  }}

  pre {{
    background: #1f2937;
    color: #e5e7eb;
    padding: 16px;
    border-radius: 8px;
    overflow-x: auto;
    margin: 12px 0;
    font-size: 13px;
    line-height: 1.5;
  }}

  pre code {{
    background: none;
    padding: 0;
    color: inherit;
  }}

  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0;
    font-size: 13px;
  }}

  th {{
    background: #F97316;
    color: white;
    padding: 10px 12px;
    text-align: left;
    font-weight: 600;
  }}

  td {{
    padding: 10px 12px;
    border-bottom: 1px solid #e5e7eb;
    color: #374151;
  }}

  tr:nth-child(even) td {{
    background: #f9fafb;
  }}

  ol, ul {{
    margin: 8px 0 8px 24px;
    color: #374151;
  }}

  li {{
    margin: 4px 0;
  }}

  hr {{
    border: none;
    border-top: 2px solid #e5e7eb;
    margin: 32px 0;
  }}

  strong {{
    color: #111827;
  }}

  @media print {{
    body {{ padding: 20px; font-size: 12px; }}
    h2 {{ page-break-before: auto; }}
    blockquote {{ break-inside: avoid; }}
    pre {{ break-inside: avoid; }}
    table {{ break-inside: avoid; }}
  }}
</style>
</head>
<body>
{html_body}
</body>
</html>"""

out_path.write_text(html)
print(f"Generated: {out_path}")
