import uuid
from datetime import datetime, timezone

import streamlit as st

from core.engine import invalidate_downstream, route_modules
from core.llm_client import GeminiAdvisorClient, run_consultation_turn
from core.schema import ProjectState
from core.state_store import DATA_DIR, export_roadmap_markdown, load_state
from core.ui_branding import (
    inject_evida_styles,
    render_compact_header,
    render_welcome_footer,
    render_welcome_top,
)

st.set_page_config(
    page_title="EVIDA — Evidence-driven Development Advisor",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="collapsed",
)
inject_evida_styles()

MODULE_LABELS = {
    "M1": "M1 • Decision & Context",
    "M2": "M2 • Needs Assessment",
    "M3": "M3 • Product Performance",
    "M4": "M4 • Use Cases",
    "M5": "M5 • Stakeholders",
    "M6": "M6 • Evidence Gaps",
    "M7": "M7 • Methods",
    "M8": "M8 • Impact & Optimisation",
    "M9": "M9 • Translation",
    "M10": "M10 • Evaluation",
}

INTERVENTION_TYPE_OPTIONS = [
    "Other / Not yet defined",
    "Drug or therapeutic",
    "Vaccine or biologic (e.g., monoclonal antibody)",
    "Diagnostic or screening tool",
    "Digital health or behavioural intervention",
    "Prevention or vector-control strategy",
    "Health service delivery or health system programme",
    "Public health policy or regulatory intervention",
]

STAGE_OPTIONS = [
    "unknown",
    "discovery",
    "preclinical_or_design",
    "clinical_or_pilot",
    "deployment_planning",
    "post_rollout",
]

STAGE_LABELS = {
    "unknown": "Not yet defined",
    "discovery": "Concept and needs assessment",
    "preclinical_or_design": "Early design and preclinical development",
    "clinical_or_pilot": "Clinical evaluation or pilot testing",
    "deployment_planning": "Implementation and deployment planning",
    "post_rollout": "Post-rollout evaluation and refinement",
}

DATA_READINESS_OPTIONS = ["unknown", "poor", "partial", "ready"]

DATA_READINESS_LABELS = {
    "unknown": "Not yet assessed",
    "poor": "Limited or early data",
    "partial": "Partial evidence available",
    "ready": "Substantial / decision-ready evidence",
}

GAP_STATUS_OPTIONS = ["open", "in_progress", "resolved", "deferred", "needs_review"]
ACTION_STATUS_OPTIONS = ["proposed", "approved", "completed", "deferred", "needs_review"]

TB_EXAMPLE_TEXT = (
    "We are developing a novel diagnostic tool for tuberculosis screening. "
    "Preliminary clinical evaluation suggests that its sensitivity is below the "
    "desired performance threshold. We have limited funding and would like to "
    "identify priority research activities, appropriate study designs and the "
    "evidence needed to inform further product development and funding applications."
)

SUMMARY_TRIGGER_TEXT = (
    "Summarize everything we have established so far and conclude this consultation."
)
SUMMARY_PHRASES = (
    "summarize everything",
    "full summary",
    "final summary",
    "executive summary",
    "wrap up",
    "conclude this consultation",
    "conclude the consultation",
)


# ---------- Session-Only Project & Chat Storage (No Server Disk Writes) ----------

def _ensure_session_stores() -> None:
    if "session_projects" not in st.session_state:
        st.session_state.session_projects = {}
    if "session_chats" not in st.session_state:
        st.session_state.session_chats = {}


def _create_blank_state(project_id: str) -> ProjectState:
    """Create a clean in-memory ProjectState without reading or writing disk."""
    try:
        new_state = ProjectState.model_validate({"project": {"id": project_id}})
    except Exception:
        temp_id = f"__tmp_{uuid.uuid4().hex}"
        new_state = load_state(temp_id)
        new_state.project.id = project_id
        tmp_file = DATA_DIR / f"{temp_id}.json"
        if tmp_file.exists():
            tmp_file.unlink(missing_ok=True)
    if not new_state.session.active_modules:
        new_state.session.active_modules = route_modules(new_state)
    return new_state


def save_session_state(state: ProjectState, summary: str) -> None:
    """Update revision/audit history and store strictly in this browser session."""
    _ensure_session_stores()
    now_iso = datetime.now(timezone.utc).isoformat()
    state.session.revision += 1
    state.session.updated_at = now_iso
    state.history.append(
        {
            "revision": state.session.revision,
            "timestamp": now_iso,
            "event": "state_saved",
            "summary": summary,
        }
    )
    st.session_state.session_projects[state.project.id] = state


def load_chat_history(project_id: str) -> list[dict]:
    _ensure_session_stores()
    return list(st.session_state.session_chats.get(project_id, []))


def save_chat_history(project_id: str, messages: list[dict]) -> None:
    _ensure_session_stores()
    st.session_state.session_chats[project_id] = list(messages)


def list_projects() -> list[str]:
    _ensure_session_stores()
    return list(st.session_state.session_projects.keys())


def _new_blank_project_id() -> str:
    return f"consultation_{uuid.uuid4().hex[:6]}"


def _reset_status_widget_keys() -> None:
    """Clear cached selectbox keys so backend invalidations persist across reruns."""
    for key in list(st.session_state.keys()):
        if key.startswith(("gap_status_", "act_status_")):
            del st.session_state[key]


def _is_summary_request(text: str, button_clicked: bool = False) -> bool:
    if button_clicked:
        return True
    lowered = text.lower()
    return any(phrase in lowered for phrase in SUMMARY_PHRASES)


def _toggle_example() -> None:
    st.session_state.show_tb_example = not st.session_state.get("show_tb_example", False)


def _use_tb_example() -> None:
    st.session_state.welcome_prompt_input = TB_EXAMPLE_TEXT
    st.session_state.show_tb_example = True


@st.cache_resource
def get_client() -> GeminiAdvisorClient:
    return GeminiAdvisorClient()


def switch_project(project_id: str) -> None:
    _ensure_session_stores()
    if project_id not in st.session_state.session_projects:
        st.session_state.session_projects[project_id] = _create_blank_state(project_id)
    if project_id not in st.session_state.session_chats:
        st.session_state.session_chats[project_id] = []

    st.session_state.project_id = project_id
    st.session_state.state = st.session_state.session_projects[project_id]
    st.session_state.messages = load_chat_history(project_id)
    st.session_state.pop("welcome_prompt_input", None)
    st.session_state.show_tb_example = False
    _reset_status_widget_keys()


# ---------- Initialize Session State (Fresh Blank Workspace Per Visit) ----------

_ensure_session_stores()

if "project_id" not in st.session_state:
    switch_project(_new_blank_project_id())

if "show_tb_example" not in st.session_state:
    st.session_state.show_tb_example = False

state: ProjectState = st.session_state.state


# ---------- Sidebar: Project Management, Progress & Export ----------

with st.sidebar:
    st.title("EVIDA")
    st.caption("Evidence-driven Development Advisor • Human-in-the-loop")

    st.subheader("Project Workspace")
    st.caption(
        "Session-only workspace: projects stay active while this tab is open "
        "and clear automatically when closed. Export below to keep a copy."
    )
    existing_projects = list_projects()
    if st.session_state.project_id not in existing_projects:
        existing_projects.insert(0, st.session_state.project_id)

    selected_id = st.selectbox(
        "Session projects",
        options=existing_projects,
        index=existing_projects.index(st.session_state.project_id),
    )
    if selected_id != st.session_state.project_id:
        switch_project(selected_id)
        st.rerun()

    with st.form("new_project_form", clear_on_submit=True):
        new_id = st.text_input("Create new project ID", placeholder="e.g., tb_diagnostic_eval")
        if st.form_submit_button("Start New Project", use_container_width=True):
            clean_id = "".join(c if c.isalnum() or c in "_-" else "_" for c in new_id.strip())
            if clean_id:
                switch_project(clean_id)
                save_session_state(st.session_state.state, "Created new project")
                st.rerun()

    st.divider()
    st.subheader("Consultation progress")
    st.write(f"**Revision:** `v{state.session.revision}`")
    st.write(f"**Model:** `{state.session.model_version}`")
    st.write("**Active research areas:**")
    for mod in state.session.active_modules:
        st.markdown(f"- `{MODULE_LABELS.get(mod, mod)}`")

    st.divider()
    st.subheader("Export Consultation Record")
    roadmap_md = export_roadmap_markdown(state)
    st.download_button(
        label="Download Roadmap (.md)",
        data=roadmap_md,
        file_name=f"{state.project.id}_roadmap.md",
        mime="text/markdown",
        use_container_width=True,
    )
    st.download_button(
        label="Download Full State (.json)",
        data=state.model_dump_json(indent=2),
        file_name=f"{state.project.id}_state.json",
        mime="application/json",
        use_container_width=True,
    )


# ---------- Compact Header (Shown Once Consultation Starts) ----------

if st.session_state.messages:
    render_compact_header()


# ---------- Main Two-Column Layout ----------

chat_col, roadmap_col = st.columns([1.55, 1.0], gap="medium")


# ========== LEFT PANEL: CONSULTATION ==========

with chat_col:
    user_input = None
    conclude_clicked = False

    if not st.session_state.messages:
        with st.container(border=True):
            render_welcome_top()
            st.info(
                "An intervention may be a drug, vaccine, diagnostic tool, digital health "
                "solution, prevention strategy, health programme or policy."
            )

            prompt_text = st.text_area(
                "Consultation description",
                key="welcome_prompt_input",
                placeholder=(
                    "Describe your intervention, research objectives, available evidence "
                    "or current challenges..."
                ),
                height=130,
                label_visibility="collapsed",
            )

            btn_left, btn_right = st.columns([1.0, 1.0], gap="small")
            with btn_left:
                toggle_label = (
                    "Hide example" if st.session_state.show_tb_example else "View an example"
                )
                st.button(
                    toggle_label,
                    key="btn_toggle_example",
                    use_container_width=True,
                    on_click=_toggle_example,
                )
            with btn_right:
                start_clicked = st.button(
                    "Start consultation",
                    key="btn_start_consultation",
                    type="primary",
                    use_container_width=True,
                )

            if st.session_state.show_tb_example:
                with st.container(border=True):
                    st.markdown("**Example consultation**")
                    st.markdown(f"*{TB_EXAMPLE_TEXT}*")
                    ex_left, ex_right = st.columns([1.4, 1.0], vertical_alignment="center")
                    with ex_left:
                        st.caption(
                            "Click **Use example** to load this text into the box above, "
                            "or copy it directly below."
                        )
                    with ex_right:
                        st.button(
                            "Use example",
                            key="btn_use_example",
                            use_container_width=True,
                            on_click=_use_tb_example,
                        )
                    st.code(TB_EXAMPLE_TEXT, language=None)

            st.caption(
                "You do not need to have all the information available to get started. "
                "EVIDA will guide you through relevant questions as your consultation progresses."
            )
            render_welcome_footer()

            if start_clicked:
                if prompt_text.strip():
                    user_input = prompt_text.strip()
                else:
                    st.warning("Please describe your intervention or load the example to begin.")
    else:
        hdr_left, hdr_right = st.columns([2.2, 1.0], vertical_alignment="center")
        with hdr_left:
            st.caption(f"Active project: `{state.project.id}`")
        with hdr_right:
            conclude_clicked = st.button(
                "Summarize & Conclude",
                key="btn_summarize_conclude",
                use_container_width=True,
                help="Synthesize the full project state and wrap up without further clarifying questions.",
            )

        chat_container = st.container(height=580, border=True)
        with chat_container:
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]):
                    if msg.get("is_conclusion"):
                        st.markdown("**Consultation Summary & Conclusion**")
                    st.markdown(msg["content"])
                    if msg.get("flagged_ids"):
                        st.warning(
                            "Flagged for review due to updated evidence/assumptions: "
                            + ", ".join(f"`{fid}`" for fid in msg["flagged_ids"])
                        )
                    if msg.get("warnings"):
                        for w in msg["warnings"]:
                            st.warning(f"**Important considerations:** {w}")
                    if msg.get("questions"):
                        st.markdown("**Next clarifying questions:**")
                        for q in msg["questions"]:
                            st.markdown(f"- {q}")

        with st.form("update_consultation_form", clear_on_submit=True):
            followup_text = st.text_area(
                "Continue your consultation",
                placeholder=(
                    "Share updates, new evidence, or constraints—or type "
                    "'summarize everything' to conclude..."
                ),
                height=90,
                label_visibility="collapsed",
            )
            update_submitted = st.form_submit_button(
                "Update consultation",
                type="primary",
                use_container_width=True,
            )

        if conclude_clicked:
            user_input = SUMMARY_TRIGGER_TEXT
        elif update_submitted and followup_text.strip():
            user_input = followup_text.strip()

    if user_input:
        summary_mode = _is_summary_request(user_input, button_clicked=conclude_clicked)
        st.session_state.messages.append({"role": "user", "content": user_input})
        try:
            client = get_client()
            spinner_label = (
                "Synthesizing complete project summary and conclusion..."
                if summary_mode
                else "Reviewing updates, selecting research areas, and preparing guidance..."
            )
            with st.spinner(spinner_label):
                updated_state, advice, flagged_ids = run_consultation_turn(
                    state=state,
                    user_message=user_input,
                    client=client,
                )

            questions_out = [] if summary_mode else list(advice.questions)
            if summary_mode:
                updated_state.session.pending_questions = []

            log_label = (
                "Consultation summary & conclusion"
                if summary_mode
                else f"Consultation turn: {user_input[:60]}"
            )
            save_session_state(updated_state, log_label)
            st.session_state.state = updated_state
            st.session_state.show_tb_example = False
            _reset_status_widget_keys()
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": advice.summary,
                    "questions": questions_out,
                    "warnings": advice.warnings,
                    "flagged_ids": flagged_ids,
                    "source_ids": advice.source_ids,
                    "is_conclusion": summary_mode,
                }
            )
            save_chat_history(updated_state.project.id, st.session_state.messages)
            st.rerun()
        except Exception as exc:
            # Remove unsaved user message on failure so state stays untouched
            st.session_state.messages.pop()
            st.error(f"Turn failed without changing project state: {exc}")


# ========== RIGHT PANEL: LIVE EDITABLE ROADMAP ==========

with roadmap_col:
    st.subheader("Live R&D Roadmap & Project Memory")

    tab_ctx, tab_ev, tab_gaps, tab_dec, tab_hist = st.tabs(
        [
            "Context",
            f"Evidence & Assumptions ({len(state.evidence) + len(state.assumptions)})",
            f"Gaps & Actions ({len(state.gaps) + len(state.actions)})",
            f"Decisions ({len(state.decisions)})",
            "History",
        ]
    )

    # --- Tab 1: Editable Project Context ---
    with tab_ctx:
        st.caption("Your research objectives, target population, setting and constraints.")
        p = state.project

        # Preserve any custom LLM-extracted intervention description cleanly
        intervention_options = list(INTERVENTION_TYPE_OPTIONS)
        current_intervention = (p.intervention_type or "").strip()
        if current_intervention and current_intervention not in intervention_options:
            intervention_options.insert(1, current_intervention)
            default_intervention_idx = 1
        elif current_intervention in intervention_options:
            default_intervention_idx = intervention_options.index(current_intervention)
        else:
            default_intervention_idx = 0

        with st.form("edit_context_form"):
            obj = st.text_area(
                "Decision objective (optional)",
                value=p.objective or "",
                placeholder="What decision are you trying to inform?",
                height=70,
            )

            intervention_choice = st.selectbox(
                "Intervention type (optional)",
                options=intervention_options,
                index=default_intervention_idx,
                help="What product, strategy or programme are you developing or evaluating?",
            )
            st.caption("What product, strategy or programme are you developing or evaluating?")

            c1, c2 = st.columns(2)
            with c1:
                stage = st.selectbox(
                    "Stage of development (optional)",
                    options=STAGE_OPTIONS,
                    index=STAGE_OPTIONS.index(p.stage) if p.stage in STAGE_OPTIONS else 0,
                    format_func=lambda x: STAGE_LABELS.get(x, x),
                    help="Where are you currently in the intervention development process?",
                )
                st.caption("Where are you currently in the intervention development process?")

                population = st.text_input(
                    "Target population (optional)",
                    value=p.population or "",
                    placeholder="e.g., adults aged 55+, infants",
                )
                setting = st.text_input(
                    "Setting / geography (optional)",
                    value=p.setting or "",
                    placeholder="e.g., primary care clinics, rural districts",
                )

            with c2:
                data_readiness = st.selectbox(
                    "Evidence and data availability (optional)",
                    options=DATA_READINESS_OPTIONS,
                    index=(
                        DATA_READINESS_OPTIONS.index(p.data_readiness)
                        if p.data_readiness in DATA_READINESS_OPTIONS
                        else 0
                    ),
                    format_func=lambda x: DATA_READINESS_LABELS.get(x, x),
                    help="How much information is currently available to support your decision?",
                )
                st.caption("How much information is currently available to support your decision?")

                metrics_str = st.text_input(
                    "Success metrics (optional, comma-separated)",
                    value=", ".join(p.success_metrics),
                )
                roles_str = st.text_input(
                    "Stakeholder roles (optional, comma-separated)",
                    value=", ".join(p.stakeholder_roles),
                )

            constraints_str = st.text_area(
                "Constraints (optional, one per line as key: value)",
                value="\n".join(f"{k}: {v}" for k, v in p.constraints.items()),
                height=80,
            )

            if st.form_submit_button(
                "Save Context & Update Research Areas", use_container_width=True
            ):
                old_constraints = dict(p.constraints)
                p.objective = obj.strip() or None
                p.intervention_type = (
                    None
                    if intervention_choice == "Other / Not yet defined"
                    else intervention_choice
                )
                p.stage = stage
                p.population = population.strip() or None
                p.setting = setting.strip() or None
                p.data_readiness = data_readiness
                p.success_metrics = [m.strip() for m in metrics_str.split(",") if m.strip()]
                p.stakeholder_roles = [r.strip() for r in roles_str.split(",") if r.strip()]

                parsed_constraints = {}
                for line in constraints_str.splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        if k.strip():
                            parsed_constraints[k.strip()] = v.strip()
                p.constraints = parsed_constraints

                state.session.active_modules = route_modules(
                    state, constraints_changed=(parsed_constraints != old_constraints)
                )
                save_session_state(state, "Manual edit of project context")
                st.success("Context saved and active research areas updated.")
                st.rerun()

    # --- Tab 2: Evidence & Assumptions (with Manual Invalidation Trigger) ---
    with tab_ev:
        st.caption("What is currently known and what remains uncertain.")
        st.markdown("#### Evidence Inventory")
        if not state.evidence:
            st.caption("No evidence recorded yet.")
        for ev in state.evidence:
            with st.expander(f"{ev.id} • [{ev.status}] {ev.claim[:70]}"):
                st.write(f"**Claim:** {ev.claim}")
                st.write(f"**Source:** `{ev.source_id or 'user_supplied'}`")
                if ev.quality_note:
                    st.write(f"**Quality note:** {ev.quality_note}")
                if ev.limitations:
                    st.write(f"**Limitations:** {ev.limitations}")
                if ev.status != "superseded":
                    if st.button(f"Mark {ev.id} Superseded & Flag Downstream", key=f"inv_{ev.id}"):
                        ev.status = "superseded"
                        _, flagged = invalidate_downstream(
                            state, {ev.id}, f"User marked {ev.id} superseded in UI"
                        )
                        state.session.active_modules = route_modules(state, changed_ids={ev.id})
                        save_session_state(
                            state, f"Manually superseded {ev.id} (flagged: {flagged})"
                        )
                        _reset_status_widget_keys()
                        st.rerun()

        st.divider()
        st.markdown("#### Key Assumptions")
        if not state.assumptions:
            st.caption("No assumptions recorded yet.")
        for asm in state.assumptions:
            with st.expander(
                f"{asm.id} • [{asm.uncertainty} uncertainty | {asm.sensitivity_status}] {asm.statement[:65]}"
            ):
                st.write(f"**Statement:** {asm.statement}")
                if asm.rationale:
                    st.write(f"**Rationale:** {asm.rationale}")
                if asm.plausible_range:
                    st.write(f"**Plausible range:** {asm.plausible_range}")
                if asm.sensitivity_status != "invalidated":
                    if st.button(
                        f"Invalidate {asm.id} & Flag Downstream", key=f"inv_{asm.id}"
                    ):
                        asm.sensitivity_status = "invalidated"
                        _, flagged = invalidate_downstream(
                            state, {asm.id}, f"User invalidated {asm.id} in UI"
                        )
                        state.session.active_modules = route_modules(state, changed_ids={asm.id})
                        save_session_state(
                            state, f"Manually invalidated {asm.id} (flagged: {flagged})"
                        )
                        _reset_status_widget_keys()
                        st.rerun()

    # --- Tab 3: Gaps & Actions (Editable Statuses) ---
    with tab_gaps:
        st.caption("Priority research questions and recommended next steps.")
        st.markdown("#### Prioritized Evidence Gaps")
        if not state.gaps:
            st.caption("No gaps logged yet.")
        for gap in state.gaps:
            tag = "MANDATORY | " if gap.mandatory else ""
            with st.expander(f"{gap.id} • [{tag}{gap.priority} | {gap.status}] {gap.question[:65]}"):
                st.write(f"**Question:** {gap.question}")
                st.write(f"**Decision relevance:** {gap.decision_relevance}")
                if gap.rationale:
                    st.write(f"**Rationale:** {gap.rationale}")
                if gap.dependencies:
                    st.write("**Dependencies:** " + ", ".join(f"`{d}`" for d in gap.dependencies))
                new_status = st.selectbox(
                    "Status",
                    options=GAP_STATUS_OPTIONS,
                    index=GAP_STATUS_OPTIONS.index(gap.status),
                    key=f"gap_status_{gap.id}_v{state.session.revision}",
                )
                if new_status != gap.status:
                    gap.status = new_status
                    save_session_state(state, f"Updated {gap.id} status to {new_status}")
                    st.rerun()

        st.divider()
        st.markdown("#### Proposed Research & Operational Actions")
        if not state.actions:
            st.caption("No actions proposed yet.")
        for act in state.actions:
            with st.expander(f"{act.id} • [{act.status}] {act.method[:70]}"):
                st.write(f"**Method:** {act.method}")
                st.write(
                    f"**Owner:** {act.owner_role or 'TBD'} | "
                    f"**Estimate:** {act.time_estimate or 'TBD'}"
                )
                if act.gap_ids:
                    st.write("**Addresses gaps:** " + ", ".join(f"`{g}`" for g in act.gap_ids))
                if act.required_inputs:
                    st.write("**Required inputs:** " + ", ".join(act.required_inputs))
                if act.expected_output:
                    st.write(f"**Expected output:** {act.expected_output}")
                new_act_status = st.selectbox(
                    "Action status",
                    options=ACTION_STATUS_OPTIONS,
                    index=ACTION_STATUS_OPTIONS.index(act.status),
                    key=f"act_status_{act.id}_v{state.session.revision}",
                )
                if new_act_status != act.status:
                    act.status = new_act_status
                    save_session_state(state, f"Updated {act.id} status to {new_act_status}")
                    st.rerun()

    # --- Tab 4: Decisions (Human Confirmation Gate) ---
    with tab_dec:
        st.caption("Proposed decisions requiring your review and confirmation.")
        st.markdown("#### Decision Checkpoints (Human Confirmation Required)")
        if not state.decisions:
            st.caption("No decision checkpoints proposed yet.")
        for dec in state.decisions:
            with st.container(border=True):
                st.markdown(f"**{dec.id}** — Status: `{dec.human_status}`")
                st.write(f"**Recommendation:** {dec.recommendation or 'Pending'}")
                if dec.options:
                    st.write("**Options:** " + " | ".join(dec.options))
                if dec.rationale:
                    st.write(f"**Rationale:** {dec.rationale}")
                refs = [f"`{x}`" for x in (dec.evidence_ids + dec.assumption_ids)]
                if refs:
                    st.write("**Linked records:** " + ", ".join(refs))
                if dec.revisit_triggers:
                    st.write("**Revisit triggers:** " + "; ".join(dec.revisit_triggers))

                b1, b2, b3 = st.columns(3)
                if b1.button("Confirm", key=f"conf_{dec.id}", use_container_width=True):
                    dec.human_status = "confirmed"
                    save_session_state(state, f"Human confirmed {dec.id}")
                    st.rerun()
                if b2.button("Needs Review", key=f"rev_{dec.id}", use_container_width=True):
                    dec.human_status = "needs_review"
                    save_session_state(state, f"Marked {dec.id} needs_review")
                    st.rerun()
                if b3.button("Reject", key=f"rej_{dec.id}", use_container_width=True):
                    dec.human_status = "rejected"
                    save_session_state(state, f"Human rejected {dec.id}")
                    st.rerun()

    # --- Tab 5: Immutable Revision History ---
    with tab_hist:
        st.caption("How your research roadmap has evolved over time.")
        st.markdown("#### Audit & Revision Log")
        if not state.history:
            st.caption("No saved revisions yet.")
        for entry in reversed(state.history):
            st.json(entry)