"""Rekenkern voor hangdraadposities en een kabel tussen twee steunpunten."""

from __future__ import annotations

from dataclasses import dataclass
import math


MAX_HANGER_SPACING_M = 7.0
MIN_HANGER_LENGTH_M = 0.5


@dataclass(frozen=True)
class Catenary:
    """Kettinglijn ``y = a*cosh((x-x0)/a) + c`` tussen twee punten.

    ``horizontal_tension_n`` is de horizontale krachtcomponent en
    ``line_load_n_per_m`` de gelijkmatig verdeelde verticale lijnlast.
    """

    x_left: float
    x_right: float
    y_left: float
    y_right: float
    a: float
    x0: float
    c: float

    def height(self, x: float) -> float:
        if not self.x_left <= x <= self.x_right:
            raise ValueError("x ligt buiten het veld")
        return self.a * math.cosh((x - self.x0) / self.a) + self.c

    @property
    def lowest_x(self) -> float:
        return min(max(self.x0, self.x_left), self.x_right)

    @property
    def lowest_y(self) -> float:
        return self.height(self.lowest_x)

    @property
    def cable_length(self) -> float:
        return self.a * (
            math.sinh((self.x_right - self.x0) / self.a)
            - math.sinh((self.x_left - self.x0) / self.a)
        )


def solve_catenary(
    span_m: float,
    y_left_m: float,
    y_right_m: float,
    horizontal_tension_n: float,
    line_load_n_per_m: float,
) -> Catenary:
    """Los de kettinglijn analytisch op, zonder iteratieve benadering."""

    if span_m <= 0:
        raise ValueError("De veldlengte moet groter zijn dan nul.")
    if horizontal_tension_n <= 0 or line_load_n_per_m <= 0:
        raise ValueError("Trekkracht en lijnlast moeten groter zijn dan nul.")

    a = horizontal_tension_n / line_load_n_per_m
    half_span_term = 2.0 * a * math.sinh(span_m / (2.0 * a))
    x0 = span_m / 2.0 - a * math.asinh(
        (y_right_m - y_left_m) / half_span_term
    )
    c = y_left_m - a * math.cosh(x0 / a)
    return Catenary(0.0, span_m, y_left_m, y_right_m, a, x0, c)


def linear_height(x: float, span_m: float, left_m: float, right_m: float) -> float:
    """Hoogte op de rechte lijn door de twee rijdraadsteunpunten."""

    return left_m + (right_m - left_m) * x / span_m


def _distributed_count(distributable_length_m: float) -> int:
    if distributable_length_m <= 0:
        raise ValueError(
            "De veldlengte is te klein voor de vaste OSI-eindmaten (minimaal > 9,5 m)."
        )
    return math.ceil(distributable_length_m / MAX_HANGER_SPACING_M)


def hanger_positions_field_2(span_m: float) -> dict[str, list[float]]:
    """Posities in OSI-veld 2 van de aangeleverde vier-veldenindeling."""

    distributable = span_m - 9.5  # 2,5 + 4,0 + 3,0
    count = _distributed_count(distributable)
    spacing = distributable / count

    continuous = [2.5, 6.5]
    dotted = [3.5]
    for index in range(count):
        continuous.append(6.5 + spacing * (index + 1))
        dotted.append(6.5 + spacing * (index + 0.5))
    dotted.append(span_m - 1.5)
    return {"Continu net": continuous, "Gestippeld net": dotted}


def hanger_positions_standard_field(span_m: float) -> dict[str, list[float]]:
    """Gelijkmatige B1-indeling voor een standaardveld zonder Y-draad.

    De eerste en laatste hangdraad liggen 2,5 m van de zijwaartse; de tussenliggende
    hangdraden worden gelijkmatig verdeeld met maximaal 7,0 m onderlinge afstand.
    """

    distributable = span_m - 5.0
    if distributable <= 0:
        raise ValueError(
            "De veldlengte moet groter zijn dan 5,0 m voor twee eindmaten van 2,5 m."
        )
    interval_count = math.ceil(distributable / MAX_HANGER_SPACING_M)
    spacing = distributable / interval_count
    positions = [2.5 + index * spacing for index in range(interval_count + 1)]
    return {"Enkel net": positions}


def hanger_positions_field_3(span_m: float) -> dict[str, list[float]]:
    """Posities in OSI-veld 3 van de aangeleverde vier-veldenindeling."""

    distributable = span_m - 9.5  # 3,0 + 4,0 + 2,5
    count = _distributed_count(distributable)
    spacing = distributable / count

    dotted = [3.0]
    continuous = [1.5]
    for index in range(count):
        dotted.append(3.0 + spacing * (index + 1))
        continuous.append(3.0 + spacing * (index + 0.5))
    dotted.append(span_m - 2.5)
    continuous.append(span_m - 3.5)
    return {"Continu net": continuous, "Gestippeld net": dotted}


def hanger_rows(
    positions: dict[str, list[float]],
    catenary: Catenary,
    contact_left_m: float,
    contact_right_m: float,
) -> list[dict[str, float | int | str | bool]]:
    """Maak tabelregels met maatvoering, lengte en ISV-controles."""

    rows: list[dict[str, float | int | str | bool]] = []
    span = catenary.x_right - catenary.x_left
    for network, network_positions in positions.items():
        previous = 0.0
        for number, x in enumerate(network_positions, start=1):
            distance_previous = x - previous
            contact_height = linear_height(
                x, span, contact_left_m, contact_right_m
            )
            carrier_height = catenary.height(x)
            length = carrier_height - contact_height
            rows.append(
                {
                    "Net": network,
                    "Hangdraad": number,
                    "Positie vanaf veldbegin [m]": x,
                    "Afstand vanaf vorige maat [m]": distance_previous,
                    "Draagkabelhoogte [m]": carrier_height,
                    "Rijdraadhoogte [m]": contact_height,
                    "Hangdraadlengte [m]": length,
                    "Afstand <= 7 m": distance_previous <= MAX_HANGER_SPACING_M + 1e-9,
                    "Lengte >= 0,5 m": length >= MIN_HANGER_LENGTH_M - 1e-9,
                }
            )
            previous = x
    return rows
