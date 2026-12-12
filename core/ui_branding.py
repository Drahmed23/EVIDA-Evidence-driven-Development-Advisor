import os
import streamlit as st

EVIDA_LOGO_SVG = (
    '<svg width="42" height="42" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg" '
    'style="flex-shrink:0;">'
    '<circle cx="32" cy="32" r="30" fill="#23576C"/>'
    '<g stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round">'
    '<line x1="32" y1="32" x2="32" y2="14"/>'
    '<line x1="32" y1="32" x2="49" y2="25"/>'
    '<line x1="32" y1="32" x2="44" y2="47"/>'
    '<line x1="32" y1="32" x2="20" y2="47"/>'
    '<line x1="32" y1="32" x2="15" y2="25"/>'
    '</g>'
    '<circle cx="32" cy="32" r="6.5" fill="#FFFFFF"/>'
    '<circle cx="32" cy="14" r="4.5" fill="#FFFFFF"/>'
    '<circle cx="49" cy="25" r="4.5" fill="#FFFFFF"/>'
    '<circle cx="44" cy="47" r="4.5" fill="#FFFFFF"/>'
    '<circle cx="20" cy="47" r="4.5" fill="#FFFFFF"/>'
    '<circle cx="15" cy="25" r="4.5" fill="#FFFFFF"/>'
    '</svg>'
)

DISCLAIMER_TEXT = (
    "EVIDA is a research prototype that supports rather than replaces "
    "expert scientific and clinical judgement."
)


def _author_line() -> str:
    if os.getenv("ANONYMIZE_UI", "false").lower() == "true":
        return "Research prototype (anonymised for peer review)."
    return "Research prototype developed by Narimane Nekkab and Ahmed Dridi."


def inject_evida_styles() -> None:
    st.markdown(
        """<style>
.block-container {
    padding-top: 2.8rem !important;
    padding-bottom: 1.2rem !important;
    max-width: 96% !important;
}
.evida-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.75rem 1.25rem;
    padding: 0.65rem 1rem;
    margin-bottom: 0.85rem;
    border: 1px solid rgba(128, 155, 170, 0.30);
    border-radius: 10px;
    background: var(--secondary-background-color);
}
.evida-topbar-left {
    display: flex;
    align-items: center;
    gap: 0.75rem;
}
.evida-title {
    font-size: 1.25rem;
    font-weight: 700;
    color: #3A89A8;
    line-height: 1.15;
    margin: 0;
}
.evida-subtitle {
    font-size: 0.88rem;
    font-weight: 600;
    color: var(--text-color);
    margin: 0;
}
.evida-meta {
    text-align: right;
    font-size: 0.78rem;
    color: var(--text-color);
    opacity: 0.82;
    line-height: 1.38;
}
.evida-welcome {
    border: 1px solid rgba(128, 155, 170, 0.32);
    border-radius: 12px;
    padding: 1.5rem 1.65rem 1.25rem 1.65rem;
    background: var(--secondary-background-color);
    margin-bottom: 0.9rem;
}
.evida-welcome-h2 {
    font-size: 1.18rem;
    font-weight: 700;
    color: var(--text-color);
    margin: 1.1rem 0 0.45rem 0;
}
.evida-welcome-h3 {
    font-size: 1.0rem;
    font-weight: 700;
    color: var(--text-color);
    margin: 1.05rem 0 0.3rem 0;
}
.evida-welcome-p {
    font-size: 0.95rem;
    color: var(--text-color);
    opacity: 0.92;
    line-height: 1.55;
    margin: 0 0 0.55rem 0;
}
.evida-pillars {
    font-size: 0.85rem;
    color: var(--text-color);
    opacity: 0.72;
    margin-top: 1.0rem;
    padding-bottom: 0.75rem;
    border-bottom: 1px solid rgba(128, 155, 170, 0.25);
}
.evida-footer-note {
    font-size: 0.80rem;
    color: var(--text-color);
    opacity: 0.78;
    margin-top: 0.7rem;
    line-height: 1.48;
}
</style>""",
        unsafe_allow_html=True,
    )


def render_compact_header() -> None:
    html = (
        '<div class="evida-topbar">'
        '<div class="evida-topbar-left">'
        f"{EVIDA_LOGO_SVG}"
        "<div>"
        '<div class="evida-title">EVIDA</div>'
        '<div class="evida-subtitle">Evidence-driven Development Advisor</div>'
        "</div>"
        "</div>"
        '<div class="evida-meta">'
        f"<div>{_author_line()}</div>"
        f"<div><em>{DISCLAIMER_TEXT}</em></div>"
        "</div>"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_welcome_top() -> None:
    html = (
        '<div style="padding: 0.45rem 0.35rem 0.35rem 0.35rem;">'
        '<div class="evida-topbar-left">'
        f"{EVIDA_LOGO_SVG}"
        "<div>"
        '<div class="evida-title" style="font-size:1.55rem;">EVIDA</div>'
        '<div class="evida-subtitle" style="font-size:1.0rem;">Evidence-driven Development Advisor</div>'
        "</div>"
        "</div>"
        '<p class="evida-welcome-p" style="margin-top:0.85rem;">'
        "EVIDA helps you develop, evaluate and refine public health interventions "
        "by identifying evidence gaps, recommending research methods and guiding "
        "decision-making throughout the R&amp;D process."
        "</p>"
        '<hr style="border:none; border-top:1px solid rgba(128, 155, 170, 0.25); margin:0.9rem 0;"/>'
        '<div class="evida-welcome-h3" style="margin-top:0.2rem;">Start your consultation</div>'
        '<p class="evida-welcome-p" style="margin-bottom:0.65rem;">'
        "Describe the intervention you are developing or evaluating, the decision "
        "you are facing and any available evidence or constraints. You can start at "
        "any stage of development and update your project as new information becomes "
        "available."
        "</p>"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_welcome_footer() -> None:
    html = (
        '<div style="padding: 0.1rem 0.35rem 0.35rem 0.35rem;">'
        '<div class="evida-pillars">'
        "Expert-informed &nbsp;&middot;&nbsp; Evidence-driven &nbsp;&middot;&nbsp; Human-in-the-loop"
        "</div>"
        '<div class="evida-footer-note">'
        f"<strong>{_author_line()}</strong><br/>{DISCLAIMER_TEXT}"
        "</div>"
        "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)