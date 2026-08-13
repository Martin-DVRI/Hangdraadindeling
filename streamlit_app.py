"""Streamlit-pagina: OSI-hangdraadindeling gecombineerd met kabelzakking."""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from hangdraadmodel import (
    MAX_HANGER_SPACING_M,
    MIN_HANGER_LENGTH_M,
    hanger_positions_field_2,
    hanger_positions_field_3,
    hanger_positions_standard_field,
    hanger_rows,
    linear_height,
    solve_catenary,
)


HERE = Path(__file__).resolve().parent

st.set_page_config(page_title="Hangdraadindeling en -lengte", layout="wide")
st.title("Hangdraadindeling en -lengte")
st.caption(
    "B1 zonder Y-draden. De hangdraadlengtes volgen uit de draagkabelkromme "
    "en de rechte rijdraad bij 10 Â°C."
)

situation = st.radio(
    "Kies de situatie",
    ["Standaardveld - Ã©Ã©n net", "OSI over 4 velden - twee netten"],
    horizontal=True,
)

with st.expander("Uitgangspunten uit de voorschriften", expanded=False):
    st.markdown(
        """
        - hangdraadafstand maximaal **7,0 m** (ISV00026, eis 134);
        - kortste hangdraad minimaal **0,5 m** (eis 135);
        - draagkabeltrekkracht **10,8 kN bij 10 Â°C** (eis 117 / OVS00024-5.1);
        - de rijdraad heeft bij 10 Â°C geen doorhang of kattenrug; bij hoogteverschil
          wordt daarom een rechte lijn met constante helling gebruikt (eis 122).

        De kettinglijn is exact voor een gelijkmatig verdeelde last volgens het gekozen
        model. De standaardwaarde 30,56 N/m uit de eerdere pagina is 13,12 N/m
        draagkabel plus 17,44 N/m voor de dubbele rijdraad. Hangdraden, klemmen,
        wind, ijs, elasticiteit en puntlastkarakter van de rijdraad zijn niet meegenomen.
        """
    )

left, right = st.columns([1, 1])
with left:
    st.subheader("Veldlengte")
    if situation == "Standaardveld - Ã©Ã©n net":
        standard_span = st.number_input(
            "Veldlengte [m]", min_value=5.5, value=50.0, step=0.5
        )
    else:
        span_2 = st.number_input(
            "Veldlengte veld 2 [m]", min_value=10.0, value=50.0, step=0.5
        )
        span_3 = st.number_input(
            "Veldlengte veld 3 [m]", min_value=10.0, value=50.0, step=0.5
        )

with right:
    st.subheader("Geometrie bij de steunpunten")
    contact_left = st.number_input(
        "Rijdraadhoogte links [m]", min_value=0.1, value=5.50, step=0.05
    )
    contact_right = st.number_input(
        "Rijdraadhoogte rechts [m]", min_value=0.1, value=5.50, step=0.05
    )
    system_left = st.number_input(
        "Systeemhoogte links [m]", min_value=0.1, value=3.00, step=0.05
    )
    system_right = st.number_input(
        "Systeemhoogte rechts [m]", min_value=0.1, value=3.00, step=0.05
    )

with st.expander("Kabelbelasting en weergave", expanded=False):
    load_col, tension_col, decimals_col = st.columns(3)
    with load_col:
        line_load = st.number_input(
            "Verticale lijnlast q [N/m]", min_value=0.01, value=30.56, step=0.1
        )
    with tension_col:
        horizontal_tension = st.number_input(
            "Horizontale trekkracht H [N]",
            min_value=1.0,
            value=10800.0,
            step=100.0,
        )
    with decimals_col:
        decimals = st.number_input(
            "Decimalen in tabel", min_value=2, max_value=4, value=3, step=1
        )

if situation == "OSI over 4 velden - twee netten":
    image_path = HERE / "OSI_B1+_4velden.jpeg"
    if image_path.exists():
        st.image(str(image_path), caption="Aangeleverde OSI-indeling")


def show_field(
    field_name: str,
    span: float,
    position_function,
) -> None:
    """Bereken en toon Ã©Ã©n veld."""

    carrier_left = contact_left + system_left
    carrier_right = contact_right + system_right
    cable = solve_catenary(
        span,
        carrier_left,
        carrier_right,
        horizontal_tension,
        line_load,
    )
    positions = position_function(span)
    rows = hanger_rows(positions, cable, contact_left, contact_right)
    table = pd.DataFrame(rows)

    minimum_hanger = float(table["Hangdraadlengte [m]"].min())
    maximum_spacing = float(table["Afstand vanaf vorige maat [m]"].max())
    straight_carrier_at_lowest = linear_height(
        cable.lowest_x, span, carrier_left, carrier_right
    )
    sag = straight_carrier_at_lowest - cable.lowest_y

    st.subheader(field_name)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Grootste maatstap", f"{maximum_spacing:.3f} m")
    m2.metric("Kortste hangdraad", f"{minimum_hanger:.3f} m")
    m3.metric("Maximale zakking draagkabel", f"{sag:.3f} m")
    m4.metric("Berekende draagkabellengte", f"{cable.cable_length:.3f} m")

    problems = []
    if maximum_spacing > MAX_HANGER_SPACING_M + 1e-9:
        problems.append("de maximale maatstap is groter dan 7,0 m")
    if minimum_hanger < MIN_HANGER_LENGTH_M - 1e-9:
        problems.append("de kortste hangdraad is kleiner dan 0,5 m")
    if minimum_hanger <= 0:
        problems.append("draagkabel en rijdraad kruisen in dit model")
    if problems:
        st.error("Niet akkoord: " + "; ".join(problems) + ".")
    else:
        st.success("Voldoet in dit model aan de grenswaarden van 7,0 m en 0,5 m.")

    x_values = [span * index / 500 for index in range(501)]
    carrier_values = [cable.height(x) for x in x_values]
    contact_values = [
        linear_height(x, span, contact_left, contact_right) for x in x_values
    ]

    colors = {
        "Enkel net": "#1565c0",
        "Continu net": "#1565c0",
        "Gestippeld net": "#d32f2f",
    }
    curve_data = pd.DataFrame(
        {
            "x": x_values + x_values,
            "y": carrier_values + contact_values,
            "onderdeel": ["Draagkabel"] * len(x_values)
            + ["Rijdraad bij 10 Â°C"] * len(x_values),
        }
    )
    hanger_data = []
    for network, network_positions in positions.items():
        for x in network_positions:
            y_contact = linear_height(x, span, contact_left, contact_right)
            y_carrier = cable.height(x)
            hanger_data.append(
                {
                    "x": x,
                    "y_start": y_contact,
                    "y_end": y_carrier,
                    "net": network,
                    "lengte": y_carrier - y_contact,
                }
            )
    line_chart = (
        alt.Chart(curve_data)
        .mark_line(strokeWidth=2)
        .encode(
            x=alt.X("x:Q", title="Positie vanaf veldbegin [m]"),
            y=alt.Y("y:Q", title="Hoogte [m]", scale=alt.Scale(zero=False)),
            color=alt.Color(
                "onderdeel:N",
                title="Onderdeel",
                scale=alt.Scale(
                    domain=["Draagkabel", "Rijdraad bij 10 Â°C"],
                    range=["#111111", "#777777"],
                ),
            ),
            tooltip=[
                alt.Tooltip("onderdeel:N", title="Onderdeel"),
                alt.Tooltip("x:Q", title="Positie [m]", format=".3f"),
                alt.Tooltip("y:Q", title="Hoogte [m]", format=".3f"),
            ],
        )
    )
    hanger_chart = (
        alt.Chart(pd.DataFrame(hanger_data))
        .mark_rule(strokeWidth=1.5)
        .encode(
            x="x:Q",
            y=alt.Y("y_start:Q"),
            y2="y_end:Q",
            color=alt.Color(
                "net:N",
                title="Net",
                scale=alt.Scale(domain=list(positions), range=[colors[name] for name in positions]),
            ),
            strokeDash=alt.StrokeDash("net:N", title="Net"),
            tooltip=[
                alt.Tooltip("net:N", title="Net"),
                alt.Tooltip("x:Q", title="Positie [m]", format=".3f"),
                alt.Tooltip("lengte:Q", title="Lengte [m]", format=".3f"),
            ],
        )
    )
    lowest_point = (
        alt.Chart(
            pd.DataFrame(
                [{"x": cable.lowest_x, "y": cable.lowest_y}]
            )
        )
        .mark_point(color="black", filled=True, size=70)
        .encode(
            x="x:Q",
            y="y:Q",
            tooltip=[
                alt.Tooltip("x:Q", title="Positie [m]", format=".3f"),
                alt.Tooltip("y:Q", title="Hoogte [m]", format=".3f"),
            ],
        )
    )
    chart = (
        alt.layer(line_chart, hanger_chart, lowest_point)
        .resolve_scale(color="independent")
        .properties(title=f"{field_name}: langsprofiel", height=420)
        .interactive()
    )
    st.altair_chart(chart, width="stretch")

    display_columns = [
        "Net",
        "Hangdraad",
        "Positie vanaf veldbegin [m]",
        "Afstand vanaf vorige maat [m]",
        "Hangdraadlengte [m]",
        "Afstand <= 7 m",
        "Lengte >= 0,5 m",
    ]
    st.dataframe(
        table[display_columns].style.format(
            {
                "Positie vanaf veldbegin [m]": f"{{:.{decimals}f}}",
                "Afstand vanaf vorige maat [m]": f"{{:.{decimals}f}}",
                "Hangdraadlengte [m]": f"{{:.{decimals}f}}",
            }
        ),
        width="stretch",
        hide_index=True,
    )
    st.download_button(
        f"Download {field_name.lower()} als CSV",
        table.to_csv(index=False, decimal=",", sep=";").encode("utf-8-sig"),
        file_name=f"{field_name.lower().replace(' ', '_')}_hangdraden.csv",
        mime="text/csv",
    )


if situation == "Standaardveld - Ã©Ã©n net":
    show_field("Standaardveld", standard_span, hanger_positions_standard_field)
else:
    tab_2, tab_3 = st.tabs(["Veld 2", "Veld 3"])
    with tab_2:
        show_field("Veld 2", span_2, hanger_positions_field_2)
    with tab_3:
        show_field("Veld 3", span_3, hanger_positions_field_3)

st.info(
    "Dit is een geometrische hulpmiddelberekening, geen vervanging van een projectspecifiek "
    "bovenleidingontwerp. Controleer onder meer veldlengte, boogstraal, windgebied, "
    "temperatuur, rijdraadhoogte en systeemhoogte volgens de geldende ontwerpstukken."
)
