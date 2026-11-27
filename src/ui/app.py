"""TasteAI Streamlit UI — dark theme matching Stitch Epicurean Intelligence."""

from __future__ import annotations

import html
import os
from typing import Any, Dict, List, Optional

import httpx
import streamlit as st

DEFAULT_API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
REQUEST_TIMEOUT = float(os.getenv("UI_REQUEST_TIMEOUT", "60"))

CUISINE_OPTIONS = [
    "Italian",
    "North Indian",
    "Chinese",
    "South Indian",
    "Continental",
    "Cafe",
    "Mediterranean",
    "Mexican",
    "Thai",
    "Japanese",
]

BUDGET_LABELS = {
    "low": "Modest (< ₹600)",
    "medium": "Balanced (₹600–1,500)",
    "high": "Fine Dining (₹1,500+)",
}

BUDGET_SYMBOLS = {"low": "₹", "medium": "₹₹", "high": "₹₹₹"}

st.set_page_config(
    page_title="TasteAI — Restaurant Recommender",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,600;0,700;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

  :root {
    --bg: #0B0D10;
    --surface: #111317;
    --surface-1: #12151A;
    --surface-2: #1A1F27;
    --surface-3: #232934;
    --surface-high: #282a2d;
    --surface-highest: #333538;
    --border: #2A303A;
    --primary: #E23744;
    --primary-bright: #ff535a;
    --primary-soft: #ffb3b1;
    --secondary: #F5A623;
    --secondary-bright: #ffb955;
    --tertiary: #71d7cf;
    --text: #F5F5F5;
    --text-secondary: #A8B0BC;
    --text-muted: #6B7380;
    --on-surface: #e2e2e6;
    --on-variant: #e4bebc;
  }

  html, body, .stApp {
    background: var(--bg) !important;
    color: var(--on-surface) !important;
    font-family: "Plus Jakarta Sans", sans-serif !important;
  }

  .stApp {
    background:
      radial-gradient(ellipse 50% 40% at 50% -5%, rgba(255, 83, 90, 0.08) 0%, transparent 55%),
      radial-gradient(ellipse 30% 25% at 85% 20%, rgba(245, 166, 35, 0.04) 0%, transparent 50%),
      var(--bg) !important;
  }

  .block-container {
    max-width: 1100px !important;
    padding-top: 1.25rem !important;
    padding-bottom: 3rem !important;
  }

  /* Hide Streamlit chrome */
  div[data-testid="stSidebar"], #MainMenu, footer, header[data-testid="stHeader"] {
    display: none !important;
  }
  .stDeployButton { display: none !important; }

  /* ---- App chrome ---- */
  .taste-nav {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.85rem 0 1.25rem 0;
    margin-bottom: 0.5rem;
    border-bottom: 1px solid var(--surface-highest);
  }
  .taste-brand {
    display: flex;
    align-items: center;
    gap: 0.65rem;
  }
  .taste-logo {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background: linear-gradient(135deg, var(--primary-bright), #92001c);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.85rem;
    font-weight: 700;
    color: #fff;
  }
  .taste-name {
    font-family: "Plus Jakarta Sans", sans-serif;
    font-size: 1.125rem;
    font-weight: 600;
    color: var(--text) !important;
    letter-spacing: -0.01em;
  }
  .taste-beta {
    font-size: 0.625rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--on-variant) !important;
    background: var(--surface-2);
    border: 1px solid var(--surface-highest);
    border-radius: 999px;
    padding: 0.15rem 0.5rem;
  }
  .taste-loc {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.75rem;
    font-weight: 600;
    color: var(--text) !important;
    background: var(--surface-2);
    border: 1px solid var(--surface-highest);
    border-radius: 999px;
    padding: 0.35rem 0.75rem;
  }
  .taste-loc span.dot { color: var(--secondary); }

  /* ---- Hero ---- */
  .taste-hero {
    text-align: center;
    max-width: 640px;
    margin: 1.5rem auto 2rem auto;
  }
  .taste-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.625rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--primary-soft) !important;
    background: var(--surface-high);
    border: 1px solid var(--surface-highest);
    border-radius: 999px;
    padding: 0.3rem 0.75rem;
    margin-bottom: 1rem;
  }
  .taste-hero h1 {
    font-family: "Playfair Display", serif !important;
    font-size: clamp(1.75rem, 4vw, 2.35rem);
    font-weight: 600;
    line-height: 1.2;
    letter-spacing: -0.01em;
    color: var(--text) !important;
    margin: 0 0 0.75rem 0;
  }
  .taste-hero h1 em {
    font-style: italic;
    color: var(--primary-soft) !important;
    font-weight: 600;
  }
  .taste-hero p {
    font-size: 0.9rem;
    line-height: 1.55;
    color: var(--on-variant) !important;
    margin: 0;
  }

  /* ---- Section labels ---- */
  .section-kicker {
    font-size: 0.625rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--text-muted) !important;
    margin: 1.5rem 0 0.5rem 0;
  }
  .section-title {
    font-family: "Playfair Display", serif !important;
    font-size: 1.75rem;
    font-weight: 600;
    color: var(--text) !important;
    margin: 0 0 0.35rem 0;
    letter-spacing: -0.01em;
  }
  .section-sub {
    font-size: 0.875rem;
    color: var(--text-secondary) !important;
    margin: 0 0 1.25rem 0;
  }

  /* ---- Form panel (wraps Streamlit form block) ---- */
  div[data-testid="stForm"] {
    background: var(--surface-1) !important;
    border: 1px solid var(--surface-high) !important;
    border-radius: 16px !important;
    padding: 1.5rem 1.5rem 1.25rem 1.5rem !important;
    position: relative;
    margin: 0.5rem 0 1.75rem 0 !important;
  }
  div[data-testid="stForm"]::before {
    content: "";
    position: absolute;
    top: 0; left: 12%; right: 12%;
    height: 2px;
    background: linear-gradient(90deg, transparent, rgba(255,83,90,0.45), transparent);
    border-radius: 2px;
  }

  /* Widget labels */
  [data-testid="stWidgetLabel"] p,
  [data-testid="stWidgetLabel"] label,
  label[data-testid="stWidgetLabel"],
  .stTextInput label, .stSelectbox label, .stSlider label,
  .stMultiSelect label, .stTextArea label, .stRadio label {
    color: var(--text) !important;
    opacity: 1 !important;
    font-weight: 600 !important;
    font-size: 0.75rem !important;
    letter-spacing: 0.02em !important;
  }

  /* Inputs */
  .stTextInput input, .stTextArea textarea,
  .stSelectbox [data-baseweb="select"] > div,
  .stMultiSelect [data-baseweb="select"] > div {
    background-color: var(--surface-3) !important;
    color: var(--text) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
  }
  .stTextInput input:focus, .stTextArea textarea:focus {
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 2px rgba(226, 55, 68, 0.15) !important;
  }
  .stTextInput input::placeholder, .stTextArea textarea::placeholder {
    color: var(--text-muted) !important;
  }

  /* Multiselect chips */
  .stMultiSelect [data-baseweb="tag"] {
    background-color: var(--primary-bright) !important;
    border-radius: 8px !important;
  }
  .stMultiSelect [data-baseweb="tag"] span {
    color: #5b000e !important;
    font-weight: 600 !important;
  }

  /* Radio / budget segmented look */
  div[role="radiogroup"] {
    background: #0c0e11 !important;
    border-radius: 12px !important;
    padding: 4px !important;
    gap: 4px !important;
  }
  div[role="radiogroup"] label {
    background: transparent !important;
    border-radius: 8px !important;
    padding: 0.65rem 0.85rem !important;
    border: 1px solid transparent !important;
  }
  div[role="radiogroup"] label[data-checked="true"],
  div[role="radiogroup"] label:has(input:checked) {
    background: var(--surface-high) !important;
    border-color: rgba(255, 179, 177, 0.35) !important;
  }
  div[role="radiogroup"] p {
    color: var(--text-secondary) !important;
    font-size: 0.8rem !important;
    font-weight: 600 !important;
  }

  /* Slider */
  .stSlider [data-baseweb="slider"] div[role="slider"] {
    background-color: var(--text) !important;
    border: 3px solid var(--primary) !important;
  }
  .stSlider [data-testid="stThumbValue"] {
    color: var(--secondary) !important;
    font-weight: 700 !important;
  }

  /* Primary buttons */
  div[data-testid="stFormSubmitButton"] button,
  .stFormSubmitButton > button,
  button[kind="primaryFormSubmit"],
  button[kind="primary"],
  .stButton > button[kind="primary"] {
    background-color: var(--primary-bright) !important;
    background-image: none !important;
    color: #5b000e !important;
    border: 1px solid var(--primary-bright) !important;
    border-radius: 12px !important;
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    padding: 0.65rem 1.25rem !important;
    box-shadow: 0 8px 24px -4px rgba(255, 83, 90, 0.25) !important;
  }
  div[data-testid="stFormSubmitButton"] button *,
  button[kind="primaryFormSubmit"] *,
  button[kind="primary"] * {
    color: #5b000e !important;
    fill: #5b000e !important;
  }
  div[data-testid="stFormSubmitButton"] button:hover,
  button[kind="primary"]:hover {
    opacity: 0.95 !important;
    border-color: var(--primary-bright) !important;
  }

  /* Secondary / ghost buttons */
  .stButton > button[kind="secondary"] {
    background: transparent !important;
    color: var(--text-secondary) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
  }
  .stButton > button[kind="secondary"]:hover {
    color: var(--text) !important;
    background: var(--surface-2) !important;
  }

  /* Help / caption */
  .stCaption, [data-testid="stCaptionContainer"] {
    color: var(--text-muted) !important;
  }
  [data-testid="stTooltipIcon"] { color: var(--text-muted) !important; }

  /* ---- Results ---- */
  .filter-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    align-items: center;
    padding: 0.85rem 0;
    margin: 0.5rem 0 1rem 0;
    border-bottom: 1px solid var(--surface-highest);
  }
  .filter-chip {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    background: var(--surface-high);
    color: var(--text) !important;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 0.4rem 0.75rem;
    border-radius: 8px;
    border: 1px solid var(--border);
  }
  .filter-chip .accent { color: var(--secondary); }

  .ai-banner {
    background: linear-gradient(135deg, #1A1F27 0%, #12151A 100%);
    border-left: 3px solid var(--primary);
    border-radius: 12px;
    padding: 1.15rem 1.35rem;
    margin: 0 0 1.5rem 0;
  }
  .ai-banner-label {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--primary-soft) !important;
    margin-bottom: 0.55rem;
  }
  .ai-banner-body {
    font-size: 0.95rem;
    line-height: 1.55;
    color: var(--text) !important;
  }
  .ai-banner-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 1rem;
    margin-top: 0.75rem;
    font-size: 0.75rem;
    color: var(--text-secondary) !important;
  }

  .rec-card {
    background: var(--surface-1);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 1.25rem 1.35rem;
    margin-bottom: 1rem;
    transition: border-color 0.2s ease;
  }
  .rec-card:hover { border-color: var(--surface-bright, #37393d); }
  .rec-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 1rem;
    margin-bottom: 0.65rem;
  }
  .rec-rank {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: rgba(11, 13, 16, 0.9);
    border: 1px solid var(--border);
    color: var(--primary-soft) !important;
    font-size: 0.625rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 0.3rem 0.65rem;
    border-radius: 8px;
    margin-bottom: 0.5rem;
  }
  .rec-rank .pulse {
    width: 8px; height: 8px;
    border-radius: 50%;
    background: var(--primary-bright);
  }
  .rec-name {
    font-family: "Plus Jakarta Sans", sans-serif !important;
    font-size: 1.25rem;
    font-weight: 700;
    color: var(--text) !important;
    margin: 0 0 0.25rem 0;
    letter-spacing: -0.01em;
  }
  .rec-meta {
    font-size: 0.85rem;
    color: var(--text-secondary) !important;
    margin-bottom: 0.65rem;
  }
  .rec-rating {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    background: rgba(245, 166, 35, 0.12);
    color: var(--secondary) !important;
    border: 1px solid rgba(245, 166, 35, 0.25);
    font-weight: 700;
    font-size: 0.95rem;
    padding: 0.35rem 0.65rem;
    border-radius: 8px;
    white-space: nowrap;
  }
  .rec-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-bottom: 0.85rem;
  }
  .rec-tag {
    background: var(--surface-high);
    color: var(--text) !important;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 0.3rem 0.6rem;
    border-radius: 6px;
  }
  .rec-explain {
    background: var(--surface-2);
    border-radius: 12px;
    padding: 0.9rem 1rem;
  }
  .rec-explain-label {
    font-size: 0.625rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--primary-soft) !important;
    margin-bottom: 0.35rem;
  }
  .rec-explain-body {
    font-size: 0.9rem;
    line-height: 1.5;
    font-style: italic;
    color: var(--text) !important;
  }

  .empty-box, .error-box, .hint-box {
    border-radius: 12px;
    padding: 1.25rem 1.35rem;
    margin: 0.75rem 0;
  }
  .empty-box {
    background: var(--surface-1);
    border: 1px solid var(--border);
    text-align: center;
  }
  .empty-box h3 {
    font-family: "Plus Jakarta Sans", sans-serif;
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--text) !important;
    margin: 0.5rem 0;
  }
  .empty-box p, .hint-box {
    color: var(--text-secondary) !important;
    font-size: 0.9rem;
  }
  .error-box {
    background: rgba(226, 55, 68, 0.1);
    border: 1px solid rgba(226, 55, 68, 0.35);
    color: var(--primary-soft) !important;
  }
  .hint-box {
    background: rgba(245, 166, 35, 0.08);
    border: 1px solid rgba(245, 166, 35, 0.25);
  }

  .footer-bar {
    margin-top: 3rem;
    padding-top: 1.5rem;
    border-top: 1px solid var(--surface-highest);
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 0.75rem;
    font-size: 0.7rem;
    color: var(--text-muted) !important;
  }
  .footer-bar strong {
    color: var(--text-secondary) !important;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }
  .footer-live {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
  }
  .footer-live::before {
    content: "";
    width: 6px; height: 6px;
    border-radius: 50%;
    background: var(--tertiary);
  }

  /* Streamlit metric / spinner tweaks */
  .stSpinner > div { border-top-color: var(--primary-bright) !important; }
  div[data-testid="stMarkdownContainer"] p { color: inherit; }
</style>
""",
    unsafe_allow_html=True,
)


def esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def fetch_recommendations(payload: Dict[str, Any]) -> Dict[str, Any]:
    with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
        response = client.post(f"{DEFAULT_API_BASE}/recommend", json=payload)
        if response.status_code >= 400:
            detail = response.text
            try:
                detail = response.json().get("detail", detail)
            except Exception:
                pass
            raise RuntimeError(f"API {response.status_code}: {detail}")
        return response.json()


def format_cost(value: Any) -> str:
    if value is None:
        return "—"
    try:
        return f"₹{int(float(value)):,} for two"
    except (TypeError, ValueError):
        return str(value)


def format_rating(value: Any) -> str:
    if value is None:
        return "—"
    try:
        return f"{float(value):.1f}"
    except (TypeError, ValueError):
        return str(value)


def budget_display(band: Any) -> str:
    key = str(band or "").strip().lower()
    return BUDGET_LABELS.get(key, esc(band) if band else "—")


def render_nav(location_hint: str = "Bangalore") -> None:
    loc = esc(location_hint.split("—")[0].strip() or "Bangalore")
    st.markdown(
        f"""
<div class="taste-nav">
  <div class="taste-brand">
    <div class="taste-logo">T</div>
    <span class="taste-name">TasteAI</span>
    <span class="taste-beta">Beta</span>
  </div>
  <div class="taste-loc"><span class="dot">◎</span> {loc}</div>
</div>
""",
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    st.markdown(
        """
<div class="taste-hero">
  <div class="taste-eyebrow">✦ Contextual Sensory Matching</div>
  <h1>Find dining <em>tailored to your taste</em>, curated by AI</h1>
  <p>Enter your city, cravings, and vibe. Our LLM ranks verified local spots and explains every recommendation.</p>
</div>
""",
        unsafe_allow_html=True,
    )


def render_recommendation(item: Dict[str, Any]) -> None:
    cuisine = item.get("cuisine") or []
    if isinstance(cuisine, list):
        tags = [str(c) for c in cuisine if c]
    else:
        tags = [str(cuisine)] if cuisine else []

    name = esc(item.get("name") or "Unknown")
    rank = esc(item.get("rank", "—"))
    location = esc(item.get("location") or "—")
    budget = esc(item.get("budget_band") or "—")
    explanation = esc(item.get("explanation") or "No explanation provided.")
    rating = format_rating(item.get("rating"))
    cost = format_cost(item.get("estimated_cost"))

    tags_html = "".join(f'<span class="rec-tag">{esc(t)}</span>' for t in tags[:6])
    if not tags_html:
        tags_html = '<span class="rec-tag">Restaurant</span>'

    rank_label = f"#{rank} Top Pick" if str(rank) == "1" else f"#{rank} Match"

    st.markdown(
        f"""
<div class="rec-card">
  <div class="rec-rank"><span class="pulse"></span>{rank_label}</div>
  <div class="rec-top">
    <div>
      <div class="rec-name">{name}</div>
      <div class="rec-meta">{cost} · {budget.title()} budget · {location}</div>
    </div>
    <div class="rec-rating">★ {rating}</div>
  </div>
  <div class="rec-tags">{tags_html}</div>
  <div class="rec-explain">
    <div class="rec-explain-label">Why this fits your query</div>
    <div class="rec-explain-body">“{explanation}”</div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )


def render_filter_bar(prefs: Dict[str, Any], match_count: int) -> None:
    loc = esc(prefs.get("location", "—"))
    budget = prefs.get("budget", "medium")
    cuisine = esc(prefs.get("cuisine", "—"))
    rating = prefs.get("min_rating", 4.0)
    extra = prefs.get("additional_preferences") or ""
    symbol = BUDGET_SYMBOLS.get(str(budget), "₹₹")
    budget_label = BUDGET_LABELS.get(str(budget), str(budget))

    extra_chip = ""
    if extra.strip():
        short = esc(extra.strip()[:48] + ("…" if len(extra.strip()) > 48 else ""))
        extra_chip = f'<span class="filter-chip">Vibe: “{short}”</span>'

    st.markdown(
        f"""
<div class="filter-bar">
  <span class="filter-chip"><span class="accent">◎</span> {loc}</span>
  <span class="filter-chip"><span class="accent">{symbol}</span> {esc(budget_label)}</span>
  <span class="filter-chip">{cuisine}</span>
  <span class="filter-chip"><span class="accent">★</span> {rating:.1f}+ Verified</span>
  {extra_chip}
  <span class="filter-chip">{match_count} matching</span>
</div>
""",
        unsafe_allow_html=True,
    )


def render_ai_banner(summary: str, location: str, meta: Dict[str, Any]) -> None:
    body = esc(summary) if summary else (
        "Ranking filtered candidates with culinary fit, budget alignment, and your soft preferences."
    )
    considered = meta.get("candidates_considered", 0)
    source = esc(meta.get("source", "llm"))
    loc = esc(location)
    st.markdown(
        f"""
<div class="ai-banner">
  <div class="ai-banner-label">✦ AI Synthesis for {loc}</div>
  <div class="ai-banner-body">{body}</div>
  <div class="ai-banner-meta">
    <span>Candidates considered: {considered}</span>
    <span>Source: {source}</span>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )


def render_footer(meta: Optional[Dict[str, Any]] = None) -> None:
    latency = ""
    if meta and isinstance(meta.get("latency_ms"), (int, float)):
        latency = f" · {meta['latency_ms']:.0f} ms"
    st.markdown(
        f"""
<div class="footer-bar">
  <div><strong>TasteAI</strong> Gastronomic Intelligence</div>
  <div class="footer-live">Powered by contextual LLM restaurant ranking{latency}</div>
</div>
""",
        unsafe_allow_html=True,
    )


# ---- Session defaults ----
if "last_prefs" not in st.session_state:
    st.session_state["last_prefs"] = None

render_nav()
render_hero()

with st.form("preferences"):
    location = st.text_input(
        "Dining district & neighborhood",
        value="Bangalore",
        placeholder="e.g. Indiranagar, Koramangala, Bangalore",
        help="City or locality used for hard filtering",
    )

    budget = st.radio(
        "Target spend",
        options=["low", "medium", "high"],
        index=1,
        format_func=lambda v: f"{BUDGET_SYMBOLS[v]}  {BUDGET_LABELS[v]}",
        horizontal=True,
        help="Approximate spend level for two people",
    )

    cuisines = st.multiselect(
        "Cuisine & culinary profile",
        options=CUISINE_OPTIONS,
        default=["Italian", "North Indian"],
        help="Select one or more cuisines",
    )

    min_rating = st.slider(
        "Critical consensus floor",
        min_value=3.0,
        max_value=5.0,
        value=4.0,
        step=0.1,
        help="Only show restaurants at or above this rating",
    )

    col_a, col_b = st.columns(2)
    with col_a:
        additional = st.text_area(
            "Atmospheric & dining nuances",
            value="family-friendly, good for groups, not too loud",
            placeholder="e.g. quiet, outdoor seating, craft beer",
            max_chars=200,
            height=100,
            help="Soft preferences used for ranking (not hard filters)",
        )
    with col_b:
        limit = st.slider(
            "Number of results",
            min_value=1,
            max_value=10,
            value=5,
            help="How many ranked recommendations to return",
        )
        st.caption("Filters out noisy anomalies · Soft prefs guide LLM ranking")

    submitted = st.form_submit_button("Get recommendations →", use_container_width=True)

if submitted:
    cuisine_str = ", ".join(cuisines).strip()
    if not location.strip() or not cuisine_str:
        st.markdown(
            '<div class="error-box">Location and at least one cuisine are required.</div>',
            unsafe_allow_html=True,
        )
    else:
        payload = {
            "location": location.strip(),
            "budget": budget,
            "cuisine": cuisine_str,
            "min_rating": float(min_rating),
            "additional_preferences": additional.strip(),
            "limit": int(limit),
        }
        st.session_state["last_prefs"] = payload
        with st.spinner("Ranking with AI… matching culinary fit & preferences"):
            try:
                data = fetch_recommendations(payload)
                st.session_state["last_result"] = data
                st.session_state["last_error"] = None
            except Exception as exc:
                st.session_state["last_result"] = None
                st.session_state["last_error"] = str(exc)

if st.session_state.get("last_error"):
    st.markdown(
        f"""
<div class="error-box">
  <strong>Something went wrong</strong><br/>
  {esc(st.session_state["last_error"])}
</div>
""",
        unsafe_allow_html=True,
    )

result: Optional[Dict[str, Any]] = st.session_state.get("last_result")
prefs: Optional[Dict[str, Any]] = st.session_state.get("last_prefs")

if result is not None and prefs is not None:
    recommendations: List[Dict[str, Any]] = result.get("recommendations") or []
    hints: List[str] = result.get("hints") or []
    summary = result.get("summary") or ""
    meta = result.get("meta") or {}

    st.markdown(
        '<p class="section-kicker">Live neural query</p>'
        '<p class="section-title">Curated Recommendations</p>'
        '<p class="section-sub">Ranked by preference fit, rating, and AI explanation quality</p>',
        unsafe_allow_html=True,
    )

    render_filter_bar(prefs, len(recommendations) or meta.get("total_matched", 0))
    render_ai_banner(summary, prefs.get("location", ""), meta)

    if not recommendations:
        st.markdown(
            """
<div class="empty-box">
  <div style="font-size:1.75rem;margin-bottom:0.25rem;">⌕</div>
  <h3>No matches found</h3>
  <p>Try relaxing location, cuisine, budget, or minimum rating.</p>
</div>
""",
            unsafe_allow_html=True,
        )
        for hint in hints:
            st.markdown(f'<div class="hint-box">{esc(hint)}</div>', unsafe_allow_html=True)
    else:
        for item in recommendations:
            render_recommendation(item)

    render_footer(meta)
else:
    render_footer()
