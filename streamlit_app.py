import streamlit as st
from site_status import render_site_banner

st.set_page_config(
    page_title="Harrison Cross Country",
    page_icon="🏃",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --banner-h: 3.8rem;
    }

    .site-wide-banner {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        z-index: 2147483000;
        box-sizing: border-box;
        width: 100%;
        margin: 0;
        padding: 0.9rem clamp(1rem, 4vw, 4rem);
        border-bottom: 5px solid #F58220;
        background: #102A43;
        color: #FFFFFF;
        font-size: clamp(1rem, 1.4vw, 1.2rem);
        font-weight: 800;
        line-height: 1.4;
        text-align: center;
        overflow-wrap: anywhere;
    }

    [data-testid="stElementContainer"]:has(.site-wide-banner) {
        position: static;
        height: 0;
        margin: 0;
    }

    body:has(.site-wide-banner) .stApp {
        box-sizing: border-box;
        padding-top: var(--banner-h);
    }

    body:has(.site-wide-banner) [data-testid="stHeader"] {
        top: var(--banner-h) !important;
    }

    body:has(.site-wide-banner) [data-testid="stSidebar"] {
        top: var(--banner-h) !important;
        height: calc(100vh - var(--banner-h)) !important;
        height: calc(100dvh - var(--banner-h)) !important;
    }

    body:has(.site-wide-banner) [data-testid="collapsedControl"],
    body:has(.site-wide-banner) [data-testid="stSidebarCollapsedControl"] {
        top: calc(var(--banner-h) + 1.5rem) !important;
    }

    .stApp {
        color: #102A43;
        background:
            linear-gradient(135deg, rgba(245, 130, 32, 0.04), rgba(16, 42, 67, 0.04)),
            rgba(255, 255, 255, 0.03);
    }

    [data-testid="stSidebar"] {
        position: fixed !important;
        left: 0 !important;
        top: 0 !important;
        bottom: 0 !important;
        width: 21rem !important;
        min-width: 21rem !important;
        max-width: 21rem !important;
        height: 100vh !important;
        height: 100dvh !important;
        overflow-y: auto !important;
        overscroll-behavior: contain;
        background: #193954;
        border-top: 8px solid rgba(245, 130, 32, 0.95);
        border-right: 1px solid rgba(255, 255, 255, 0.08);
    }

    [data-testid="stSidebar"]:is([aria-expanded="false"], [data-collapsed="true"]) {
        transform: translateX(-100%) !important;
        visibility: hidden !important;
        pointer-events: none !important;
    }

    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"] {
        display: flex !important;
        position: fixed !important;
        top: 1.5rem !important;
        left: 1rem !important;
        z-index: 10000 !important;
    }

    [data-testid="collapsedControl"],
    [data-testid="stSidebarCollapsedControl"] {
        display: flex !important;
        width: 4rem !important;
        height: 4rem !important;
        align-items: center;
        justify-content: center;
    }

    [data-testid="collapsedControl"] button,
    [data-testid="stSidebarCollapsedControl"] button,
    button[data-testid="stExpandSidebarButton"],
    [data-testid="collapsedControl"] button[aria-label*="Expand"] {
        box-sizing: border-box !important;
        width: 5rem !important;
        height: 3rem !important;
        min-width: 5rem !important;
        min-height: 3rem !important;
        padding: 0.5rem !important;
        align-items: center;
        justify-content: center;
        border: 2px solid rgba(255, 255, 255, 0.8) !important;
        border-radius: 0.65rem !important;
        background: #F58220 !important;
        box-shadow:
            0 0 0 4px #193954,
            0 2px 8px rgba(16, 42, 67, 0.3) !important;
        color: #102A43 !important;
    }

    button[data-testid="stExpandSidebarButton"]::after,
    [data-testid="collapsedControl"] button[aria-label*="Expand"]::after {
        content: " MENU";
        margin-left: 0.25rem;
        font-size: 0.7rem;
        font-weight: 900;
        letter-spacing: 0.04em;
    }

    [data-testid="collapsedControl"]:hover,
    [data-testid="collapsedControl"] button:hover,
    [data-testid="stSidebarCollapsedControl"] button:hover,
    button[data-testid="stExpandSidebarButton"]:hover,
    [data-testid="collapsedControl"] button[aria-label*="Expand"]:hover {
        background: #FFB15C !important;
    }

    [data-testid="collapsedControl"]:focus-visible,
    [data-testid="collapsedControl"] button:focus-visible,
    [data-testid="stSidebarCollapsedControl"] button:focus-visible,
    button[data-testid="stExpandSidebarButton"]:focus-visible,
    [data-testid="collapsedControl"] button[aria-label*="Expand"]:focus-visible,
    [data-testid="stSidebar"] [data-testid="stSidebarHeader"] button:focus-visible {
        outline: 3px solid #102A43 !important;
        outline-offset: 2px;
    }

    [data-testid="stSidebarCollapsedControl"] button svg,
    button[data-testid="stExpandSidebarButton"] svg,
    [data-testid="collapsedControl"] button[aria-label*="Expand"] svg {
        width: 1.6rem !important;
        height: 1.6rem !important;
        stroke-width: 2.5;
    }

    [data-testid="stSidebar"] [data-testid="stSidebarHeader"] button {
        min-width: 2.75rem !important;
        min-height: 2.75rem !important;
        border: 2px solid rgba(255, 255, 255, 0.8) !important;
        border-radius: 0.65rem !important;
        background: #F58220 !important;
        box-shadow: 0 2px 8px rgba(16, 42, 67, 0.3) !important;
        color: #102A43 !important;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] a {
        color: #FFFFFF;
    }

    [data-testid="stSidebar"] h1 {
        box-sizing: border-box;
        width: 100%;
        color: #FFFFFF;
        font-family: Impact, "Arial Black", Haettenschweiler, sans-serif;
        font-size: clamp(1.2rem, 2.4vw, 1.7rem);
        font-weight: 900;
        font-style: italic;
        letter-spacing: 0.045em;
        line-height: 1.05;
        text-transform: uppercase;
        text-align: center;
        -webkit-text-stroke: 0.35px rgba(255, 177, 92, 0.9);
        text-shadow:
            2px 2px 0 #B94E00,
            4px 4px 0 rgba(16, 42, 67, 0.55),
            0 6px 14px rgba(0, 0, 0, 0.35);
        margin-bottom: 1rem;
        padding-bottom: 0.65rem;
        border-bottom: 3px solid #F58220;
    }

    [data-testid="stSidebarNavLink"] {
        display: flex;
        align-items: center;
        width: calc(100% - 0.6rem);
        padding: 0.55rem 0.8rem;
        margin: 0.2rem 0.3rem;
        border-radius: 0.7rem;
        line-height: 1.2;
        background: rgba(255, 255, 255, 0.15);
        border: 1px solid rgba(255, 255, 255, 0.15);
    }

    [data-testid="stSidebarNavLink"]:hover {
        background: rgba(255, 255, 255, 0.2);
        border-color: rgba(255, 255, 255, 0.2);
    }

    [data-testid="stSidebarNavLink"] > div,
    [data-testid="stSidebarNavLink"] > span {
        display: flex;
        align-items: center;
        width: 100%;
        text-align: left;
    }

    [data-testid="stSidebarNavLink"] svg {
        margin-right: 0.55rem;
        flex-shrink: 0;
        opacity: 0.9;
    }

    [data-testid="stSidebar"] [data-testid="stImage"] {
        display: block !important;
        width: 225px !important;
        max-width: calc(100% - 1rem) !important;
        margin: 0 auto -2rem !important;
        padding: 0;
        background: transparent;
    }

    [data-testid="stSidebar"] [data-testid="stImage"] button,
    [data-testid="stSidebar"] [data-testid="stImage"] [data-testid="stImageToolbar"] {
        display: none !important;
    }

    [data-testid="stSidebar"] hr {
        border-color: #F58220;
        opacity: 0.75;
    }

    [data-testid="stAppViewContainer"] [data-testid="stMainBlockContainer"] {
        box-sizing: border-box;
        width: min(1200px, calc(100% - 6rem));
        max-width: none;
        margin-inline: auto;
        padding: 3rem 3rem 3rem;
        background: rgba(255, 255, 255, 0.18);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-top: 10px solid #F58220;
        border-left: 8px solid #F58220;
        border-right: 4px solid #193954;
        border-radius: 1rem;
    }

    @media (min-width: 769px) {
        html[data-hxc-sidebar="open"]
        [data-testid="stAppViewContainer"] [data-testid="stMainBlockContainer"]:not(:has(.home-hero)) {
            box-sizing: border-box !important;
            width: min(1200px, calc(100vw - 24rem)) !important;
            max-width: none !important;
            margin-left: 21rem !important;
            margin-right: 3rem !important;
        }

        html[data-hxc-sidebar="closed"]
        [data-testid="stAppViewContainer"] [data-testid="stMainBlockContainer"]:not(:has(.home-hero)) {
            box-sizing: border-box !important;
            width: min(1200px, calc(100vw - 6rem)) !important;
            max-width: none !important;
            margin-left: auto !important;
            margin-right: auto !important;
        }
    }

    [data-testid="stAppViewContainer"],
    [data-testid="stHeader"] {
        background: transparent;
    }

    h1, h2, h3 {
        color: #102A43;
    }

    :is(.main, [data-testid="stMain"]) h1 {
        padding: 0 0 0.6rem;
        border-bottom: 8px solid #F58220;
    }

    :is(.main, [data-testid="stMain"]) h2 {
        padding: 0.65rem 0.9rem;
        color: #102A43;
        border: 0;
        border-left: 6px solid #F58220;
        border-bottom: 2px solid #193954;
        border-radius: 0.2rem;
        background: rgba(245, 130, 32, 0.08);
    }

    :is(.main, [data-testid="stMain"]) hr {
        border-top: 2px dashed #F58220;
        opacity: 1;
    }

    div[data-testid="stTextInput"] [data-baseweb="input"] {
        min-height: 3rem;
        border: 1px solid rgba(25, 57, 84, 0.45);
        border-radius: 0.65rem;
        background: rgba(255, 248, 239, 0.72);
    }

    div[data-testid="stTextInput"] [data-baseweb="input"]:focus-within {
        border-color: #F58220;
        outline: 2px solid rgba(245, 130, 32, 0.2);
    }

    div[data-testid="stTextInput"] [data-baseweb="input"] input {
        border: 0;
        box-shadow: none;
        background: transparent;
    }

    div[data-testid="stSelectbox"] > div > div {
        border: 2px solid #F58220;
        border-radius: 0.65rem;
        background: rgba(255, 248, 239, 0.94);
    }

    div[data-testid="stMetric"] {
        padding: 1rem 1.1rem;
        border: 1px solid rgba(25, 57, 84, 0.18);
        border-left: 6px solid #F58220;
        border-radius: 0.7rem;
        background: rgba(255, 248, 239, 0.88);
    }

    div[data-testid="stDataFrame"],
    div[data-testid="stTable"] {
        border: 2px solid #193954;
        border-top: 6px solid #F58220;
        border-radius: 0.65rem;
        overflow: hidden;
    }

    div[data-testid="stDataFrame"] [role="gridcell"],
    div[data-testid="stDataFrame"] [role="columnheader"],
    div[data-testid="stDataFrame"] [role="gridcell"] *,
    div[data-testid="stDataFrame"] [role="columnheader"] *,
    div[data-testid="stTable"] th,
    div[data-testid="stTable"] td,
    div[data-testid="stTable"] th *,
    div[data-testid="stTable"] td * {
        text-align: left !important;
        justify-content: flex-start !important;
    }

    input[type="radio"],
    input[type="checkbox"] {
        accent-color: #F58220;
    }

    :is(.main, [data-testid="stMain"]) a {
        color: #102A43;
    }

    :is(.main, [data-testid="stMain"]) a:hover {
        color: #B94E00;
    }

    [data-testid="stSidebar"] a[aria-current="page"] {
        color: #102A43;
        background: #F58220;
        border-left: 5px solid #FFB15C;
        border-radius: 0.35rem;
    }

    div.stButton > button {
        color: #102A43;
        border: 1px solid rgba(25, 57, 84, 0.35);
        background: rgba(255, 255, 255, 0.35);
        justify-content: flex-start;
        text-align: left;
    }

    div.stButton > button:hover {
        color: #102A43;
        border-color: rgba(245, 130, 32, 0.8);
        background: rgba(245, 130, 32, 0.12);
    }

    div.stButton > button:focus-visible {
        outline: 2px solid #F58220;
    }

    @media (max-width: 768px) {
        [data-testid="stAppViewContainer"] > .main {
            padding: 0 !important;
            margin: 0 !important;
        }

        [data-testid="stAppViewContainer"] > .main .block-container:not(:has(.home-hero)),
        [data-testid="stAppViewContainer"] > .main [data-testid="stMainBlockContainer"]:not(:has(.home-hero)) {
            box-sizing: border-box;
            width: 100% !important;
            max-width: none !important;
            margin: 0 !important;
            padding: 0.35rem 0.5rem 1rem !important;
            border-top-width: 5px;
            border-right: 0 !important;
            border-left: 0 !important;
            border-radius: 0.5rem;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.html(
    """
    <script>
    if (!window.harrisonSidebarHandler) {
        window.harrisonSidebarHandler = true;
        document.addEventListener("click", (event) => {
            const navLink = event.target.closest(
                '[data-testid="stSidebarNavLink"]'
            );
            if (!navLink) {
                return;
            }

            window.setTimeout(() => {
                if (document.documentElement.dataset.hxcSidebar !== "open") {
                    return;
                }
                const sidebar = document.querySelector('[data-testid="stSidebar"]');
                const closeButton =
                    sidebar?.querySelector('[data-testid="stSidebarHeader"] button') ||
                    sidebar?.querySelector('[data-testid="stSidebarCollapseButton"] button');
                closeButton?.click();
            }, 100);
        });
    }

    // Measure whether the sidebar is actually visible instead of trusting any
    // Streamlit attribute (aria-expanded, data-collapsed, ...), which changes
    // between releases. CSS keys off html[data-hxc-sidebar="open|closed"].
    if (!window.harrisonSidebarState) {
        window.harrisonSidebarState = true;
        const syncSidebarState = () => {
            const sidebar = document.querySelector('[data-testid="stSidebar"]');
            let state = "closed";
            if (sidebar) {
                const rect = sidebar.getBoundingClientRect();
                const hidden = getComputedStyle(sidebar).visibility === "hidden";
                if (!hidden && rect.width > 40 && rect.right > 40) {
                    state = "open";
                }
            }
            if (document.documentElement.dataset.hxcSidebar !== state) {
                document.documentElement.dataset.hxcSidebar = state;
            }
        };
        window.addEventListener("resize", syncSidebarState);
        window.addEventListener("load", syncSidebarState);
        document.addEventListener("transitionend", syncSidebarState, true);
        document.addEventListener("click", () => window.setTimeout(syncSidebarState, 350), true);
        new MutationObserver(syncSidebarState).observe(document.body, {
            childList: true,
            subtree: true,
            attributes: true,
            attributeFilter: ["aria-expanded", "data-collapsed", "class", "style"],
        });
        window.setInterval(syncSidebarState, 500);
        syncSidebarState();
    }

    if (!window.harrisonBannerSync) {
        window.harrisonBannerSync = true;
        let bannerFrame = null;
        const syncBannerHeight = () => {
            bannerFrame = null;
            const banner = document.querySelector(".site-wide-banner");
            const height = banner ? banner.getBoundingClientRect().height : 0;
            if (height > 0) {
                document.documentElement.style.setProperty(
                    "--banner-h",
                    height + "px"
                );
            } else {
                document.documentElement.style.removeProperty("--banner-h");
            }
        };
        const queueBannerSync = () => {
            if (bannerFrame === null) {
                bannerFrame = window.requestAnimationFrame(syncBannerHeight);
            }
        };
        window.addEventListener("resize", queueBannerSync);
        window.addEventListener("load", queueBannerSync);
        new MutationObserver(queueBannerSync).observe(document.body, {
            childList: true,
            subtree: true,
        });
        queueBannerSync();
    }
    </script>
    """,
    unsafe_allow_javascript=True,
)

render_site_banner()

# PAGES
HOMEPAGE = st.Page("Pages/1_home.py", title="Home", icon="🏠", default=True)
RECORDSPAGE = st.Page("Pages/2_records.py", title="All-Time Records", icon="🏆")
ATHLETESPAGE = st.Page("Pages/3_athletes.py", title="Athlete Directory", icon="🏃")
YEARSPAGE = st.Page("Pages/4_team_data.py", title="Team Data", icon="🗓")
EVENTSPAGE = st.Page("Pages/5_meets.py", title="Meets & Events", icon="🏅")
DATAPAGE = st.Page(
    "Pages/6_data_interactive.py",
    title="Data Interactive",
    icon="📊",
)
NEWSPAGE = st.Page("Pages/8_news.py", title="News", icon="📰")
ADMINPAGE = st.Page("Pages/6_admin.py", title="Admin Portal", icon="🔑", visibility="hidden")
BUGREPORTPAGE = st.Page(
    "Pages/7_report_a_bug.py",
    title="Report a Bug or Suggest a Feature",
    icon="🐞",
    visibility="hidden",
)

st.sidebar.title("Harrison Cross Country")
st.sidebar.image("Images/raiders_logo.png", width=225)
st.sidebar.markdown("---")
pg = st.sidebar.page_link(HOMEPAGE)
st.sidebar.page_link(RECORDSPAGE)
st.sidebar.page_link(ATHLETESPAGE)
st.sidebar.page_link(YEARSPAGE)
st.sidebar.page_link(EVENTSPAGE)
st.sidebar.page_link(DATAPAGE)
st.sidebar.page_link(NEWSPAGE)
st.sidebar.markdown("---")
st.sidebar.page_link(BUGREPORTPAGE)
st.sidebar.page_link(ADMINPAGE)

pg = st.navigation(
    [
        HOMEPAGE,
        RECORDSPAGE,
        ATHLETESPAGE,
        YEARSPAGE,
        EVENTSPAGE,
        DATAPAGE,
        NEWSPAGE,
        BUGREPORTPAGE,
        ADMINPAGE,
    ],
    position="hidden",
)

pg.run()