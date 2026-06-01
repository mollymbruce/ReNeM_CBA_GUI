"""
Calculator page — ReNeM Cost-Benefit Analysis.

Top-to-bottom flow:
    1. Page setup + audience sidebar
    2. Sidebar inputs (Program / Project variable tabs)
    3. NPV calculation functions (ported from the ReNeM CBA / Sensitivity notebooks)
    4. Main calculation (10,000-run stochastic loop on the Calculate button)
    5. Results display: metric cards, viability indicators, NPV-decision expander,
       NPV distribution chart, sensitivity chart
"""

import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Calculator - ReNeM CBA",
    page_icon="🧮",
    layout="wide"
)

st.title("ReNeM Cost-Benefit Analysis Calculator")

# ── Audience selector ─────────────────────────────────────────────────────────
if "audience" not in st.session_state:
    st.session_state["audience"] = "Agency"

audience = st.sidebar.radio(
    "**I am a...**",
    ["Agency", "Landowner"],
    index=0 if st.session_state["audience"] == "Agency" else 1,
    key="audience",
)

if audience == "Agency":
    st.sidebar.success("Viewing as: **Agency**. Switch audience with the selector above.")
else:
    st.sidebar.success("Viewing as: **Landowner**. Switch audience with the selector above.")

st.sidebar.divider()

# Prevent the popover wrapper from shrinking inside any flex layout in the
# sidebar so its width=84 is always honored.
st.markdown("""
<style>
[data-testid="stSidebar"] [data-testid="stPopover"] {
    flex: 0 0 auto !important;
    flex-shrink: 0 !important;
}
</style>
""", unsafe_allow_html=True)

# ── Sidebar inputs ────────────────────────────────────────────────────────────
# Program-level variables (set by the sponsoring agency) and project-level
# variables (costs borne by an individual recharger / participating landowner)
# live in separate tabs to mirror how they're presented in the Documentation page.
tab1, tab2 = st.sidebar.tabs(["Program", "Project"])

def _help_popover(var_key, title, short_desc):
    """Render a fixed-width 📖 popover with a short description and a deep link
    to the matching row on the Documentation page. Call inside a horizontal
    container, right after the input widget so they appear side-by-side."""
    with st.popover("📖", width=64):
        st.markdown(f"<strong>{title}</strong>", unsafe_allow_html=True)
        st.markdown(short_desc)
        st.markdown(
            f'<a href="/02_Documentation?var={var_key}" target="_blank" style="font-size:0.85rem;">Full definition →</a>',
            unsafe_allow_html=True,
        )

# ── Program variables ─────────────────────────────────────────────────────────
with tab1:
    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        n = st.number_input("Project Lifespan (years)", min_value=1, value=25)  # project lifespan
        _help_popover("n", "n — Average project lifespan", "Number of years each project is expected to operate.")

    use_custom_Q = st.checkbox(
        "Use custom, year-by-year infiltration values",
        value=False,
    )
    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        if use_custom_Q:
            Q_input = st.text_area(
                "Annual infiltration (acre-feet, one per year)",
                value="231.5, 367.0, 481.6, 292.6, 724.6, 493.2, 359.7, 179.3, 253.7, 272.4, 501.7, 501.4, 289.2, 287.2, 247.5, 588.5, 501.6, 364.5, 368.1, 305.9, 375, 375, 375, 375, 375",
            )
        else:
            Q_uniform = st.number_input("Annual infiltration (acre-feet / year)", min_value=0.0, value=375.0)  # acre feet of water recharged per year, uniform
        _help_popover("Qt", "Q<sub>t</sub> — Annual program infiltration", "Total water infiltrated per year across all ReNeM projects.")

    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        V = st.number_input("Water Replacement Value ($/acre-foot)", min_value=0.0, value=650.0)  # water replacement value
        _help_popover("Vt", "V<sub>t</sub> — Water replacement value", "Estimated cost of sourcing equivalent water through an alternative approach.")

    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        C = st.number_input("Water Value Benchmark ($/acre-foot)", min_value=0.0, value=263.0)  # volumetric pumping fee
        _help_popover("Ct", "C<sub>t</sub> — Water value benchmark", "Local benchmark used to set the rebate payment per acre-foot.")

    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        o = st.number_input("Number of ReNeM Projects", min_value=1, value=2)  # number of ReNeM projects
        _help_popover("o", "o — Number of ReNeM projects", "Total number of MAR project sites in the program.")

    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        a = st.number_input("Acres Dedicated to ReNeM", min_value=0.1, value=10.3)  # number of acres dedicated exclusively to ReNeM
        _help_popover("a", "a — Acres dedicated to ReNeM", "Total acres dedicated exclusively to ReNeM infiltration infrastructure.")

# ── Project variables ─────────────────────────────────────────────────────────
with tab2:
    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        lam = st.slider("ReNeM Rebate Factor", min_value=0.0, max_value=1.0, value=0.5, step=0.05)  # ReNeM rebate factor
        _help_popover("lam", "λ<sub>t</sub> — Rebate scaling factor", "Fraction of the water value benchmark paid to rechargers per acre-foot.")

    with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
        P = st.number_input("Opportunity Costs ($/acre/year)", min_value=0.0, value=1780.0)  # annual opportunity costs per acre of land to the recharger
        _help_popover("OCt", "OC<sub>t</sub> — Opportunity cost to land", "Value of the land if used for another purpose (e.g., farming).")

    with st.expander("Advanced"):
        with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
            r = st.slider("Discount Rate", min_value=0.0, max_value=0.20, value=0.06, step=0.01, format="%.2f")  # discount rate
            _help_popover("r", "r — Discount rate", "Rate used to convert future cash flows to present-day value.")

        use_baseline = st.checkbox("Include Baseline Payment", value=False)
        if use_baseline:
            with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
                # baseline payment value per recharge project when agency pays rechargers a baseline
                s = st.number_input("Baseline Payment per Project ($)", min_value=0, value=5000)
                _help_popover("s", "s — Baseline payment", "Optional fixed annual payment per project, independent of infiltration volume.")
        else:
            # baseline payment value per recharge project when agency doesn't pay rechargers a baseline
            s = 0

        with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
            M_e = st.number_input("Equipment O&M Costs ($/project/year)", min_value=0.0, value=500.0)  # annual site operation and maintenance costs per project related to equipment
            _help_popover("MEt", "ME<sub>t</sub> — Equipment O&M costs", "Annual equipment costs per project.")

        with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
            M_l = st.number_input("Labor O&M Costs ($/acre/year)", min_value=0.0, value=1000.0)  # annual site operation and maintenance costs per acre related to labor
            _help_popover("MLt", "ML<sub>t</sub> — Labor O&M costs", "Annual labor costs per acre.")

        with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
            F = st.number_input("Design & Construction Costs ($)", min_value=0.0, value=847000.0)  # fixed design and construction costs per ReNeM project
            _help_popover("F", "F — Design & construction costs", "One-time cost to design and build a ReNeM project.")

        with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
            tpc_ac = st.number_input("Annual Certification Costs ($)", min_value=0.0, value=13400.0)  # annual third party certification costs
            _help_popover("tpcAt", "tpcA<sub>t</sub> — Annual certification costs", "Annual third-party certification cost per project.")

        with st.container(horizontal=True, vertical_alignment="bottom", gap="small"):
            tpc_fc = st.number_input("Fixed Certification Costs ($)", min_value=0.0, value=3700.0)  # one-time, fixed third party certification costs
            _help_popover("tpcF", "tpcF — Fixed certification costs", "One-time cost to establish site monitoring.")


# ── NPV calculation functions ─────────────────────────────────────────────────
# These four helpers are direct ports of the corresponding cells in
# ReNeM CBA Notebook_4.18.23.ipynb.
def npv(r, n, annual_benefit, annual_cost):
    """Net Present Value with uniform annual flows. Discounts a single
    (benefit − cost) value over n years at rate r."""
    numerator = annual_benefit - annual_cost
    array = np.arange(0, n)
    denominator = (1 + r) ** array
    return np.sum(numerator / denominator)

def npv_list(r, n, benefit_vals, cost_vals):
    """NPV when benefits and costs vary year-to-year. Both inputs must be
    length-n arrays/lists."""
    assert n == len(benefit_vals)
    assert n == len(cost_vals)
    numerator = benefit_vals - cost_vals
    array = np.arange(0,n)
    denominator = (1+r)**array
    return np.sum(numerator/denominator)

def get_npv_Qlist(n,Q,V,C,lam,r,o,s,a,M_e,M_l,P,F,tpc_ac,tpc_fc,print_Qs=False):
    """Deterministic NPV (agency, recharger, TPC) for a fixed list of annual
    infiltration volumes Q. Ported from the CBA notebook; retained for parity
    with the notebook but not currently called by the calculator UI."""
        
    assert type(Q) == list, "Q should be list to run this function"
    Q = np.array(Q)
    if print_Qs:
        print("The Qs (infiltration volumes in afy) we use for NPV are:")
        print(Q)
        
    yearly_costs_agency = Q * C * lam + o * s
    yearly_benefits_agency  = Q * V
    agency_npv_Qlist = npv_list(r,n,yearly_benefits_agency,yearly_costs_agency)

    yearly_benefits_recharger = Q * C * lam + o * s
    yearly_cost_recharger  = np.full(n,o * M_e + a * (M_l + P))  
    recharger_npv_Qlist = npv_list(r,n,yearly_benefits_recharger,yearly_cost_recharger)
    
    tpc_npv_Qlist = npv(r, n, 0, tpc_ac) - (F + tpc_fc)
    
    return agency_npv_Qlist, recharger_npv_Qlist, tpc_npv_Qlist

def get_npvs_with_stochasticity(n,Q,V,C,lam,r,o,s,a,M_e,M_l,P,F,tpc_ac,tpc_fc,print_Qs=False, seed=0):
    """Single Monte Carlo trial: resample n infiltration values with replacement
    from the input Q list (seeded by `seed`) and return the resulting NPVs.
    Called 10,000 times in the main loop to build the NPV distribution.
    Returns: (npv_stoch, npv_tpc_stoch, agency_npv_stoch, recharger_npv_stoch,
              agency_npv_stoch_tpc_l, agency_npv_stoch_tpc).
    Per-project scaling on the TPC line (tpc_ac·o, tpc_fc·o, F·o) is the one
    intentional divergence from the notebook — see commit dd7e31e."""
    assert type(Q) == list, "Q should be list to run this function"
    Q = np.array(Q)
    np.random.seed(seed)
    Q_sampled = np.random.choice(Q,n)
    if print_Qs:
        print("The Qs (infiltration volumes in afy) we use for NPV are:")
        print(Q_sampled)
        
    yearly_costs = np.full(n,o * M_e + a * (M_l + P))
    yearly_benefits = Q_sampled * V
    npv_stoch = npv_list(r,n,yearly_benefits,yearly_costs)
    
    yearly_costs_agency = (Q_sampled * C * lam) + (o * s)
    yearly_benefits_agency = Q_sampled * V
    agency_npv_stoch = npv_list(r,n,yearly_benefits_agency,yearly_costs_agency)

    yearly_benefits_recharger = Q_sampled * C * lam + o * s
    yearly_cost_recharger  = np.full(n,o * M_e + a * (M_l + P)) 
    recharger_npv_stoch = npv_list(r,n,yearly_benefits_recharger,yearly_cost_recharger)
    
    tpc_npv_stoch = npv(r, n, 0, tpc_ac * o) - (tpc_fc * o) - (F * o)
    tpc_all_stoch = npv(r, n, 0, tpc_ac * o) - (tpc_fc * o) - (F * o)
    agency_npv_stoch_tpc_l = npv_list(r,n,yearly_benefits_agency,yearly_costs_agency) + tpc_npv_stoch
    agency_npv_stoch_tpc = agency_npv_stoch_tpc_l + tpc_npv_stoch      
        
    npv_tpc_stoch = npv_stoch + tpc_all_stoch
    
    return npv_stoch, npv_tpc_stoch, agency_npv_stoch, recharger_npv_stoch, agency_npv_stoch_tpc_l, agency_npv_stoch_tpc

def npvs(n,Q,V,C,lam,r,o,s,a,M,P,F,tpc_ac,tpc_fc,ipc,B): 
    
    b_agency = Q * V
    c_agency = (Q * C * lam) + ipc + (o * s)
    npv_agency = npv(r,n,b_agency,c_agency) - (F * o)
    
    b_recharger = Q * C * lam + (s * o)
    c_recharger = M + (a * P) + B
    npv_recharger = npv(r,n,b_recharger,c_recharger)
    
    c_tpc = tpc_ac * o
    npv_tpc = npv(r,n,0,c_tpc) - (tpc_fc * o)
    
    return npv_agency, npv_recharger, npv_tpc

# ── Main calculation ──────────────────────────────────────────────────────────
# Triggered by the sidebar "Calculate" button. Runs 10,000 stochastic NPV trials
# and stores results in st.session_state so the Display block (below) can render
# them without re-computing on every Streamlit rerun.
if st.sidebar.button("Calculate", type="primary"):
    # list of acre feet of water recharged, variable, watsonville
    Q1=[231.5199043, 367.0126999, 481.5905002, 292.6280645, 724.5681845, 493.2301497, 359.7048517, 179.3233509,
    253.7079863, 272.4405473, 501.6788158, 501.4142783, 289.1725435, 287.1719788, 247.5244225, 588.5297804,
    501.5961478, 364.4665266, 368.103917, 305.9045398, 375, 375, 375, 375, 375]

    # list of acre feet of water recharged, variable, Bokariza
    Q2=[17.34310786, 119.7574174, 130.274973, 409.9985158, 419.430188, 544.2136939, 282.3146465, 417.9720018,
    212.2436509, 196.4518049, 17.34310786, 119.7574174, 130.274973, 409.9985158, 419.430188, 544.2136939,
    282.3146465, 417.9720018, 212.2436509, 196.4518049]

    # uniform
    s_no = 0      # baseline payment value per recharge project when agency doesn't pay rechargers a baseline
    s_yes = 5000  # baseline payment value per recharge project when agency pays rechargers a baseline
    aggregate_npv_stoch_list = []
    aggregate_tpc_npv_stoch_list = []
    agency_npv_stoch_list = []
    recharger_npv_stoch_list = []
    agency_npv_stoch_tpc_l_list = []
    agency_npv_stoch_tpc_list = []

    if use_custom_Q:
        Q_input_list = [float(x.strip()) for x in Q_input.split(",")]
        if len(Q_input_list) != n:
            st.error(f"Error: Number of Q values ({len(Q_input_list)}) does not match project lifespan (n={n}). Please adjust your input.")
            st.stop()
        Q = Q_input_list
    else:
        Q = np.full(n,Q_uniform).tolist()

    for i in range(10000):
        aggregate_npv_stoch, aggregate_tpc_npv_stoch, agency_npv_stoch, recharger_npv_stoch, agency_npv_stoch_tpc_l, agency_npv_stoch_tpc = get_npvs_with_stochasticity(n=n,Q=Q,
        V=V,C=C,lam=lam,r=r,o=o,s=s,a=a,M_e=M_e,M_l=M_l,P=P,F=F,tpc_ac=tpc_ac,tpc_fc=tpc_fc, seed=i, print_Qs=False)
        
        aggregate_npv_stoch_list.append(aggregate_npv_stoch)
        aggregate_tpc_npv_stoch_list.append(aggregate_tpc_npv_stoch)
        agency_npv_stoch_list.append(agency_npv_stoch)
        recharger_npv_stoch_list.append(recharger_npv_stoch)
        agency_npv_stoch_tpc_l_list.append(agency_npv_stoch_tpc_l) 
        agency_npv_stoch_tpc_list.append(agency_npv_stoch_tpc)

    # Store all results in session state
    st.session_state.recharger_mean = np.mean(recharger_npv_stoch_list)/1000
    st.session_state.basin_mean = np.mean(agency_npv_stoch_tpc_l_list)/1000
    st.session_state.total_npv = np.array(recharger_npv_stoch_list) + np.array(agency_npv_stoch_tpc_l_list)
    st.session_state.y = [np.array(st.session_state.total_npv)/1000000,
        np.array(agency_npv_stoch_tpc_l_list)/1000000, 
        np.array(recharger_npv_stoch_list)/1000000]
    st.session_state.agency_npv_stoch_tpc_l_list = agency_npv_stoch_tpc_l_list
    st.session_state.recharger_npv_stoch_list = recharger_npv_stoch_list
    
    # Store current parameters for sensitivity analysis
    st.session_state.params = {
        'n': n, 'Q': Q, 'V': V, 'C': C, 'lam': lam, 'r': r, 
        'o': o, 's': s, 'a': a, 'M_e': M_e, 'M_l': M_l, 'P': P, 
        'F': F, 'tpc_ac': tpc_ac, 'tpc_fc': tpc_fc
    }
    
    st.session_state.use_custom_Q = use_custom_Q
    st.session_state.calculated = True

# ── Results display ───────────────────────────────────────────────────────────
# Renders only after Calculate has been clicked once; reads from session_state
# so audience-toggle reruns don't trigger a fresh 10,000-trial computation.
if 'calculated' in st.session_state and st.session_state.calculated:
    st.header("Results")

    # Get values from session state
    recharger_mean = st.session_state.recharger_mean
    basin_mean = st.session_state.basin_mean
    total_npv = st.session_state.total_npv
    y = st.session_state.y
    agency_npv_stoch_tpc_l_list = st.session_state.agency_npv_stoch_tpc_l_list
    recharger_npv_stoch_list = st.session_state.recharger_npv_stoch_list
    params = st.session_state.params

    # ── Metric cards: NPVs and per-AF unit cost ───────────────────────────────
    # Fixed display order is Total, Basin, Recharger. The current audience's
    # most-relevant card is highlighted with a blue border.
    def metric_card(label, value, tooltip, highlight=False):
        """Render a single bordered metric tile (HTML). `highlight=True` gives
        the tile a blue accent — used to draw the audience's eye to the figure
        most relevant to them."""
        border = "2px solid #1e6091" if highlight else "1px solid rgba(128,128,128,0.2)"
        bg = "rgba(30, 96, 145, 0.08)" if highlight else "transparent"
        return f"""
        <div title="{tooltip}" style="
            border: {border};
            border-radius: 8px;
            padding: 16px 20px;
            background-color: {bg};
        ">
            <div style="font-size: 0.85rem; margin-bottom: 4px; opacity: 0.75;">{label}</div>
            <div style="font-size: 1.75rem; font-weight: 600;">{value}</div>
        </div>
        """

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(metric_card(
            "Mean Total NPV",
            f"${(recharger_mean+basin_mean)*1000:,.0f}",
            "This captures the total value to all parties of the ReNeM program over its entire lifespan, translated to present-day dollars."
        ), unsafe_allow_html=True)

    with col2:
        st.markdown(metric_card(
            "Mean Basin NPV",
            f"${basin_mean*1000:,.0f}",
            "This captures ReNeM's value to the sponsoring agency, acting as proxy for the groundwater basin's interests. This figure translates value that accrues over ReNeM's entire lifespan into present-day dollars.",
            highlight=(audience == "Agency")
        ), unsafe_allow_html=True)

    with col3:
        st.markdown(metric_card(
            "Mean Recharger NPV",
            f"${recharger_mean*1000:,.0f}",
            "This captures ReNeM's value to all participants who host a ReNeM project on their land, translating that lifespan value into present-day dollars.",
            highlight=(audience == "Landowner")
        ), unsafe_allow_html=True)

    # Second row: agency unit cost per AF and recharger NPV breakdown
    Q_arr = np.array(params['Q'])
    n_, r_, o_ = params['n'], params['r'], params['o']
    total_Q = float(sum(params['Q']))

    agency_rebate_stream = Q_arr * params['C'] * params['lam'] + o_ * params['s']
    npv_agency_rebates = npv_list(r_, n_, agency_rebate_stream, np.zeros(n_))
    npv_tpc_annual = npv(r_, n_, 0, params['tpc_ac'] * o_)
    npv_fixed_costs = params['F'] * o_ + params['tpc_fc'] * o_
    total_agency_costs_npv = npv_agency_rebates + abs(npv_tpc_annual) + npv_fixed_costs
    crf = r_ * (1 + r_)**n_ / ((1 + r_)**n_ - 1)
    q_annual = total_Q / n_
    unit_cost_per_af = (total_agency_costs_npv * crf) / q_annual if q_annual > 0 else 0

    recharger_annual_benefits = Q_arr * params['C'] * params['lam'] + o_ * params['s']
    recharger_annual_costs = np.full(n_, o_ * params['M_e'] + params['a'] * (params['M_l'] + params['P']))
    recharger_npb = npv_list(r_, n_, recharger_annual_benefits, np.zeros(n_))
    recharger_npc = npv_list(r_, n_, np.zeros(n_), recharger_annual_costs)

    st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
    col4, col5, col6 = st.columns(3)

    with col4:
        st.markdown(metric_card(
            "Agency Unit Cost per Acre-Foot",
            f"${unit_cost_per_af:,.2f} / AF",
            "NPV of all agency costs (rebate payments, construction, and certification) divided by total acre-feet recharged over the project lifespan. A standard metric for comparing water supply and conservation programs.",
            highlight=(audience == "Agency")
        ), unsafe_allow_html=True)

    with col5:
        st.markdown(metric_card(
            "Recharger Net Present Benefits",
            f"${recharger_npb:,.0f}",
            "Present value of all rebate payments a recharger receives over the project lifespan.",
            highlight=(audience == "Landowner")
        ), unsafe_allow_html=True)

    with col6:
        st.markdown(metric_card(
            "Recharger Net Present Costs",
            f"${recharger_npc:,.0f}",
            "Present value of all costs a recharger incurs over the project lifespan (equipment O&M, labor, and opportunity costs).",
            highlight=(audience == "Landowner")
        ), unsafe_allow_html=True)

    st.markdown("<div style='margin-top: 12px;'></div>", unsafe_allow_html=True)

    # ── Viability indicators ──────────────────────────────────────────────────
    # Plain-language verdict on whether ReNeM would work out under the entered
    # parameters. Text is tailored to the selected audience.
    if audience == "Agency":
        agency_viable = basin_mean > 0
        recharger_viable = recharger_mean > 0
        if agency_viable and recharger_viable:
            st.success("✅ ReNeM appears economically viable — both the basin and participating rechargers show a positive NPV under these parameters.", icon=None)
        elif agency_viable and not recharger_viable:
            st.warning("⚠️ The basin shows a positive NPV, but rechargers operate at a net loss. Consider raising λ or the baseline payment to improve landowner incentives.", icon=None)
        elif not agency_viable and recharger_viable:
            st.warning("⚠️ Rechargers show a positive NPV, but the program runs at a net loss for the basin. Consider lowering λ or increasing the water replacement value benchmark.", icon=None)
        else:
            st.error("❌ ReNeM does not appear economically viable under these parameters — both the basin and rechargers show a negative NPV.", icon=None)
    else:
        recharger_viable = recharger_mean > 0
        basin_viable = basin_mean > 0
        if recharger_viable:
            st.success("✅ ReNeM participation appears financially worthwhile for you — your projected NPV is positive under these parameters.", icon=None)
        else:
            st.error("❌ ReNeM participation does not appear financially worthwhile under these parameters — your projected costs outweigh the rebate payments.", icon=None)
        if basin_viable:
            st.info("ℹ️ The sponsoring agency also shows a positive NPV, meaning the program is sustainable from their side.", icon=None)
        else:
            st.warning("⚠️ The sponsoring agency shows a negative NPV — they may be unlikely to run or sustain this program without adjusting parameters.", icon=None)

    st.divider()

    # ── NPV-decision expander ─────────────────────────────────────────────────
    # Audience-specific guidance on what NPV is, how to read these results, and
    # the limitations of NPV as a decision-making tool.
    if audience == "Agency":
        with st.expander("#### Using NPV to decide whether to implement ReNeM"):
            st.markdown("##### What NPV is")
            st.markdown("""
**Net Present Value (NPV)** is a way of comparing a project's costs and benefits and distilling
into a single present-day value these costs and benefits that occur over numerous years of a project's
lifespan. NPV weighs more heavily the costs and benefits that happen earlier in a project's lifespan,
and discounts further those costs and benefits that happen toward the end of a project's lifespan. NPV
is a financial decision-making tool that can be particularly helpful for evaluating capital projects
like ReNeM because it enables decision makers to determine whether a project will recoup the amount invested
and, if so, how long it may take to recoup investments.
""")
            st.markdown("##### What it means for you")
            st.markdown("""
For an agency evaluating ReNeM, there are two key questions NPV can help answer:

**1. Should we implement ReNeM at all?**
Look at the **Basin NPV**. A positive Basin NPV means the water value your district gains from
recharge exceeds the cost of running the program — a signal that ReNeM is worth pursuing.
The **Agency Unit Cost per Acre-Foot** lets you compare ReNeM directly against other water supply
options your district is considering (e.g., recycled water, imported water).

**2. Is the program designed to attract landowner participation?**
Look at the **Recharger NPV**. Even if ReNeM makes sense for the basin, landowners won't join
unless it's financially worthwhile for them too. A positive Recharger NPV is a necessary condition
for participation. If it's negative, consider raising the rebate factor (λ) or adding a baseline
payment to improve the incentive.

A sustainable ReNeM program requires **both** NPVs to be positive.
""")
            st.markdown("##### Caveats")
            st.markdown("""
While NPV is a helpful tool for decision-making, there may be important project considerations that this financial tool does not address. It can be challenging to accommodate non-monetized costs and benefits into a NPV calculation and may often be omitted altogether. However, programs like ReNeM can interact quite heavily with multibenefit environmental and social features. For instance, ReNeM projects can minimize flood risk to nearby communities and can improve the environmental health of groundwater-dependent ecosystems. Further, it is possible that ReNeM construction activities could impose negative impacts to sensitive habitats or projects could be poorly designed in such a way that introduces water quality concerns to an underlying aquifer. However, this NPV tool does not directly capture these environmental and social benefits and costs.

It is possible that, even where this tool indicates that ReNeM would have a positive NPV, it may nonetheless not make sense to undertake the program because of unquantified but concerning environmental and social concerns. Likewise, it is possible that, while this tool indicates that ReNeM would have a negative NPV, decision makers may still choose to implement ReNeM because of multibenefit goals not captured by this tool's analysis. While this tool can be helpful for decision-making around ReNeM, the tool's NPV outputs should not be used in a vacuum.
""")
    else:
        with st.expander("#### Using NPV to decide whether to participate in ReNeM"):
            st.markdown("##### What NPV is")
            st.markdown("""
**Net Present Value (NPV)** is a way of comparing a project's costs and benefits and distilling
into a single present-day value these costs and benefits that occur over numerous years of a project's
lifespan. NPV weighs more heavily the costs and benefits that happen earlier in a project's lifespan,
and discounts further those costs and benefits that happen toward the end of a project's lifespan. NPV
is a financial decision-making tool that can be particularly helpful for evaluating capital projects
like ReNeM because it enables decision makers to determine whether a project will recoup the amount invested
and, if so, how long it may take to recoup investments.
""")
            st.markdown("##### What it means for you")
            st.markdown("""
**Should I join a ReNeM project?**
Look at the **Recharger NPV**. If it's positive, participation is projected to be financially
worthwhile under the parameters you've entered. If it's negative, your projected costs —
land opportunity costs, O&M, and construction — exceed the rebate income you'd receive.

The **Net Present Benefits** and **Net Present Costs** rows break this down further, showing you
the gross value of the rebate payments you'd receive and the gross cost of participating separately.
This can help you understand whether a shortfall is driven by low rebate payments (consider
negotiating a higher λ or a baseline payment with the agency) or high project costs (site-specific
factors like construction or opportunity costs).

Keep in mind that the agency also needs to show a positive NPV for the program to be sustainable
long-term — the indicator below the results tells you whether that condition is met.
""")
            st.markdown("##### Caveats")
            st.markdown("""
While NPV is a helpful tool for decision-making, there may be important project considerations that this financial tool does not address. It can be challenging to accommodate non-monetized costs and benefits into a NPV calculation and may often be omitted altogether. However, programs like ReNeM can interact quite heavily with multibenefit environmental and social features. For instance, ReNeM projects can minimize flood risk to nearby communities and can improve the environmental health of groundwater-dependent ecosystems. Further, it is possible that ReNeM construction activities could impose negative impacts to sensitive habitats or projects could be poorly designed in such a way that introduces water quality concerns to an underlying aquifer. However, this NPV tool does not directly capture these environmental and social benefits and costs.

It is possible that, even where this tool indicates that ReNeM would have a positive NPV, it may nonetheless not make sense to undertake the program because of unquantified but concerning environmental and social concerns. Likewise, it is possible that, while this tool indicates that ReNeM would have a negative NPV, decision makers may still choose to implement ReNeM because of multibenefit goals not captured by this tool's analysis. While this tool can be helpful for decision-making around ReNeM, the tool's NPV outputs should not be used in a vacuum.
""")

    # ── NPV distribution & sensitivity tabs ───────────────────────────────────
    # First tab: bar chart of median Total / Basin / Recharger NPVs with 95%
    # confidence intervals (only shown when the user provided a custom Q list).
    # Second tab: 2x3 sensitivity panel sweeping λ, Q, V, n, r, C while holding
    # other inputs at their entered values.
    fig_tab, sens_tab = st.tabs(["NPV Distribution", "Sensitivity & Uncertainty"])

    with fig_tab:
        st.subheader("NPV Distribution")
        # Calculate values
        median_values = [np.median(y[0]), np.median(y[1]), np.median(y[2])]
        show_error_bars = st.session_state.use_custom_Q
        error_values = [
            np.std(total_npv/1000000) * 1.96,
            np.std(np.array(agency_npv_stoch_tpc_l_list)/1000000) * 1.96,
            np.std(np.array(recharger_npv_stoch_list)/1000000) * 1.96
        ]

        fig1 = go.Figure()

        fig1.add_trace(go.Bar(
            x=["Total", "Basin", "Recharger"],
            y=median_values,
            error_y=dict(type='data', array=error_values, visible=show_error_bars),
            marker_color=["#B2BEB5", "#1f77b4", "#ff7f0e"],
            width=0.6
        ))

        fig1.update_layout(
            yaxis_title="Net Present Value (millions of dollars)",
            showlegend=False,
            height=500,
            xaxis=dict(range=[-0.5, 2.5]),
            yaxis=dict(nticks=12)
        )

        st.plotly_chart(fig1, use_container_width=True)

    with sens_tab:
        st.subheader("Sensitivity and Uncertainty Analysis")
        # Use stored parameters from session state
        n = params['n']
        Q = float(np.mean(params['Q']))  # sensitivity analysis requires a scalar; use mean if custom list was provided
        V = params['V']
        C = params['C']
        lam = params['lam']
        r = params['r']
        o = params['o']
        s = params['s']
        a = params['a']
        M_e = params['M_e']
        M_l = params['M_l']
        P = params['P']
        F = params['F']
        tpc_ac = params['tpc_ac']
        tpc_fc = params['tpc_fc']

        M = o * M_e + a * M_l
        ipc = 0
        B = 0

        # Create 2x3 subplot figure
        fig2 = make_subplots(
            rows=2, cols=3,
            vertical_spacing=0.12,
            horizontal_spacing=0.1
        )

        # 1. Scaling factor (lambda) - Position (1,1)
        lam4_range = np.arange(0,100)/100
        R4_npvs = np.zeros(len(lam4_range))
        A4_npvs = np.zeros(len(lam4_range))
        T4_npvs = np.zeros(len(lam4_range))
        for i, LAM in enumerate(lam4_range):
            A4_npvs[i], R4_npvs[i], T4_npvs = npvs(n=n,Q=Q,V=V,C=C,lam=LAM,r=r,o=o,s=s,a=a,M=M,P=P,F=F,tpc_ac=tpc_ac,tpc_fc=tpc_fc,ipc=ipc,B=B)

        fig2.add_trace(go.Scatter(x=lam4_range, y=(A4_npvs + T4_npvs)/1e3, mode='lines',
                                  name='Basin', line=dict(color='#1f77b4'), showlegend=True), row=1, col=1)
        fig2.add_trace(go.Scatter(x=lam4_range, y=R4_npvs/1e3, mode='lines',
                                  name='Recharger', line=dict(color='#ff7f0e'), showlegend=True), row=1, col=1)
        fig2.add_shape(type="line", x0=lam, y0=-1000, x1=lam, y1=2500,
                       line=dict(color="grey", dash="dot"), row=1, col=1)
        fig2.add_shape(type="line", x0=0, y0=0, x1=1, y1=0,
                       line=dict(color="black", dash="dash"), row=1, col=1)

        # 2. Quantity of infiltration - Position (1,2)
        Q2_range = np.arange(0,625)
        R2_npvs = np.zeros(len(Q2_range))
        A2_npvs = np.zeros(len(Q2_range))
        T2_npvs = np.zeros(len(Q2_range))
        for i, q in enumerate(Q2_range):
            A2_npvs[i], R2_npvs[i], T2_npvs = npvs(n=n,Q=q,V=V,C=C,lam=lam,r=r,o=o,s=s,a=a,M=M,P=P,F=F,tpc_ac=tpc_ac,tpc_fc=tpc_fc,ipc=ipc,B=B)

        fig2.add_trace(go.Scatter(x=Q2_range, y=(A2_npvs + T2_npvs)/1e3, mode='lines',
                                  line=dict(color='#1f77b4'), showlegend=False), row=1, col=2)
        fig2.add_trace(go.Scatter(x=Q2_range, y=R2_npvs/1e3, mode='lines',
                                  line=dict(color='#ff7f0e'), showlegend=False), row=1, col=2)
        fig2.add_shape(type="line", x0=Q, y0=-1000, x1=Q, y1=2500,
                       line=dict(color="grey", dash="dot"), row=1, col=2)
        fig2.add_shape(type="line", x0=0, y0=0, x1=600, y1=0,
                       line=dict(color="black", dash="dash"), row=1, col=2)

        # 3. Water replacement value - Position (1,3)
        V6_range = np.arange(150,850)
        R6_npvs = np.zeros(len(V6_range))
        A6_npvs = np.zeros(len(V6_range))
        T6_npvs = np.zeros(len(V6_range))
        for i, v in enumerate(V6_range):
            A6_npvs[i], R6_npvs[i], T6_npvs = npvs(n=n,Q=Q,V=v,C=C,lam=lam,r=r,o=o,s=s,a=a,M=M,P=P,F=F,tpc_ac=tpc_ac,tpc_fc=tpc_fc,ipc=ipc,B=B)

        fig2.add_trace(go.Scatter(x=V6_range, y=(A6_npvs + T6_npvs)/1e3, mode='lines',
                                  line=dict(color='#1f77b4'), showlegend=False), row=1, col=3)
        fig2.add_trace(go.Scatter(x=V6_range, y=R6_npvs/1e3, mode='lines',
                                  line=dict(color='#ff7f0e'), showlegend=False), row=1, col=3)
        fig2.add_shape(type="line", x0=V, y0=-1000, x1=V, y1=2500,
                       line=dict(color="grey", dash="dot"), row=1, col=3)
        fig2.add_shape(type="line", x0=150, y0=0, x1=850, y1=0,
                       line=dict(color="black", dash="dash"), row=1, col=3)

        # 4. Project lifespan - Position (2,1)
        N1_range = np.arange(4,35)
        R1_npvs = np.zeros(len(N1_range))
        A1_npvs = np.zeros(len(N1_range))
        T1_npvs = np.zeros(len(N1_range))
        for i, N in enumerate(N1_range):
            A1_npvs[i], R1_npvs[i], T1_npvs = npvs(n=N,Q=Q,V=V,C=C,lam=lam,r=r,o=o,s=s,a=a,M=M,P=P,F=F,tpc_ac=tpc_ac,tpc_fc=tpc_fc,ipc=ipc,B=B)

        fig2.add_trace(go.Scatter(x=N1_range, y=(A1_npvs + T1_npvs)/1e3, mode='lines',
                                  line=dict(color='#1f77b4'), showlegend=False), row=2, col=1)
        fig2.add_trace(go.Scatter(x=N1_range, y=R1_npvs/1e3, mode='lines',
                                  line=dict(color='#ff7f0e'), showlegend=False), row=2, col=1)
        fig2.add_shape(type="line", x0=n, y0=-1000, x1=n, y1=2500,
                       line=dict(color="grey", dash="dot"), row=2, col=1)
        fig2.add_shape(type="line", x0=5, y0=0, x1=30, y1=0,
                       line=dict(color="black", dash="dash"), row=2, col=1)

        # 5. Discount rate - Position (2,2)
        r5_range = np.linspace(0, 0.20, 50)
        R5_npvs = np.zeros(len(r5_range))
        A5_npvs = np.zeros(len(r5_range))
        T5_npvs = np.zeros(len(r5_range))
        for i, R in enumerate(r5_range):
            A5_npvs[i], R5_npvs[i], temp_tpc = npvs(n=n, Q=Q, V=V, C=C, lam=lam, r=R, o=o, s=s, a=a, M=M, P=P, F=F, tpc_ac=tpc_ac, tpc_fc=tpc_fc, ipc=ipc, B=B)
            T5_npvs[i] = temp_tpc

        fig2.add_trace(go.Scatter(x=r5_range, y=(A5_npvs + T5_npvs)/1e3, mode='lines',
                                  line=dict(color='#1f77b4'), showlegend=False), row=2, col=2)
        fig2.add_trace(go.Scatter(x=r5_range, y=R5_npvs/1e3, mode='lines',
                                  line=dict(color='#ff7f0e'), showlegend=False), row=2, col=2)
        fig2.add_shape(type="line", x0=r, y0=-1000, x1=r, y1=2500,
                       line=dict(color="grey", dash="dot"), row=2, col=2)
        fig2.add_shape(type="line", x0=0, y0=0, x1=0.12, y1=0,
                       line=dict(color="black", dash="dash"), row=2, col=2)

        # 6. Volumetric pumping fee - Position (2,3)
        C3_range = np.arange(0,750)
        R3_npvs = np.zeros(len(C3_range))
        A3_npvs = np.zeros(len(C3_range))
        T3_npvs = np.zeros(len(C3_range))
        for i, c in enumerate(C3_range):
            A3_npvs[i], R3_npvs[i], T3_npvs = npvs(n=n,Q=Q,V=V,C=c,lam=lam,r=r,o=o,s=s,a=a,M=M,P=P,F=F,tpc_ac=tpc_ac,tpc_fc=tpc_fc,ipc=ipc,B=B)

        fig2.add_trace(go.Scatter(x=C3_range, y=(A3_npvs + T3_npvs)/1e3, mode='lines',
                                  line=dict(color='#1f77b4'), showlegend=False), row=2, col=3)
        fig2.add_trace(go.Scatter(x=C3_range, y=R3_npvs/1e3, mode='lines',
                                  line=dict(color='#ff7f0e'), showlegend=False), row=2, col=3)
        fig2.add_shape(type="line", x0=C, y0=-1000, x1=C, y1=2500,
                       line=dict(color="grey", dash="dot"), row=2, col=3)
        fig2.add_shape(type="line", x0=0, y0=0, x1=750, y1=0,
                       line=dict(color="black", dash="dash"), row=2, col=3)

        # Update layout
        fig2.update_xaxes(title_text="Scaling factor, λt", row=1, col=1, range=[0, 1])
        fig2.update_xaxes(title_text="Quantity of infiltration, Qt (AFY)", row=1, col=2, range=[0, 600])
        fig2.update_xaxes(title_text="Water replacement value, Vt ($/AF)", row=1, col=3, range=[150, 850])
        fig2.update_xaxes(title_text="Project lifespan, n (years)", row=2, col=1, range=[5, 30])
        fig2.update_xaxes(title_text="Discount rate, r", row=2, col=2, range=[0, 0.12])
        fig2.update_xaxes(title_text="Volumetric pumping fee, Ct ($/AF)", row=2, col=3, range=[0, 750])

        # Update all y-axes
        for row in [1, 2]:
            for col in [1, 2, 3]:
                fig2.update_yaxes(title_text="NPV (thousands of dollars)", row=row, col=col, range=[-1000, 2500])

        fig2.update_layout(
            height=800,
            showlegend=True,
            legend=dict(x=0.02, y=0.98, bgcolor='rgba(0,0,0,0)', borderwidth=0),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
        )

        st.plotly_chart(fig2, use_container_width=True, theme="streamlit")

        if audience == "Agency":
            st.markdown("""
            How to read this chart: Each panel sweeps one input variable across a realistic range
            while holding other parameters fixed at their chosen values. The dotted vertical line
            marks your current value. The horizontal dashed line at zero is the break-even point —
            curves above it indicate a positive NPV and curves below indicate a net loss. The steeper
            the curve, the more that variable drives the outcome.

            **For agencies:** Pay particular attention to the **λ (scaling factor)** panel — this is
            the primary policy lever you control. Raising λ shifts more benefit to rechargers;
            lowering it retains more for the basin. The **Q** and **V** panels show how program value
            scales with the volume and market value of recharged water.
            """)
        else:
            st.markdown("""
            How to read this chart: Each panel sweeps one input variable across a realistic range
            while holding other parameters fixed at their chosen values. The dotted vertical line
            marks your current value. The horizontal dashed line at zero is the break-even point —
            curves above it indicate a positive NPV and curves below indicate a net loss. The steeper
            the curve, the more that variable drives the outcome.

            **For landowners:** Pay particular attention to the **Q (infiltration volume)** panel —
            this is what directly drives your rebate income. More water infiltrated means higher
            payments. The **opportunity cost** panel (accessible via the Variables page) shows how
            much the foregone income from your land affects your break-even point.
            """)

else:
    # Instructions when no calculation has been run
    st.info("👈 Adjust the parameters in the sidebar and click **Calculate** to run the analysis. "
            "Refer to the [Documentation](/02_Documentation) for variable definitions.")