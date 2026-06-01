"""
About page — landing page for the ReNeM CBA Streamlit app.

This is the entry point Streamlit runs (`streamlit run 1_01_About.py`). It
introduces the program, sets the audience (Agency vs Landowner) for the whole
session in st.session_state["audience"], and surfaces the Pajaro Valley case
study. The Documentation and Calculator pages live in the `pages/` folder and
appear automatically in Streamlit's left-nav.
"""

import streamlit as st

# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="About - ReNeM CBA",
    page_icon="💧",
    layout="wide"
)

st.title("ReNeM Cost-Benefit Analysis Calculator")

# ── Audience selector (primary onboarding moment) ─────────────────────────────

if "audience" not in st.session_state:
    st.session_state["audience"] = "Agency"

audience = st.sidebar.radio(
    "**I am a...**",
    ["Agency", "Landowner"],
    index=0 if st.session_state["audience"] == "Agency" else 1,
    key="audience",
    help="Select your role to tailor the content of this site to your needs."
)

if audience == "Agency":
    st.sidebar.success("Viewing as: **Agency**. Switch audience with the selector above.")
else:
    st.sidebar.success("Viewing as: **Landowner**. Switch audience with the selector above.")

st.sidebar.divider()

st.sidebar.markdown("""
**On this page**
- [Key Concepts](#key-concepts)
- [ReNeM in the Pajaro Valley](#re-ne-m-in-the-pajaro-valley)
- [Who Should Use This Tool?](#who-should-use-this-tool)
- [Looking to Implement ReNeM?](#looking-to-implement-re-ne-m)
- [Contact](#contact)
""")

st.markdown(
    "<style>section[data-testid='stSidebar'] a { text-decoration: none; }</style>",
    unsafe_allow_html=True,
)

st.markdown("""
This tool helps agencies and landowners evaluate the economic value of implementing a
Recharge Net Metering (ReNeM) program.

By inputting variables specific to your district,
the calculator estimates the Net Present Value (NPV) of ReNeM for both the managing agency
and participating landowners. This provides a data-driven foundation for deciding whether ReNeM
is right for your region.
""")

st.warning("This tool is meant to provide a first cut at estimating the economics behind implementing ReNeM. More confident analysis requires accurate, local data.", icon="⚠️")

st.divider()

# ── Key Concepts (ReNeM / SGMA / CBA tabs) ────────────────────────────────────

st.header("Key Concepts")

tab_renem, tab_sgma, tab_cba = st.tabs(["ReNeM", "SGMA", "CBA"])

with tab_renem:
    st.subheader("What is ReNeM?")
    st.markdown("""
    Recharge Net Metering (ReNeM) is a program that uses financial incentives to promote more sustainable
    groundwater management through increased managed aquifer recharge (MAR).

    Much like net energy metering,
    in which power companies pay at-home solar power generators for the amount of electricity they feed back
    onto the grid, under ReNeM, a local water agency pays participants who construct and operate MAR facilities
    on their land for the amount of water a MAR facility infiltrates. Payments are incentive-based, meaning the
    more water a ReNeM project infiltrates, the more money the project participant receives. This results in wins
    both for the landowners and the agency who are responsible for water management in a region.
    """)
    img_col1, img_col2 = st.columns(2)
    with img_col1:
        try:
            st.image("images/revving-up-recharge-1.jpg", use_container_width=True)
        except Exception:
            st.info("Image not found: images/revving-up-recharge-1.jpg")
    with img_col2:
        try:
            st.image("images/revving-up-recharge-2.jpg", use_container_width=True)
        except Exception:
            st.info("Image not found: images/revving-up-recharge-2.jpg")

with tab_sgma:
    st.subheader("What is SGMA?")
    st.markdown("""
    The Sustainable Groundwater Management Act (SGMA) is a California law passed in 2014 that establishes a
    framework for moving the State toward sustainable management of its groundwater resources by 2040.

    SGMA requires groundwater basins throughout the State to designate local groundwater sustainability agencies (GSAs).
    These GSAs must make groundwater sustainability plans (GSPs) for how they will achieve sustainable management
    by 2040. GSPs widely reference MAR as an essential component of achieving SGMA's mandates. Therein, ReNeM
    may be an effective tool for helping GSAs comply with SGMA.
    """)

with tab_cba:
    st.subheader("What is a CBA?")
    st.markdown("""
    Cost-benefit analysis (CBA) is a tool for quantifying and comparing the costs and benefits of implementing a proposed program.

    CBA will often use a quantification approach called net present value (NPV); NPV translates costs and benefits
    that accrue over the duration of a program's lifetime into their present-day value. This CBA for the ReNeM
    program calculates to different NPVs: that of the agency sponsoring a ReNeM program, and that of the different ReNeM
    participants constructing and operating ReNeM projects on their land.
    """)

st.divider()

# ── Pajaro Valley case study ──────────────────────────────────────────────────

st.header("ReNeM in the Pajaro Valley")
st.markdown("""
ReNeM has been successfully implemented in the Pajaro Valley, CA.

A number of organizations, including the Pajaro Valley Water Management Agency (PV Water), the University of California,
Santa Cruz (UCSC), and the Resource Conservation District of Santa Cruz (RCD), came together in 2016 to implement a
ReNeM pilot in the Pajaro Valley, located along the Central Coast. The program became a permanent fixture of the PV Water's
project portfolio in 2021, and ReNeM continues to operate effectively in the region to this day.
""")

col1, col2, col3 = st.columns(3)

with col1:
    try:
        st.image("images/pajaro_field.jpg", use_container_width=True,
                 caption="Pajaro Valley recharge location")
    except Exception:
        st.info("Image not found: images/pajaro_field.jpg")

with col2:
    try:
        st.image("images/pajaro_pond.jpg", use_container_width=True,
                 caption="Recharge groundwater basin in the Pajaro Valley")
    except Exception:
        st.info("Image not found: images/pajaro_pond.jpg")

with col3:
    try:
        st.image("images/pajaro_drilling.jpg", use_container_width=True,
                 caption="Field instrumentation at a recharge site")
    except Exception:
        st.info("Image not found: images/pajaro_drilling.jpg")

st.divider()

# ── Who should use this tool ──────────────────────────────────────────────────

st.header("Who Should Use This Tool?")

st.markdown("""
This tool can be a helpful resource for anyone who wants to learn more about ReNeM. It
allows users to explore its costs and benefits to different ReNeM parties by allowing a user
to adjust the tool's many variables to match a range of possible scenarios. The values that the tool
calculates can provide key insights as to whether ReNeM is worth implementing in your district.
This tool could be especially useful for agencies that are exploring implementing a ReNeM program in
their own service area and prospective participants that want to understand whether involvement
makes financial sense.

Use the audience selector in the sidebar to tailor the content of this site to your role —
select **Agency** if you represent a water district or sponsoring organization, or **Landowner**
if you are a prospective ReNeM participant.
""")

st.divider()

# ── Implementation guidance (audience-specific) ───────────────────────────────

st.header("Looking to Implement ReNeM?")

if audience == "Agency":
    st.markdown("""
    A ReNeM program is designed around three parties:
    1. A **sponsoring agency or entity** that is interested in financially enabling MAR by paying ReNeM's rebates.
    2. **ReNeM participant rechargers** that construct and operate MAR projects on their land and who receive a rebate payment for the amount of water their projects infiltrate.
    3. A **third-party certifier (TPC)** with the technical capacity to instrument ReNeM's infiltration basins and quantify the amount of water they infiltrate. Ideally this TPC provides both the sponsoring agency and the rechargers with confidence that the measured quantity of water, and therefore the incentive payments, are reliable and unbiased.

    If considering implementing a ReNeM program in your own service area, it will be important to identify viable partners
    for each of these roles. Contact [RCD Santa Cruz](https://www.rcdsantacruz.org), which has technical experience with ReNeM, for help identifying partners and benchmarks for your ReNeM program.""")

    st.info(
        'Not all districts have a pumping fee. See the '
        '[Note on Pumping Fees](/02_Documentation?section=pumping-fees) '
        'in the Documentation for guidance on alternative water value benchmarks.',
        icon="ℹ️",
    )

else:
    st.markdown("""
    As a **ReNeM participant (recharger)**, your role is to construct and operate a managed aquifer recharge (MAR)
    facility on your land — typically an infiltration basin or modified agricultural field that allows water to soak
    into the ground. In return, the sponsoring agency pays you a rebate for every acre-foot of water your project infiltrates.

    **What participation involves:**
    - Dedicating a portion of your land to an infiltration basin or recharge area
    - Working with the sponsoring agency and a third-party certifier (TPC) to instrument and monitor your site
    - Receiving annual rebate payments based on measured infiltration volumes

    **Key questions to ask before joining:**
    - What is the rebate payment rate ($ per acre-foot)?
    - What are the upfront construction costs for a recharge basin on my land?
    - What are the annual operating and maintenance costs?
    - How much of my land would need to be dedicated to recharge?

    **Getting started:** Contact your local Groundwater Sustainability Agency (GSA) or water district about implementing
    a ReNeM program in your service area. You can also reach out to [RCD Santa Cruz](https://www.rcdsantacruz.org),
    which has experience helping landowners participate in ReNeM programs.
    """)

st.divider()

# ── Contact ───────────────────────────────────────────────────────────────────
st.header("Contact")
st.markdown("""
For more information, contact:
- Michael Kiparsky — kiparsky@berkeley.edu
- Molly Bruce — molly.bruce@berkeley.edu
- RCD Santa Cruz — [rcdsantacruz.org](https://www.rcdsantacruz.org)
""")

st.caption("""
Bruce et al. (2023). "Recharge net metering (ReNeM) is a novel, cost-effective management
strategy to incentivize groundwater recharge." *Nature Water*, 1, 855–863.
[View article](https://www.nature.com/articles/s44221-023-00141-1)
""")