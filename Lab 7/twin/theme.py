"""Visual design carried over from the Week 6 Smart University Assistant:
navy sidebar, violet accent on cool paper, Manrope headings, DM Sans body.
Pure presentation: nothing here affects the tools or the loop."""

import gradio as gr

VIOLET = gr.themes.Color(
    c50="#efedff", c100="#e3e0ff", c200="#cbc5ff", c300="#ada4fb", c400="#8b7ff0",
    c500="#5b4fd0", c600="#4639b5", c700="#3a2f99", c800="#2f267b", c900="#241d5e",
    c950="#171240", name="violet_lab6",
)

THEME = gr.themes.Base(
    primary_hue=VIOLET,
    neutral_hue="slate",
    font=[gr.themes.GoogleFont("DM Sans"), "system-ui", "sans-serif"],
    font_mono=["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
    radius_size=gr.themes.sizes.radius_lg,
).set(
    body_background_fill="#f4f6fa",
    body_text_color="#172033",
    block_background_fill="#ffffff",
    block_border_color="#e3e7ef",
    block_shadow="0 1px 2px #1b28400a, 0 6px 20px #1b28400a",
    block_label_text_color="#556074",
    input_background_fill="#ffffff",
    input_border_color="#d6dbe6",
    input_border_color_focus="#5b4fd0",
    button_primary_background_fill="#5b4fd0",
    button_primary_background_fill_hover="#4639b5",
    button_primary_text_color="#ffffff",
    button_secondary_background_fill="#1a2540",
    button_secondary_background_fill_hover="#2a3650",
    button_secondary_text_color="#ffffff",
    checkbox_background_color_selected="#5b4fd0",
    checkbox_border_color_selected="#5b4fd0",
)

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@600;700;800&display=swap');

:root{--ink:#172033;--muted:#556074;--line:#e3e7ef;--accent:#5b4fd0;--accent-soft:#efedff;
  --navy:#111a2d;--navy-2:#1a2540;--navy-line:#2a3650;--navy-text:#b7c0d2;
  --pass:#13795b;--pass-soft:#e6f5ef;--fail:#b4232f;--fail-soft:#fdecee;--warn:#9a5b00;--warn-soft:#fff5e5}

.gradio-container,.gradio-container>.main,.gradio-container .contain,.gradio-container .wrap.app,
body>gradio-app,.app{max-width:none!important;padding:0!important;margin:0!important}
#sidebar b,#sidebar strong,#sidebar .prose b,#sidebar .prose strong{color:#fff!important}
#sidebar code{color:#d9d4ff!important;background:#ffffff14!important;border-radius:5px;padding:1px 6px}
#sidebar small,#sidebar .stat-row span{color:var(--navy-text)!important}
#sidebar h3{color:#8c97ad!important}
footer{display:none!important}
#app-shell{gap:0!important;min-height:100vh;align-items:stretch;flex-wrap:wrap}

/* ---------- sidebar ---------- */
#sidebar{background:var(--navy)!important;padding:24px 18px!important;gap:16px!important;
  border:none!important;border-radius:0!important;color:var(--navy-text);flex:0 0 272px!important}
#sidebar .block,#sidebar .html-container{background:transparent!important;border:none!important;
  box-shadow:none!important;padding:0!important}
.brand{display:flex;gap:12px;align-items:center;color:#fff}
.brand-mark{display:grid;place-items:center;width:42px;height:42px;border-radius:12px;
  background:linear-gradient(135deg,#7b70f0,#5b4fd0);font:800 15px Manrope,sans-serif;color:#fff}
.brand strong{display:block;font:700 15px/1.25 Manrope,sans-serif}
.brand small{color:var(--navy-text);font-size:12.5px}
.side-card{background:var(--navy-2);border:1px solid var(--navy-line);border-radius:14px;padding:14px 16px}
.side-card h3{font:700 11px Manrope,sans-serif;letter-spacing:.08em;text-transform:uppercase;
  color:#8c97ad;margin:0 0 10px}
.side-card p{margin:0;font-size:14px;line-height:1.5;color:#dfe4ee}
.side-card .muted{color:var(--navy-text);font-size:13px;margin-top:6px}
.stat-row{display:flex;justify-content:space-between;align-items:baseline;padding:5px 0;
  border-bottom:1px dashed var(--navy-line);font-size:13.5px}
.stat-row:last-child{border-bottom:none}
.stat-row b{color:#fff;font:700 14px Manrope,sans-serif;font-variant-numeric:tabular-nums}
.meter{height:6px;border-radius:6px;background:var(--navy-line);margin:8px 0 4px;overflow:hidden}
.meter span{display:block;height:100%;background:linear-gradient(90deg,#7b70f0,#a79ffb);border-radius:6px}
.mode{display:flex;gap:10px;align-items:center;font-size:13.5px;color:#dfe4ee}
.dot{width:9px;height:9px;border-radius:50%;flex:none;box-shadow:0 0 0 3px #ffffff14}
.dot-off{background:#8c97ad}.dot-live{background:#3ad29f}.dot-fail{background:#f0a73a}
#new-chat{margin-top:auto}

/* ---------- main ---------- */
#main{padding:28px 36px 24px!important;gap:16px!important;min-width:0;flex:1 1 520px!important}
.page-header{display:flex;justify-content:space-between;gap:16px;align-items:flex-start;flex-wrap:wrap}
.eyebrow{font:700 12px Manrope,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:var(--accent);margin:0 0 4px}
.page-header h1{font:800 clamp(24px,3vw,30px)/1.2 Manrope,sans-serif;color:var(--ink);margin:0 0 6px}
.lede{color:var(--muted);margin:0;max-width:62ch;font-size:15.5px}
.pills{display:flex;gap:8px;flex-wrap:wrap}
.pill{display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border-radius:999px;font-size:12.5px;font-weight:600;white-space:nowrap}
.pill-safe{background:var(--pass-soft);color:var(--pass)}
.pill-ai{background:var(--accent-soft);color:var(--accent)}

#chatbot{border-radius:14px!important}
#chatbot .message.user,#chatbot [data-testid="user"]{background:var(--accent)!important;color:#fff!important;border:none!important}
#chatbot .message.user *,#chatbot [data-testid="user"] *{color:#fff!important}
#chatbot [data-testid="bot"]{background:#f7f8fb!important;border:1px solid var(--line)!important}
#composer{gap:10px!important;align-items:stretch}
#send-btn{min-width:110px}

#confirm-box{border:1px solid #f0d9b0!important;background:var(--warn-soft)!important;border-radius:12px!important}
#confirm-box label span{color:#5c3a00;font-weight:600}

/* ---------- tool-call trail (Week 6 signature) ---------- */
.trail{border:1px solid var(--line);border-radius:14px;background:#fff;padding:14px 16px}
.trail-head{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:baseline;margin-bottom:8px}
.trail-head h3{font:700 14px Manrope,sans-serif;margin:0;color:var(--ink)}
.trail-meta{font-size:12.5px;color:var(--muted);font-variant-numeric:tabular-nums}
.trail ol{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.step{display:grid;grid-template-columns:28px 1fr auto;gap:10px;align-items:start;padding:10px 12px;
  border-radius:10px;background:#f7f8fb;border:1px solid var(--line)}
.step-no{display:grid;place-items:center;width:24px;height:24px;border-radius:50%;background:var(--accent-soft);
  color:var(--accent);font:700 12px Manrope,sans-serif}
.step code{font-size:12.5px;background:#eef0f6;border-radius:5px;padding:1px 6px;word-break:break-word}
.step .result{display:block;margin-top:4px;font-size:12.5px;color:var(--muted);word-break:break-word}
.badge{font-size:11.5px;font-weight:700;padding:3px 9px;border-radius:999px;text-transform:uppercase;letter-spacing:.03em}
.badge-ok{background:var(--pass-soft);color:var(--pass)}
.badge-no{background:var(--fail-soft);color:var(--fail)}
.badge-warn{background:var(--warn-soft);color:var(--warn)}
.empty{color:var(--muted);font-size:14px;margin:0}
.foot{color:var(--muted);font-size:12.5px;text-align:center;padding-top:6px}

/* ---------- phone (360px+) ---------- */
@media (max-width: 820px){
  #sidebar{flex:1 1 100%!important;padding:16px!important}
  #main{padding:18px 14px!important}
  #new-chat{margin-top:0}
  .step{grid-template-columns:24px 1fr}
  .step .badge{grid-column:2;justify-self:start}
}
"""
