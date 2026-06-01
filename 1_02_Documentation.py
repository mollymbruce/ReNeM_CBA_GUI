"""
Documentation page — variable reference for the ReNeM CBA calculator.

Top-to-bottom flow:
    1. Page setup + audience sidebar + TOC
    2. Deep-link bookkeeping: read ?var= / ?section= query params and decide
       whether a row should flash on this rerun (each highlight animates once
       per session — tracked via `_flashed_vars` / `_flashed_sections`)
    3. Variable tables (Program / Project) rendered as inline HTML so the
       flash animation and scroll-into-view JS can target individual rows
    4. Resources, Stochastic Simulation note, Pumping Fees note
    5. Scroll/flash JS injected via components.html()
"""

import streamlit as st
import streamlit.components.v1 as components

# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Documentation - ReNeM CBA",
    page_icon="📚",
    layout="wide"
)

st.title("Documentation")
st.info("Reference this page as needed while using the calculator.", icon="ℹ️")
st.markdown("""
All variables used in the ReNeM Cost-Benefit Analysis are defined below.
Variables with a subscript *t* vary across annual time steps.
""")

# ── Audience selector ─────────────────────────────────────────────────────────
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
- [Program Variables](#program-variables)
- [Project Variables](#project-variables)
- [Resources](#resources)
- [Note on Stochastic Simulation](#note-on-stochastic-simulation)
- [Note on Pumping Fees](#note-on-pumping-fees)
""")

st.markdown(
    "<style>section[data-testid='stSidebar'] a { text-decoration: none; }</style>",
    unsafe_allow_html=True,
)

# ── Read highlight / section from query params or session state ───────────────
highlight = st.query_params.get("var", "") or st.session_state.pop("doc_highlight", "")
section  = st.query_params.get("section", "")

# Track which highlights/sections have already animated in this session so that
# re-renders (e.g., audience toggle, navigating back to this page) don't replay
# the flash. Only the first visit per (highlight, session) animates.
_flashed_vars = st.session_state.setdefault("_flashed_vars", set())
_flashed_sections = st.session_state.setdefault("_flashed_sections", set())
should_flash_highlight = bool(highlight) and highlight not in _flashed_vars
should_flash_section   = bool(section)   and section   not in _flashed_sections
if should_flash_highlight:
    _flashed_vars.add(highlight)
if should_flash_section:
    _flashed_sections.add(section)

_TABLE_CSS = """<style>
.var-table { border-collapse: collapse; width: 100%; font-size: 0.92rem; color: inherit; }
.var-table th { background-color: #1e6091; color: #ffffff; padding: 10px 14px; text-align: left; }
.var-table td { padding: 9px 14px; border-bottom: 1px solid #dde; vertical-align: top; color: inherit; }
.var-table tr:nth-child(even) { background-color: rgba(30, 96, 145, 0.08); }
.var-table .sym { font-style: italic; font-weight: 700; white-space: nowrap; color: inherit; }
@media (prefers-color-scheme: dark) {
    .var-table td { border-bottom-color: #444; }
    .var-table tr:nth-child(even) { background-color: rgba(255, 255, 255, 0.06); }
}
</style>"""
_TABLE_CSS_INJECTED = False

def make_table(rows):
    """Render the variable reference table as inline HTML. Each row gets a
    DOM id of `row-{var_key}` so the flash/scroll JS at the bottom of the file
    can target it.
    rows: list of (var_key, symbol_html, name, units, definition)"""
    global _TABLE_CSS_INJECTED
    prefix = _TABLE_CSS if not _TABLE_CSS_INJECTED else ""
    _TABLE_CSS_INJECTED = True
    html = prefix + '<table class="var-table"><thead><tr>'
    html += '<th>Symbol</th><th>Variable Name</th><th>Units</th><th>Definition</th>'
    html += '</tr></thead><tbody>'
    for var_key, sym, name, units, defn in rows:
        html += (
            f'<tr id="row-{var_key}">'
            f"<td class='sym'>{sym}</td>"
            f"<td>{name}</td>"
            f"<td>{units}</td>"
            f"<td>{defn}</td>"
            f"</tr>\n"
        )
    html += "</tbody></table>"
    return html


# ── Audience-specific context ─────────────────────────────────────────────────
if audience == "Agency":
    st.markdown(
        "**Program variables** are set at the district level by your agency. "
        "**Project variables** represent the costs borne by your participating landowners — "
        "understanding these helps you design a rebate structure that makes participation viable for them."
    )
else:
    st.markdown(
        "**Program variables** are set by the agency running the ReNeM program in your district. "
        "**Project variables** are the costs you would incur as a ReNeM participant — "
        "these most directly determine whether participation is financially worthwhile for you."
    )

# ── Sections ───────────────────────────────────────────────────────────────────
st.header("Program Variables")
st.markdown("""
Program variables define the key parameters of the ReNeM program in the district as a whole.
They are set at the program level by the managing agency.
""")

program_rows = [
    (
        "n",
        "n",
        "Average project lifespan",
        "years",
        "The length of time a ReNeM project is expected to remain operational, "
        "presuming regular and appropriate operation and maintenance activities."
    ),
    (
        "Qt",
        "Q<sub>t</sub>",
        "Annual program infiltration",
        "acre-feet / year (AFY)",
        "The estimated or desired amount of water per year that all ReNeM projects within the "
        "program will infiltrate. Infiltration will vary from year to year, depending on conditions "
        "including water availability and weather. This CBA tool's outputs will be most reliable if "
        "this number is grounded in science-based understanding of what is hydrologically feasible "
        "in your service area. "
    ),
    (
        "Vt",
        "V<sub>t</sub>",
        "Water replacement value",
        "$ / acre-foot (AF)",
        "A proxy estimate for the unit cost of achieving the same groundwater sustainability outcomes "
        "that ReNeM offers but using some alternative management approach."
    ),
    (
        "Ct",
        "C<sub>t</sub>",
        "Water Value benchmark",
        "$ / AF",
        "A number that encapsulates the value of water. This can be tied to a local benchmark like a pumping fee, "
        "or it can be simpler like a direct payment. "
        "ReNeM payments are calculated as a fraction of this benchmark. <br><br>In the Pajaro "
        "Valley, this  benchmark was based on a pumping fee specific to the district."
    ),
    (
        "lam",
        "&lambda;<sub>t</sub>",
        "Rebate scaling factor",
        "dimensionless (0&ndash;1)",
        "A percentage, represented in numerical terms, used to weigh and distribute ReNeM's costs and "
        "benefits between participants and the sponsoring agency. All other variables being equal, a "
        "higher scaling factor increases the rebate payment amount, while a smaller scaling factor decreases "
        "the rebate payment. Typically, this scaling factor will be between 0 and 1, or 0 and 100%."
    ),
    (
        "r",
        "r",
        "Discount rate",
        "fraction (e.g., 0.06)",
        "The discount rate reflects the idea that money available today is worth more than the same amount "
        "of money in the future — because today's money can be invested and grow, and future payments are "
        "less certain. In an NPV calculation, each future dollar is divided by (1+r)<sup>t</sup> to convert "
        "it to its present-day value, where t is the number of years in the future. "
        "A <em>lower</em> discount rate means future benefits are valued almost as highly as present ones. "
        "A <em>higher</em> discount rate means future money is heavily discounted. "
        "We recommend using somewhere around 6% for most ReNeM analyses."
    ),
    (
        "o",
        "o",
        "Number of ReNeM projects",
        "dimensionless (integer)",
        "The number of MAR projects in the overall ReNeM program."
    ),
    (
        "a",
        "a",
        "Acres dedicated exclusively to ReNeM",
        "acres",
        "The number of acres of land that are a part of a ReNeM project's infiltration basin, its sediment "
        "retension basin, and/or any conveyance infrastructure built because of a ReNeM project and for "
        "ReNeM's sole use."
    ),
]

st.markdown(make_table(program_rows), unsafe_allow_html=True)

st.divider()

st.header("Project Variables")
st.markdown("""
Project variables capture the costs borne by individual rechargers and the agency for
each project. These are the primary cost inputs to the recharger NPV calculation and can
vary across sites and districts.
""")

project_rows = [
    (
        "MLt",
        "ML<sub>t</sub>",
        "Labor operation and maintenance costs",
        "$ / acre / year",
        "An estimate of the labor costs incurred to undertake appropriate operation and maintenance activities."
    ),
    (
        "MEt",
        "ME<sub>t</sub>",
        "Equipment operation and maintenance costs",
        "$ / project / year",
        "An estimate of annual equipment costs incurred to undertake appropriate operation and "
        "maintenance activities."
    ),
    (
        "OCt",
        "OC<sub>t</sub>",
        "Opportunity cost to land",
        "$ / acre / year",
        "The estimated value of the land dedicated to ReNeM had it been dedicated to some other purpose."
    ),
    (
        "F",
        "F",
        "Project design and construction costs",
        "$ / project (one-time)",
        "The cost of assessing a ReNeM project's feasibility in a particular location, physically "
        "designing the project to address site suitability needs and operational goals, and "
        "constructing the project as designed."
    ),
    (
        "tpcAt",
        "tpcA<sub>t</sub>",
        "Ongoing third party certification costs",
        "$ / project / year",
        "The estimated annual cost to the third party certifier of monitoring the site's instrumentation, "
        "calculating annual infiltration, and reporting on its findings to the program sponsor and participants."
    ),
    (
        "tpcF",
        "tpcF",
        "One-time third party certification costs",
        "$ / project (one-time)",
        "The estimated cost to establish the necessary monitoring for a ReNeM project."
    ),
    (
        "s",
        "s",
        "Baseline payment",
        "$ / project / year",
        "An optional fixed annual payment made by the agency to each participating "
        "recharger, independent of the volume recharged."
    ),
]

st.markdown(make_table(project_rows), unsafe_allow_html=True)

st.divider()

st.header("Resources")

st.markdown("#### Estimating Quantity of Infiltration (Q)")
st.markdown("""
The following resources provide hydrologic data across California to help estimate annual infiltration volumes for your district:
""")
st.page_link(
    "https://ca.water.usgs.gov/projects/reg_hydro/basin-characterization-model.html",
    label="USGS Basin Characterization Model (BCM)",
    icon="🌊",
)
st.caption("USGS regional hydrologic model for California providing historical estimates of recharge, runoff, evapotranspiration, and other water balance components by basin.")
st.page_link(
    "https://www.sciencebase.gov/catalog/item/5f29c62d82cef313ed9edb39",
    label="BCM Data Download",
    icon="📥",
)
st.caption("Download BCM input/output datasets for California, including gridded runoff and recharge estimates.")

st.markdown("#### Estimating Opportunity Cost of Land (OC)")
st.markdown("""
Use agricultural land rental rate data to estimate the opportunity cost of land dedicated to recharge:
""")
st.page_link(
    "https://quickstats.nass.usda.gov/results/E0F5EB36-3313-3D7B-9E7F-E56A3365CF2B#9A9F55D7-E267-38C6-ACB9-DF106291B5A7",
    label="USDA NASS Quick Stats — Irrigated Land Rental Rates",
    icon="🌾",
)
st.caption("USDA National Agricultural Statistics Service data on irrigated land cash rental rates by county. Filter by your county to find a locally appropriate opportunity cost estimate.")

st.divider()

st.header("Note on Stochastic Simulation")
st.markdown("""
California's precipitation is inconsistent, and this inconsistency can impact water availability for recharge at a
ReNeM site. While this CBA tool enables users to model ReNeM's value based on anticipated average annual infiltration,
the timing of water availability over a project's lifespan will also impact ReNeM's value. If more drought years happen
earlier on in a ReNeM project's lifespan, ReNeM's value, as captured in this tool using NPV, will decrease. If years
with higher precipitation happen earlier in a ReNeM project's lifespan, its value will increase.

In this ReNeM CBA tool, a user is given the option of modeling the impact precipitation variability over a project's
lifespan can have on ReNeM's NPV by selecting the "use custom, year-by-year infiltration values" box and populating
the corresponding matrix of values. If this box is selected and the matrix is populated, the tool uses a **stochastic
simulation** to run thousands of different scenarios for the timing of wet and dry water years over a project's lifespan
and what that does to ReNeM's NPV, creates a histogram of the results, then identifies and displays the **95% confidence
interval** for that NPV distribution. This stochastic simulation and corresponding confidence bars will not display if a
user only inputs a single average annual infiltration estimate.
""")

st.divider()

st.header("Note on Pumping Fees")
st.markdown("ReNeM's annual payment to rechargers in the Pajaro Valley is calculated as:")
st.latex(r"\text{Payment}_t = \lambda_t \, Q_t \, C_t")
st.markdown("""
where Q is the volume of water a project infiltrates in any given year, λ is a scaling factor, and C is a
local benchmark for ascertaining the value of water. Because the payment corresponds to the quantity of water
a project infiltrates, it is performance-based. Decisions about where to set the scaling factor and what local
benchmark to use as a proxy for the water's value are essentially policy decisions.

The Pajaro Valley uses the groundwater pumping fee as its local water value benchmark. However, not all districts
that consider developing a ReNeM program will have a groundwater pumping fee; in these cases, a different benchmark
could be used. The key is that an alternative benchmark meaningfully reflects the local value of the recharged water
and that, when plugged into ReNeM's formula, it creates a sufficiently strong incentive for landowners to participate
in ReNeM. Potential alternative benchmarks may include:

- A direct payment rate — a fixed dollar-per-acre-foot rate set by the agency to reflect its valuation of recharged water, without tying the payment to an existing fee structure.
- A water credit — a credit earned per acre-foot recharged that can be applied against future extraction obligations or fees, using the credit's market or assigned value as the benchmark.
""")

# ── Scroll to and flash highlighted row (once per session) ────────────────────
if should_flash_highlight:
    components.html(
        f"""<script>
        (function() {{
            var doc = parent.document;
            var attempts = 0;
            var maxAttempts = 30;
            var interval = setInterval(function() {{
                attempts++;
                var el = doc.getElementById("row-{highlight}");
                if (el) {{
                    clearInterval(interval);
                    el.scrollIntoView({{behavior: "smooth", block: "center"}});
                    // Inject @keyframes once (idempotent — by id). The animation is
                    // then applied as INLINE style on the specific cells, so when
                    // Streamlit re-renders the table on page navigation, the new
                    // cells have no inline style and the animation does not replay.
                    if (!doc.getElementById("renem-flash-keyframes")) {{
                        var ks = doc.createElement("style");
                        ks.id = "renem-flash-keyframes";
                        ks.textContent =
                            "@keyframes renem-flash-row{{" +
                            "0%{{background-color:rgba(255,235,59,0.9)}}" +
                            "100%{{background-color:transparent}}" +
                            "}}";
                        doc.head.appendChild(ks);
                    }}
                    var cells = el.querySelectorAll("td");
                    for (var i = 0; i < cells.length; i++) {{
                        cells[i].style.animation = "renem-flash-row 1.5s ease-out forwards";
                    }}
                }} else if (attempts >= maxAttempts) {{
                    clearInterval(interval);
                }}
            }}, 150);
        }})();
        </script>""",
        height=0
    )

# ── Scroll to section heading (once per session) ──────────────────────────────
if should_flash_section:
    _section_text = {
        "pumping-fees": "Note on Pumping Fees",
    }.get(section, "")
    if _section_text:
        components.html(
            f"""<script>
            (function() {{
                var doc = parent.document;
                var attempts = 0;
                var maxAttempts = 30;
                var interval = setInterval(function() {{
                    attempts++;
                    var headings = doc.querySelectorAll("h1, h2, h3");
                    for (var i = 0; i < headings.length; i++) {{
                        if (headings[i].textContent.trim() === "{_section_text}") {{
                            clearInterval(interval);
                            headings[i].scrollIntoView({{behavior: "smooth", block: "start"}});
                            return;
                        }}
                    }}
                    if (attempts >= maxAttempts) clearInterval(interval);
                }}, 150);
            }})();
            </script>""",
            height=0
        )
