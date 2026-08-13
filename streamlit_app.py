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
    y_wire_suspension_selector,
)


HERE = Path(__file__).resolve().parent

CABLE_PRESETS = {
    "Draagkabel bij 10 °C": (10800.0, 13.12),
    "Draagkabel bij -20 °C": (17300.0, 13.12),
    "Draagkabel belast B1-net bij 10 °C": (10800.0, 30.56),
    "Versterkingsleiding (VL) bij 10 °C": (6500.0, 13.12),
    "Versterkingsleiding (VL) bij -20 °C": (13500.0, 13.12),
    "Rijdraad 2x100 mm² bij 10 °C": (20000.0, 17.44),
}

st.set_page_config(page_title="Hangdraadindeling en -lengte", layout="wide")
st.title("Hangdraadindeling en -lengte")
st.caption(
    "B1 met of zonder Y-draad. De hangdraadlengtes volgen uit de kabelkrommen "
    "en de rechte rijdraad bij 10 °C."
)

situation = st.radio(
    "Kies de situatie",
    [
        "Standaardveld - één net",
        "OSI over 4 velden - twee netten",
        "Alleen kabelzakking",
    ],
    horizontal=True,
)

with st.expander("Uitgangspunten uit de voorschriften", expanded=False):
    st.markdown(
        """
        - hangdraadafstand maximaal **7,0 m** (ISV00026, eis 134);
        - kortste hangdraad minimaal **0,5 m** (eis 135);
        - draagkabeltrekkracht **10,8 kN bij 10 °C** (eis 117 / OVS00024-5.1);
        - de rijdraad heeft bij 10 °C geen doorhang of kattenrug; bij hoogteverschil
          wordt daarom een rechte lijn met constante helling gebruikt (eis 122).
        - zonder Y-draad ligt de eerste hangdraad op **2,5 m** (eis 138);
        - met Y-draad ligt de eerste hangdraad op **3,5 m bij een trekpijp** en
          **2,5 m bij een drukpijp** (eisen 136 en 137);
        - de Y-draad is **16 of 18 m**, symmetrisch en voorgespannen op
          **1,2 kN bij 10 °C** (eisen 124 en 125).

        De kettinglijn is exact voor een gelijkmatig verdeelde last volgens het gekozen
        model. De standaardwaarde 30,56 N/m uit de eerdere pagina is 13,12 N/m
        draagkabel plus 17,44 N/m voor de dubbele rijdraad. Hangdraden, klemmen,
        wind, ijs, elasticiteit en puntlastkarakter van de rijdraad zijn niet meegenomen.
        """
    )
    st.markdown("**Standaardwaarden uit de oorspronkelijke rekentabel**")
    preset_table = pd.DataFrame(
        [
            {
                "Kabelsituatie": name,
                "Horizontale trekkracht H [N]": values[0],
                "Verticale lijnlast q [N/m]": values[1],
            }
            for name, values in CABLE_PRESETS.items()
        ]
    )
    st.dataframe(
        preset_table.style.format(
            {
                "Horizontale trekkracht H [N]": "{:.0f}",
                "Verticale lijnlast q [N/m]": "{:.2f}",
            }
        ),
        width="stretch",
        hide_index=True,
    )
    st.caption(
        "De lijnlasten zijn overgenomen uit de oorspronkelijke tabel en zijn "
        "rekenwaarden. Controleer ze voor het toegepaste kabeltype en belastingsgeval."
    )

with_y_wire = False
y_wire_length = 16.0
first_hanger_offset = 2.5

left, right = st.columns([1, 1])
with left:
    st.subheader("Veldlengte")
    if situation == "Standaardveld - één net":
        y_variant = st.radio(
            "Uitvoering standaardveld",
            ["Zonder Y-draad", "Met Y-draad"],
            horizontal=True,
        )
        with_y_wire = y_variant == "Met Y-draad"
        if with_y_wire:
            construction = st.radio(
                "Constructie bij de zijwaartse",
                ["Trekpijp", "Drukpijp"],
                horizontal=True,
            )
            first_hanger_offset = 3.5 if construction == "Trekpijp" else 2.5
            y_wire_length = float(
                st.selectbox(
                    "Y-draadlengte [m]",
                    [16, 18],
                    help=(
                        "16 m bij een draagkabelsteunpunt onder de balk of een "
                        "constructiehoogte < 0,5 m; 18 m bij een steunpunt op een "
                        "balk met constructiehoogte van 0,5 t/m 1,5 m."
                    ),
                )
            )
        standard_span = st.number_input(
            "Veldlengte [m]",
            min_value=y_wire_length if with_y_wire else 5.5,
            value=50.0,
            step=0.5,
        )
        standard_positions = hanger_positions_standard_field(
            standard_span, first_hanger_offset
        )
        st.metric("Aantal hangdraden", len(standard_positions["Enkel net"]))
    elif situation == "OSI over 4 velden - twee netten":
        span_2 = st.number_input(
            "Veldlengte veld 2 [m]", min_value=10.0, value=50.0, step=0.5
        )
        positions_2 = hanger_positions_field_2(span_2)
        st.caption(
            "Aantal hangdraden veld 2: "
            f"continu {len(positions_2['Continu net'])}, "
            f"gestippeld {len(positions_2['Gestippeld net'])}, "
            f"totaal {sum(map(len, positions_2.values()))}."
        )
        span_3 = st.number_input(
            "Veldlengte veld 3 [m]", min_value=10.0, value=50.0, step=0.5
        )
        positions_3 = hanger_positions_field_3(span_3)
        st.caption(
            "Aantal hangdraden veld 3: "
            f"continu {len(positions_3['Continu net'])}, "
            f"gestippeld {len(positions_3['Gestippeld net'])}, "
            f"totaal {sum(map(len, positions_3.values()))}."
        )
    else:
        cable_preset = st.selectbox("Kabelsituatie", list(CABLE_PRESETS))
        sag_span = st.number_input(
            "Veldlengte [m]", min_value=0.5, value=50.0, step=0.5
        )

with right:
    if situation == "Alleen kabelzakking":
        st.subheader("Hoogte bij de steunpunten")
        sag_left_height = st.number_input(
            "Kabelhoogte links [m]", value=8.50, step=0.05
        )
        sag_right_height = st.number_input(
            "Kabelhoogte rechts [m]", value=8.50, step=0.05
        )
    else:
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

if situation == "Alleen kabelzakking":
    default_tension, default_line_load = CABLE_PRESETS[cable_preset]
    load_widget_key = f"sag_load_{cable_preset}"
    tension_widget_key = f"sag_tension_{cable_preset}"
else:
    default_tension, default_line_load = 10800.0, 30.56
    load_widget_key = "field_line_load"
    tension_widget_key = "field_tension"

with st.expander("Kabelbelasting en weergave", expanded=False):
    load_col, tension_col, decimals_col = st.columns(3)
    with load_col:
        line_load = st.number_input(
            "Verticale lijnlast q [N/m]",
            min_value=0.01,
            value=default_line_load,
            step=0.1,
            key=load_widget_key,
        )
    with tension_col:
        horizontal_tension = st.number_input(
            "Horizontale trekkracht H [N]",
            min_value=1.0,
            value=default_tension,
            step=100.0,
            key=tension_widget_key,
        )
    with decimals_col:
        decimals = st.number_input(
            "Decimalen in tabel", min_value=2, max_value=4, value=3, step=1
        )
    if with_y_wire:
        y_tension_col, y_load_col = st.columns(2)
        with y_tension_col:
            y_wire_tension = st.number_input(
                "Horizontale trekkracht Y-draad [N]",
                min_value=1.0,
                value=1200.0,
                step=50.0,
            )
        with y_load_col:
            y_wire_line_load = st.number_input(
                "Equivalente lijnlast Y-draad [N/m]",
                min_value=0.01,
                value=19.60,
                step=0.10,
                help=(
                    "Benadering van Y-draadgewicht plus de via hangdraden "
                    "overgedragen rijdraadbelasting. Controleer projectspecifiek."
                ),
            )

with st.expander("Grafiekkleuren", expanded=False):
    color_1, color_2, color_3 = st.columns(3)
    with color_1:
        carrier_color = st.color_picker("Draagkabel / gekozen kabel", "#D4A900")
    with color_2:
        contact_color = st.color_picker("Rijdraad", "#90A4AE")
    with color_3:
        y_wire_color = st.color_picker("Y-draad", "#FF8F00")

if situation == "OSI over 4 velden - twee netten":
    image_path = HERE / "OSI_B1+_4velden.jpeg"
    if image_path.exists():
        st.image(str(image_path), caption="Aangeleverde OSI-indeling")


def show_field(
    field_name: str,
    span: float,
    positions: dict[str, list[float]],
    use_y_wire: bool = False,
) -> None:
    """Bereken en toon één veld."""

    carrier_left = contact_left + system_left
    carrier_right = contact_right + system_right
    cable = solve_catenary(
        span,
        carrier_left,
        carrier_right,
        horizontal_tension,
        line_load,
    )
    suspension_at = None
    y_wire_halves = None
    if use_y_wire:
        suspension_at, left_y_wire, right_y_wire = y_wire_suspension_selector(
            cable,
            y_wire_length,
            y_wire_tension,
            y_wire_line_load,
        )
        y_wire_halves = (left_y_wire, right_y_wire)
    rows = hanger_rows(
        positions,
        cable,
        contact_left,
        contact_right,
        suspension_at=suspension_at,
    )
    table = pd.DataFrame(rows)

    minimum_hanger = float(table["Hangdraadlengte [m]"].min())
    maximum_spacing = float(table["Afstand vanaf vorige maat [m]"].max())
    _, sag = cable.maximum_vertical_sag

    st.subheader(field_name)
    if use_y_wire:
        st.caption(
            "De lengtes onder de Y-draad zijn modelwaarden op basis van de ingestelde "
            "equivalente lijnlast; controleer deze projectspecifiek."
        )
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
        problems.append("ophangkabel en rijdraad kruisen in dit model")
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
    curve_rows = [
        {"x": x, "y": y, "onderdeel": "Draagkabel"}
        for x, y in zip(x_values, carrier_values)
    ] + [
        {"x": x, "y": y, "onderdeel": "Rijdraad bij 10 °C"}
        for x, y in zip(x_values, contact_values)
    ]
    if y_wire_halves is not None:
        left_y_wire, right_y_wire = y_wire_halves
        half_length = y_wire_length / 2.0
        y_x_values = [half_length * index / 100 for index in range(101)]
        curve_rows.extend(
            {"x": x, "y": left_y_wire.height(x), "onderdeel": "Y-draad links"}
            for x in y_x_values
        )
        curve_rows.extend(
            {
                "x": span - distance,
                "y": right_y_wire.height(distance),
                "onderdeel": "Y-draad rechts",
            }
            for distance in reversed(y_x_values)
        )
    curve_data = pd.DataFrame(curve_rows)
    hanger_data = [
        {
            "x": row["Positie vanaf veldbegin [m]"],
            "y_start": row["Rijdraadhoogte [m]"],
            "y_end": row["Ophangpunthoogte [m]"],
            "net": row["Net"],
            "lengte": row["Hangdraadlengte [m]"],
            "ophangpunt": row["Ophangpunt"],
        }
        for row in rows
    ]
    curve_names = list(dict.fromkeys(curve_data["onderdeel"]))
    curve_colors = {
        "Draagkabel": carrier_color,
        "Rijdraad bij 10 °C": contact_color,
        "Y-draad links": y_wire_color,
        "Y-draad rechts": y_wire_color,
    }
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
                    domain=curve_names,
                    range=[curve_colors[name] for name in curve_names],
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
                alt.Tooltip("ophangpunt:N", title="Ophangpunt"),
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
        .mark_point(color=carrier_color, filled=True, size=70)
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
        "Ophangpunt",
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


def show_cable_sag() -> None:
    """Toon de losse kettinglijn en de zakking ten opzichte van de koorde."""

    cable = solve_catenary(
        sag_span,
        sag_left_height,
        sag_right_height,
        horizontal_tension,
        line_load,
    )
    sag_x, maximum_sag = cable.maximum_vertical_sag

    st.subheader("Kabelzakking")
    st.caption(
        "De zakking is de grootste verticale afstand tussen de kabel en de rechte "
        "koorde door beide steunpunten."
    )
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Maximale zakking", f"{maximum_sag:.{decimals}f} m")
    m2.metric("Positie maximale zakking", f"{sag_x:.{decimals}f} m")
    m3.metric(
        "Laagste punt",
        f"{cable.lowest_y:.{decimals}f} m",
        help=f"Op x = {cable.lowest_x:.{decimals}f} m.",
    )
    m4.metric("Berekende kabellengte", f"{cable.cable_length:.{decimals}f} m")

    x_values = [sag_span * index / 500 for index in range(501)]
    curve_rows = []
    for x in x_values:
        curve_rows.append(
            {"x": x, "y": cable.height(x), "onderdeel": cable_preset}
        )
        curve_rows.append(
            {
                "x": x,
                "y": linear_height(
                    x, sag_span, sag_left_height, sag_right_height
                ),
                "onderdeel": "Koorde tussen steunpunten",
            }
        )
    curve_data = pd.DataFrame(curve_rows)
    chart = (
        alt.Chart(curve_data)
        .mark_line(strokeWidth=2.5)
        .encode(
            x=alt.X("x:Q", title="Positie vanaf linker steunpunt [m]"),
            y=alt.Y("y:Q", title="Hoogte [m]", scale=alt.Scale(zero=False)),
            color=alt.Color(
                "onderdeel:N",
                title="Onderdeel",
                scale=alt.Scale(
                    domain=[cable_preset, "Koorde tussen steunpunten"],
                    range=[carrier_color, contact_color],
                ),
            ),
            strokeDash=alt.StrokeDash(
                "onderdeel:N",
                scale=alt.Scale(
                    domain=[cable_preset, "Koorde tussen steunpunten"],
                    range=[[1, 0], [7, 5]],
                ),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("onderdeel:N", title="Onderdeel"),
                alt.Tooltip("x:Q", title="Positie [m]", format=f".{decimals}f"),
                alt.Tooltip("y:Q", title="Hoogte [m]", format=f".{decimals}f"),
            ],
        )
        .properties(title=f"{cable_preset}: langsprofiel", height=440)
        .interactive()
    )
    sag_point = (
        alt.Chart(
            pd.DataFrame([{"x": sag_x, "y": cable.height(sag_x)}])
        )
        .mark_point(color=carrier_color, filled=True, size=100)
        .encode(x="x:Q", y="y:Q")
    )
    st.altair_chart(chart + sag_point, width="stretch")


if situation == "Alleen kabelzakking":
    show_cable_sag()
elif situation == "Standaardveld - één net":
    show_field(
        "Standaardveld",
        standard_span,
        standard_positions,
        use_y_wire=with_y_wire,
    )
else:
    tab_2, tab_3 = st.tabs(["Veld 2", "Veld 3"])
    with tab_2:
        show_field("Veld 2", span_2, positions_2)
    with tab_3:
        show_field("Veld 3", span_3, positions_3)

st.info(
    "Dit is een geometrische hulpmiddelberekening, geen vervanging van een projectspecifiek "
    "bovenleidingontwerp. Controleer onder meer veldlengte, boogstraal, windgebied, "
    "temperatuur, rijdraadhoogte en systeemhoogte volgens de geldende ontwerpstukken."
)
