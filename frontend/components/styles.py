"""Custom CSS for the AdFusion professional dark-mode dashboard."""

DARK_THEME_CSS = """
<style>
/* ── CSS Variables ─────────────────────────────────────────────────── */
:root {
    --bg-primary: #0e1117;
    --bg-secondary: #161b22;
    --bg-card: #1c2333;
    --bg-card-hover: #222d3f;
    --border-color: #30363d;
    --text-primary: #e6edf3;
    --text-secondary: #8b949e;
    --text-muted: #6e7681;
    --accent-blue: #58a6ff;
    --accent-green: #3fb950;
    --accent-red: #f85149;
    --accent-orange: #d29922;
    --accent-purple: #bc8cff;
    --accent-cyan: #39d2c0;
    --gradient-blue: linear-gradient(135deg, #1a3a5c, #0e1117);
    --gradient-green: linear-gradient(135deg, #1a3c2a, #0e1117);
    --gradient-purple: linear-gradient(135deg, #2d1f4e, #0e1117);
    --shadow-card: 0 2px 12px rgba(0, 0, 0, 0.4);
    --shadow-card-hover: 0 4px 20px rgba(88, 166, 255, 0.15);
    --radius-sm: 6px;
    --radius-md: 10px;
    --radius-lg: 16px;
}

/* ── Global Overrides ──────────────────────────────────────────────── */
.stApp {
    background-color: var(--bg-primary);
    color: var(--text-primary);
}

header[data-testid="stHeader"] {
    background-color: var(--bg-primary);
}

section[data-testid="stSidebar"] {
    background-color: var(--bg-secondary);
    border-right: 1px solid var(--border-color);
}

section[data-testid="stSidebar"] .stRadio label {
    color: var(--text-secondary) !important;
    font-weight: 500;
    padding: 6px 12px;
    border-radius: var(--radius-sm);
    transition: all 0.2s ease;
}

section[data-testid="stSidebar"] .stRadio label:hover {
    background-color: rgba(88, 166, 255, 0.1);
    color: var(--accent-blue) !important;
}

/* ── Metric Card ───────────────────────────────────────────────────── */
.adfusion-metric-card {
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-md);
    padding: 20px 24px;
    box-shadow: var(--shadow-card);
    transition: all 0.3s ease;
    position: relative;
    overflow: hidden;
}

.adfusion-metric-card::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: linear-gradient(90deg, var(--accent-blue), var(--accent-purple));
    opacity: 0;
    transition: opacity 0.3s ease;
}

.adfusion-metric-card:hover {
    border-color: var(--accent-blue);
    box-shadow: var(--shadow-card-hover);
    transform: translateY(-2px);
}

.adfusion-metric-card:hover::before {
    opacity: 1;
}

.adfusion-metric-card .metric-icon {
    font-size: 28px;
    margin-bottom: 8px;
    opacity: 0.9;
}

.adfusion-metric-card .metric-label {
    font-size: 13px;
    color: var(--text-secondary);
    text-transform: uppercase;
    letter-spacing: 1.2px;
    font-weight: 600;
    margin-bottom: 6px;
}

.adfusion-metric-card .metric-value {
    font-size: 32px;
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1.1;
    margin-bottom: 4px;
}

.adfusion-metric-card .metric-delta {
    font-size: 13px;
    font-weight: 600;
}

.adfusion-metric-card .metric-delta.positive {
    color: var(--accent-green);
}

.adfusion-metric-card .metric-delta.negative {
    color: var(--accent-red);
}

/* ── Ad Card ───────────────────────────────────────────────────────── */
.adfusion-ad-card {
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-md);
    padding: 20px;
    box-shadow: var(--shadow-card);
    transition: all 0.3s ease;
    height: 100%;
}

.adfusion-ad-card:hover {
    border-color: var(--accent-blue);
    box-shadow: var(--shadow-card-hover);
}

.adfusion-ad-card.winner {
    border-color: var(--accent-green);
    background: linear-gradient(135deg, rgba(63, 185, 80, 0.08), var(--bg-card));
    box-shadow: 0 0 20px rgba(63, 185, 80, 0.15);
}

.adfusion-ad-card.winner::after {
    content: 'WINNER';
    position: absolute;
    top: 12px;
    right: 12px;
    background: var(--accent-green);
    color: #000;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1px;
    padding: 3px 10px;
    border-radius: 20px;
}

.adfusion-ad-card .ad-id {
    font-family: 'SF Mono', 'Fira Code', monospace;
    font-size: 12px;
    color: var(--accent-cyan);
    background: rgba(57, 210, 192, 0.1);
    padding: 2px 8px;
    border-radius: 4px;
    display: inline-block;
    margin-bottom: 8px;
}

.adfusion-ad-card .ad-campaign {
    font-size: 16px;
    font-weight: 600;
    color: var(--text-primary);
    margin-bottom: 4px;
}

.adfusion-ad-card .ad-category {
    font-size: 12px;
    color: var(--accent-purple);
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin-bottom: 10px;
}

.adfusion-ad-card .ad-metrics {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-top: 12px;
}

.adfusion-ad-card .ad-metric-item {
    background: rgba(255, 255, 255, 0.03);
    border-radius: var(--radius-sm);
    padding: 8px 10px;
}

.adfusion-ad-card .ad-metric-item .label {
    font-size: 10px;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.8px;
}

.adfusion-ad-card .ad-metric-item .value {
    font-size: 15px;
    font-weight: 600;
    color: var(--text-primary);
}

/* ── Pipeline Stage Card ───────────────────────────────────────────── */
.pipeline-stage {
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-md);
    padding: 16px 20px;
    box-shadow: var(--shadow-card);
    text-align: center;
    position: relative;
    transition: all 0.3s ease;
}

.pipeline-stage:hover {
    border-color: var(--accent-blue);
    transform: translateY(-2px);
}

.pipeline-stage .stage-name {
    font-size: 13px;
    color: var(--text-secondary);
    text-transform: uppercase;
    letter-spacing: 1px;
    font-weight: 600;
    margin-bottom: 6px;
}

.pipeline-stage .stage-latency {
    font-size: 24px;
    font-weight: 700;
    color: var(--accent-blue);
}

.pipeline-stage .stage-status {
    font-size: 11px;
    margin-top: 6px;
    font-weight: 600;
}

.pipeline-stage .stage-status.success {
    color: var(--accent-green);
}

.pipeline-stage .stage-status.warning {
    color: var(--accent-orange);
}

.pipeline-stage .stage-status.error {
    color: var(--accent-red);
}

/* ── Explanation Card ──────────────────────────────────────────────── */
.explanation-card {
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: var(--radius-md);
    padding: 20px;
    box-shadow: var(--shadow-card);
    margin-bottom: 12px;
}

.explanation-card .explanation-title {
    font-size: 15px;
    font-weight: 600;
    color: var(--accent-blue);
    margin-bottom: 10px;
    display: flex;
    align-items: center;
    gap: 8px;
}

.explanation-card .explanation-content {
    font-size: 14px;
    color: var(--text-secondary);
    line-height: 1.6;
}

/* ── Winner Celebration ────────────────────────────────────────────── */
.winner-banner {
    background: linear-gradient(135deg, rgba(63, 185, 80, 0.15), rgba(88, 166, 255, 0.1));
    border: 2px solid var(--accent-green);
    border-radius: var(--radius-lg);
    padding: 30px;
    text-align: center;
    margin: 20px 0;
    animation: pulse-glow 2s ease-in-out infinite;
}

.winner-banner .winner-title {
    font-size: 28px;
    font-weight: 700;
    color: var(--accent-green);
    margin-bottom: 8px;
}

.winner-banner .winner-subtitle {
    font-size: 16px;
    color: var(--text-secondary);
}

.winner-banner .winner-ad-id {
    font-family: 'SF Mono', 'Fira Code', monospace;
    font-size: 20px;
    color: var(--accent-cyan);
    margin-top: 12px;
}

@keyframes pulse-glow {
    0%, 100% { box-shadow: 0 0 15px rgba(63, 185, 80, 0.2); }
    50% { box-shadow: 0 0 30px rgba(63, 185, 80, 0.35); }
}

/* ── Section Header ────────────────────────────────────────────────── */
.adfusion-section-header {
    font-size: 22px;
    font-weight: 700;
    color: var(--text-primary);
    margin-bottom: 20px;
    padding-bottom: 12px;
    border-bottom: 2px solid var(--border-color);
    display: flex;
    align-items: center;
    gap: 10px;
}

.adfusion-section-header .section-icon {
    font-size: 24px;
}

/* ── Page Title ────────────────────────────────────────────────────── */
.adfusion-page-title {
    font-size: 36px;
    font-weight: 800;
    background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 8px;
}

.adfusion-page-subtitle {
    font-size: 15px;
    color: var(--text-secondary);
    margin-bottom: 28px;
}

/* ── Table Overrides ───────────────────────────────────────────────── */
.stDataFrame {
    border-radius: var(--radius-md) !important;
    overflow: hidden;
}

.stDataFrame table {
    border-collapse: collapse;
}

.stDataFrame th {
    background-color: var(--bg-secondary) !important;
    color: var(--text-secondary) !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    font-size: 11px !important;
}

.stDataFrame td {
    background-color: var(--bg-card) !important;
    color: var(--text-primary) !important;
    border-color: var(--border-color) !important;
}

.stDataFrame tr:hover td {
    background-color: var(--bg-card-hover) !important;
}

/* ── Status Badges ─────────────────────────────────────────────────── */
.status-badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.status-badge.active {
    background: rgba(63, 185, 80, 0.15);
    color: var(--accent-green);
    border: 1px solid rgba(63, 185, 80, 0.3);
}

.status-badge.paused {
    background: rgba(210, 153, 34, 0.15);
    color: var(--accent-orange);
    border: 1px solid rgba(210, 153, 34, 0.3);
}

.status-badge.completed {
    background: rgba(139, 148, 158, 0.15);
    color: var(--text-secondary);
    border: 1px solid rgba(139, 148, 158, 0.3);
}

/* ── Health Indicator ──────────────────────────────────────────────── */
.health-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    display: inline-block;
    margin-right: 6px;
    animation: health-pulse 2s ease-in-out infinite;
}

.health-dot.healthy {
    background: var(--accent-green);
    box-shadow: 0 0 8px rgba(63, 185, 80, 0.5);
}

.health-dot.degraded {
    background: var(--accent-orange);
    box-shadow: 0 0 8px rgba(210, 153, 34, 0.5);
}

.health-dot.unhealthy {
    background: var(--accent-red);
    box-shadow: 0 0 8px rgba(248, 81, 73, 0.5);
}

@keyframes health-pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.6; }
}

/* ── Streamlit Component Overrides ─────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: var(--bg-secondary);
    border-radius: var(--radius-md);
    padding: 4px;
}

.stTabs [data-baseweb="tab"] {
    border-radius: var(--radius-sm);
    color: var(--text-secondary);
    font-weight: 500;
    padding: 8px 20px;
}

.stTabs [aria-selected="true"] {
    background: var(--bg-card) !important;
    color: var(--accent-blue) !important;
    border-bottom: none !important;
}

.stButton > button {
    background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
    color: #fff;
    border: none;
    border-radius: var(--radius-sm);
    font-weight: 600;
    padding: 8px 24px;
    transition: all 0.3s ease;
    box-shadow: 0 2px 8px rgba(88, 166, 255, 0.25);
}

.stButton > button:hover {
    box-shadow: 0 4px 16px rgba(88, 166, 255, 0.4);
    transform: translateY(-1px);
}

.stButton > button:active {
    transform: translateY(0);
}

.stSelectbox, .stMultiSelect {
    border-radius: var(--radius-sm);
}

.stSlider [data-baseweb="thumb"] {
    background: var(--accent-blue);
}

/* ── Scrollbar ─────────────────────────────────────────────────────── */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}

::-webkit-scrollbar-track {
    background: var(--bg-primary);
}

::-webkit-scrollbar-thumb {
    background: var(--border-color);
    border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
    background: var(--text-muted);
}

/* ── Expander ──────────────────────────────────────────────────────── */
.streamlit-expanderHeader {
    background: var(--bg-card) !important;
    border-radius: var(--radius-sm) !important;
    border: 1px solid var(--border-color) !important;
    color: var(--text-primary) !important;
    font-weight: 600 !important;
}

/* ── Divider ───────────────────────────────────────────────────────── */
hr {
    border-color: var(--border-color) !important;
    opacity: 0.5;
}

/* ── Footer ────────────────────────────────────────────────────────── */
.adfusion-footer {
    text-align: center;
    color: var(--text-muted);
    font-size: 12px;
    padding: 20px 0;
    margin-top: 40px;
    border-top: 1px solid var(--border-color);
}
</style>
"""

COMPACT_LAYOUT_CSS = """
<style>
    .block-container {
        padding-top: 2rem !important;
        padding-bottom: 2rem !important;
    }
    .stDeployButton {
        display: none;
    }
</style>
"""
