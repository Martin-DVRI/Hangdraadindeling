import math
import unittest

from hangdraadmodel import (
    hanger_positions_field_2,
    hanger_positions_field_3,
    hanger_positions_standard_field,
    hanger_rows,
    solve_catenary,
    y_wire_suspension_selector,
)


class CatenaryTests(unittest.TestCase):
    def test_passes_exactly_through_both_supports(self):
        cable = solve_catenary(50.0, 8.5, 8.8, 10800.0, 30.56)
        self.assertAlmostEqual(cable.height(0.0), 8.5, places=10)
        self.assertAlmostEqual(cable.height(50.0), 8.8, places=10)

    def test_symmetric_span_has_lowest_point_at_midspan(self):
        cable = solve_catenary(50.0, 8.5, 8.5, 10800.0, 30.56)
        self.assertAlmostEqual(cable.lowest_x, 25.0, places=10)
        expected_sag = cable.a * (math.cosh(25.0 / cable.a) - 1.0)
        self.assertAlmostEqual(8.5 - cable.lowest_y, expected_sag, places=10)
        sag_x, sag = cable.maximum_vertical_sag
        self.assertAlmostEqual(sag_x, 25.0, places=10)
        self.assertAlmostEqual(sag, expected_sag, places=10)

    def test_maximum_sag_for_unequal_supports_is_measured_from_chord(self):
        cable = solve_catenary(50.0, 8.5, 9.5, 10800.0, 30.56)
        sag_x, sag = cable.maximum_vertical_sag
        chord = 8.5 + (9.5 - 8.5) * sag_x / 50.0
        self.assertAlmostEqual(sag, chord - cable.height(sag_x), places=10)
        self.assertGreater(sag, 0.0)


class HangerLayoutTests(unittest.TestCase):
    def test_standard_field_is_symmetric_and_within_spacing_limit(self):
        positions = hanger_positions_standard_field(50.0)["Enkel net"]
        self.assertAlmostEqual(positions[0], 2.5)
        self.assertAlmostEqual(positions[-1], 47.5)
        self.assertEqual(positions, sorted(positions))
        steps = [b - a for a, b in zip(positions, positions[1:])]
        self.assertLessEqual(max(steps), 7.0)
        self.assertTrue(
            all(math.isclose(left, right) for left, right in zip(steps, reversed(steps)))
        )

    def test_standard_field_with_y_wire_uses_3_5_m_end_measure(self):
        positions = hanger_positions_standard_field(
            50.0, first_hanger_offset_m=3.5
        )["Enkel net"]
        self.assertAlmostEqual(positions[0], 3.5)
        self.assertAlmostEqual(positions[-1], 46.5)

    def test_y_wire_connects_to_carrier_and_is_used_near_support(self):
        cable = solve_catenary(50.0, 8.5, 8.5, 10800.0, 30.56)
        selector, left_half, _ = y_wire_suspension_selector(
            cable,
            y_wire_length_m=16.0,
            horizontal_tension_n=1200.0,
            equivalent_line_load_n_per_m=19.60,
        )
        height, suspension = selector(3.5)
        self.assertEqual(suspension, "Y-draad links")
        self.assertAlmostEqual(height, left_half.height(3.5))
        self.assertAlmostEqual(left_half.height(8.0), cable.height(8.0))
        self.assertLess(left_half.height(0.0), left_half.height(8.0))

    def test_field_2_layout_is_sorted_and_within_spacing_limit(self):
        positions = hanger_positions_field_2(50.0)
        for network_positions in positions.values():
            self.assertEqual(network_positions, sorted(network_positions))
            steps = [network_positions[0]] + [
                b - a for a, b in zip(network_positions, network_positions[1:])
            ]
            self.assertLessEqual(max(steps), 7.0)

    def test_field_3_layout_is_sorted_and_within_spacing_limit(self):
        positions = hanger_positions_field_3(50.0)
        for network_positions in positions.values():
            self.assertEqual(network_positions, sorted(network_positions))
            steps = [network_positions[0]] + [
                b - a for a, b in zip(network_positions, network_positions[1:])
            ]
            self.assertLessEqual(max(steps), 7.0)

    def test_hanger_length_is_carrier_minus_straight_contact_wire(self):
        cable = solve_catenary(50.0, 8.5, 8.5, 10800.0, 30.56)
        rows = hanger_rows(
            {"Continu net": [25.0]}, cable, contact_left_m=5.5, contact_right_m=5.5
        )
        self.assertAlmostEqual(
            rows[0]["Hangdraadlengte [m]"], cable.lowest_y - 5.5, places=10
        )


if __name__ == "__main__":
    unittest.main()
